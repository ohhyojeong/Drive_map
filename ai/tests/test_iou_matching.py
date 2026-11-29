"""IoU / 매칭 테스트. 기대값은 전부 손으로 계산한 것이다.

실행: pytest ai/tests/test_iou_matching.py
"""

from collections import Counter

import pytest

from ai.evaluation.matching import box_iou, match_image


def gt(gid, cls, bbox):
    return {"gt_id": gid, "class": cls, "bbox": bbox}


def pred(pid, cls, score, bbox):
    return {"pred_id": pid, "class": cls, "score": score, "bbox": bbox}


def outcomes(records):
    return Counter(r["outcome"] for r in records)


def pick(records, outcome):
    return [r for r in records if r["outcome"] == outcome]


def pairs(records):
    return sorted((r["outcome"], r["pred_id"] or "", r["gt_id"] or "") for r in records)


# ---------------------------------------------------------------- box_iou

IOU_CASES = [
    ([0, 0, 10, 10], [0, 0, 10, 10], 1.0),  # 완전 일치
    ([0, 0, 10, 10], [20, 20, 30, 30], 0.0),  # 떨어져 있음
    ([0, 0, 10, 10], [10, 0, 20, 10], 0.0),  # 변만 맞닿음
    ([0, 0, 10, 10], [5, 0, 15, 10], 50 / 150),  # 절반 겹침: 교 50, 합 150
    ([0, 0, 10, 10], [5, 5, 15, 15], 25 / 175),  # 모서리 겹침: 교 25, 합 175
    ([0, 0, 10, 10], [2, 2, 6, 6], 16 / 100),  # 포함: 교 16, 합 100
    ([0.5, 0.5, 10.5, 10.5], [0, 0, 10, 10], 90.25 / 109.75),  # 소수 좌표
    ([5, 5, 5, 5], [0, 0, 10, 10], 0.0),  # 넓이 0 박스
    ([5, 5, 5, 5], [5, 5, 5, 5], 0.0),  # 합집합 0 -> 0.0 (나눗셈 오류 금지)
]


@pytest.mark.parametrize("a,b,expected", IOU_CASES)
def test_box_iou_values(a, b, expected):
    assert box_iou(a, b) == pytest.approx(expected)


@pytest.mark.parametrize("a,b,expected", IOU_CASES)
def test_box_iou_is_symmetric(a, b, expected):
    assert box_iou(a, b) == pytest.approx(box_iou(b, a))


# ---------------------------------------------------------------- match_image


def test_perfect_match_is_tp():
    recs = match_image([gt("g0", "car", [0, 0, 10, 10])], [pred("p0", "car", 0.9, [0, 0, 10, 10])])
    assert len(recs) == 1
    r = recs[0]
    assert r["outcome"] == "TP"
    assert (r["pred_id"], r["gt_id"], r["class"]) == ("p0", "g0", "car")
    assert r["iou"] == pytest.approx(1.0)
    assert r["score"] == pytest.approx(0.9)
    assert r["error_type"] is None


def test_prediction_below_conf_thr_is_ignored():
    recs = match_image([gt("g0", "car", [0, 0, 10, 10])], [pred("p0", "car", 0.1, [0, 0, 10, 10])])
    assert outcomes(recs) == {"FN": 1}  # FP 가 생기면 안 된다


def test_conf_thr_is_inclusive():
    recs = match_image(
        [gt("g0", "car", [0, 0, 10, 10])],
        [pred("p0", "car", 0.25, [0, 0, 10, 10])],
        conf_thr=0.25,
    )
    assert outcomes(recs) == {"TP": 1}


def test_iou_thr_is_inclusive():
    # 교 50, 합 100 -> IoU 가 정확히 0.5
    g = [gt("g0", "car", [0, 0, 10, 10])]
    recs = match_image(g, [pred("p0", "car", 0.9, [0, 0, 10, 5])], iou_thr=0.5)
    assert outcomes(recs) == {"TP": 1}


def test_below_iou_thr_is_fp_and_fn():
    g = [gt("g0", "car", [0, 0, 10, 10])]
    recs = match_image(g, [pred("p0", "car", 0.9, [0, 0, 10, 4])])  # IoU 0.4
    assert outcomes(recs) == {"FP": 1, "FN": 1}


def test_wrong_class_is_fp_plus_fn():
    recs = match_image(
        [gt("g0", "truck", [0, 0, 10, 10])],
        [pred("p0", "car", 0.9, [0, 0, 10, 10])],
    )
    assert outcomes(recs) == {"FP": 1, "FN": 1}
    assert pick(recs, "FP")[0]["class"] == "car"  # FP 는 예측 클래스
    assert pick(recs, "FN")[0]["class"] == "truck"  # FN 은 GT 클래스


def test_record_shapes_of_fp_and_fn():
    recs = match_image(
        [gt("g0", "car", [0, 0, 10, 10])],
        [pred("p0", "car", 0.8, [50, 50, 60, 60])],
    )
    fp = pick(recs, "FP")[0]
    fn = pick(recs, "FN")[0]
    assert (fp["pred_id"], fp["gt_id"], fp["iou"], fp["error_type"]) == ("p0", None, None, None)
    assert fp["score"] == pytest.approx(0.8)
    assert (fn["pred_id"], fn["gt_id"], fn["iou"], fn["score"], fn["error_type"]) == (None, "g0", None, None, None)


def test_duplicate_detection_higher_score_wins():
    g = [gt("g0", "car", [0, 0, 10, 10])]
    preds = [  # 점수 낮은 쪽을 일부러 먼저 넣는다
        pred("p_low", "car", 0.5, [0, 0, 10, 10]),
        pred("p_high", "car", 0.9, [0, 0, 10, 10]),
    ]
    recs = match_image(g, preds)
    assert pick(recs, "TP")[0]["pred_id"] == "p_high"
    assert pick(recs, "FP")[0]["pred_id"] == "p_low"
    assert outcomes(recs) == {"TP": 1, "FP": 1}


def test_equal_scores_earlier_input_wins():
    g = [gt("g0", "car", [0, 0, 10, 10])]
    preds = [
        pred("first", "car", 0.7, [0, 0, 10, 10]),
        pred("second", "car", 0.7, [0, 0, 10, 10]),
    ]
    recs = match_image(g, preds)
    assert pick(recs, "TP")[0]["pred_id"] == "first"


def test_picks_gt_with_highest_iou():
    # 예측 [1,0,11,10]: g0 와 IoU 90/110=0.818, g1 과 IoU 70/130=0.538 (둘 다 0.5 이상)
    gts = [gt("g0", "car", [0, 0, 10, 10]), gt("g1", "car", [4, 0, 14, 10])]
    recs = match_image(gts, [pred("p0", "car", 0.9, [1, 0, 11, 10])])
    tp = pick(recs, "TP")[0]
    assert tp["gt_id"] == "g0"
    assert tp["iou"] == pytest.approx(90 / 110)
    assert [r["gt_id"] for r in pick(recs, "FN")] == ["g1"]


def test_already_matched_gt_is_not_reused():
    # p0 가 g0 를 가져간 뒤, p1 은 (g0 와 IoU 가 더 커도) 남아 있는 g1 과 매칭돼야 한다
    gts = [gt("g0", "car", [0, 0, 10, 10]), gt("g1", "car", [4, 0, 14, 10])]
    preds = [
        pred("p0", "car", 0.9, [0, 0, 10, 10]),
        pred("p1", "car", 0.8, [1, 0, 11, 10]),
    ]
    recs = match_image(gts, preds)
    assert pairs(recs) == [("TP", "p0", "g0"), ("TP", "p1", "g1")]


def test_two_preds_two_gts_pair_correctly():
    gts = [gt("g0", "car", [0, 0, 10, 10]), gt("g1", "car", [100, 100, 110, 110])]
    preds = [
        pred("p0", "car", 0.8, [100, 100, 110, 110]),
        pred("p1", "car", 0.7, [0, 0, 10, 10]),
    ]
    assert pairs(match_image(gts, preds)) == [("TP", "p0", "g1"), ("TP", "p1", "g0")]


def test_result_does_not_depend_on_input_order():
    gts = [gt("g0", "car", [0, 0, 10, 10]), gt("g1", "bus", [50, 50, 90, 90])]
    preds = [
        pred("p0", "car", 0.9, [0, 0, 10, 10]),
        pred("p1", "car", 0.6, [0, 0, 10, 10]),
        pred("p2", "bus", 0.8, [52, 52, 90, 90]),
        pred("p3", "truck", 0.7, [200, 200, 220, 220]),
    ]
    assert pairs(match_image(gts, preds)) == pairs(match_image(gts[::-1], preds[::-1]))


def test_empty_inputs():
    assert match_image([], []) == []
    only_preds = match_image([], [pred("p0", "car", 0.9, [0, 0, 10, 10])])
    assert outcomes(only_preds) == {"FP": 1}
    only_gts = match_image([gt("g0", "car", [0, 0, 10, 10])], [])
    assert outcomes(only_gts) == {"FN": 1}
