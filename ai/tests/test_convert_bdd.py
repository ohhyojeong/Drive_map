"""BDD100K 변환 로직과 CLI 테스트. 실행: pytest ai/tests/test_convert_bdd.py"""

import json

import pytest
from PIL import Image

from ai.preprocessing.bdd100k import ConvertStats, clip_box, convert_frame
from ai.scripts import convert_bdd


def label(category, box=None, **attrs):
    d = {"category": category, "attributes": attrs, "id": 0}
    if box is not None:
        d["box2d"] = {"x1": box[0], "y1": box[1], "x2": box[2], "y2": box[3]}
    return d


def convert(frame, width=1280, height=720):
    stats = ConvertStats()
    m, g = convert_frame(
        frame, file="raw/x.jpg", width=width, height=height, split="val", stats=stats
    )
    return m, g, stats


# ---------- 순수 로직 ----------


def test_clip_box_sorts_reversed_coords():
    box, clipped = clip_box(50, 60, 10, 20, 100, 100)
    assert box == [10.0, 20.0, 50.0, 60.0]
    assert clipped is False


def test_convert_frame_basic():
    frame = {
        "name": "aaa.jpg",
        "attributes": {"weather": "rainy", "scene": "highway", "timeofday": "night"},
        "labels": [
            label("car", [10, 20, 110, 70], occluded=True, truncated=False),
            label("traffic light", [200, 5, 210, 25]),
            label("lane"),  # box2d 없음
            label("drivable area"),  # box2d 없음
            label("unknown thing", [0, 0, 5, 5]),  # 대상 아닌 카테고리
        ],
    }
    m, g, stats = convert(frame)

    assert m == {
        "image_key": "aaa",
        "file": "raw/x.jpg",
        "width": 1280,
        "height": 720,
        "split": "val",
        "weather": "rainy",
        "scene": "highway",
        "timeofday": "night",
    }
    assert [r["gt_id"] for r in g] == ["aaa:0", "aaa:1"]
    assert [r["class"] for r in g] == ["car", "traffic_light"]
    assert g[0]["bbox"] == [10.0, 20.0, 110.0, 70.0]
    assert g[0]["occluded"] is True and g[0]["truncated"] is False
    assert stats.skipped_categories == {"unknown thing": 1}
    assert stats.class_counts == {"car": 1, "traffic_light": 1}


def test_missing_attributes_get_defaults():
    frame = {"name": "bbb.jpg", "labels": [{"category": "bus", "box2d": {"x1": 0, "y1": 0, "x2": 50, "y2": 50}}]}
    m, g, _ = convert(frame)
    assert (m["weather"], m["scene"], m["timeofday"]) == ("undefined",) * 3
    assert g[0]["occluded"] is False and g[0]["truncated"] is False


def test_frame_without_labels_still_in_manifest():
    m, g, stats = convert({"name": "ccc.jpg", "labels": []})
    assert m["image_key"] == "ccc"
    assert g == []
    assert stats.frames == 1 and stats.boxes_kept == 0


def test_box_clipped_to_image_bounds():
    frame = {"name": "d.jpg", "labels": [label("car", [-5, 10, 1300, 800])]}
    _, g, stats = convert(frame)
    assert g[0]["bbox"] == [0.0, 10.0, 1280.0, 720.0]
    assert stats.boxes_clipped == 1


def test_tiny_box_dropped_and_ids_stay_sequential():
    frame = {
        "name": "e.jpg",
        "labels": [label("car", [10, 10, 10.5, 50]), label("car", [20, 20, 80, 90])],
    }
    _, g, stats = convert(frame)
    assert len(g) == 1
    assert g[0]["gt_id"] == "e:0"
    assert stats.boxes_dropped_tiny == 1


# ---------- CLI (임시 폴더에서 끝까지) ----------


@pytest.fixture
def tree(tmp_path):
    data_root = tmp_path / "data"
    images = data_root / "raw" / "images" / "val"
    images.mkdir(parents=True)
    frames = []
    for name in ["a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg"]:
        Image.new("RGB", (64, 48)).save(images / name)
        frames.append(
            {
                "name": name,
                "attributes": {"weather": "clear", "scene": "city street", "timeofday": "daytime"},
                "labels": [label("car", [1, 2, 30, 40])],
            }
        )
    labels_path = tmp_path / "labels.json"
    labels_path.write_text(json.dumps(frames), encoding="utf-8")
    return {
        "labels": labels_path,
        "images": images,
        "data_root": data_root,
        "out_root": tmp_path / "processed",
    }


def run_cli(tree, *extra):
    return convert_bdd.main(
        [
            "--labels", str(tree["labels"]),
            "--images-dir", str(tree["images"]),
            "--split", "val",
            "--dataset-key", "bdd_test",
            "--data-root", str(tree["data_root"]),
            "--out-root", str(tree["out_root"]),
            *extra,
        ]
    )


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_cli_end_to_end(tree):
    assert run_cli(tree) == 0
    out = tree["out_root"] / "bdd_test"

    manifest = read_jsonl(out / "manifest.jsonl")
    gt = read_jsonl(out / "gt.jsonl")
    assert len(manifest) == 5 and len(gt) == 5
    assert manifest[0]["image_key"] == "a"
    assert manifest[0]["file"] == "raw/images/val/a.jpg"  # data-root 기준 상대 경로
    assert (manifest[0]["width"], manifest[0]["height"]) == (64, 48)

    classes = json.loads((tree["out_root"] / "classes.json").read_text(encoding="utf-8"))
    assert [c["id"] for c in classes["classes"]] == list(range(1, 11))

    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["schema_version"] == 1
    assert meta["counts"]["images"] == 5
    assert meta["counts"]["per_class"]["car"] == 5


def test_cli_missing_image_fails_without_writing(tree):
    (tree["images"] / "c.jpg").unlink()
    assert run_cli(tree) == 1
    assert not (tree["out_root"] / "bdd_test").exists()


def test_cli_skip_missing(tree):
    (tree["images"] / "c.jpg").unlink()
    assert run_cli(tree, "--skip-missing") == 0
    manifest = read_jsonl(tree["out_root"] / "bdd_test" / "manifest.jsonl")
    assert [r["image_key"] for r in manifest] == ["a", "b", "d", "e"]


def test_cli_sample_is_deterministic(tree):
    assert run_cli(tree, "--sample", "3", "--seed", "7") == 0
    first = [r["image_key"] for r in read_jsonl(tree["out_root"] / "bdd_test" / "manifest.jsonl")]
    assert run_cli(tree, "--sample", "3", "--seed", "7") == 0
    second = [r["image_key"] for r in read_jsonl(tree["out_root"] / "bdd_test" / "manifest.jsonl")]
    assert len(first) == 3
    assert first == second
