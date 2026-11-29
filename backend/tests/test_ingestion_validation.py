import pytest

from app.services.ingestion import area_size, validate_box


@pytest.mark.parametrize(
    "bbox,width,height,expected",
    [
        ([0, 0, 10, 10], 20, 20, (0.0, 0.0, 10.0, 10.0)),
        ([1.5, 2, 8, 9.25], 10, 10, (1.5, 2.0, 8.0, 9.25)),
    ],
)
def test_validate_box_accepts_in_bounds_xyxy(bbox, width, height, expected):
    assert validate_box(bbox, width, height, "test") == expected


@pytest.mark.parametrize("bbox", [[0, 0, 0, 2], [0, 0, 11, 2], [0, 3, 5, 2]])
def test_validate_box_rejects_invalid_or_out_of_bounds_boxes(bbox):
    with pytest.raises(ValueError, match="bbox"):
        validate_box(bbox, 10, 10, "test")


@pytest.mark.parametrize(
    "area,expected",
    [(1023.99, "small"), (1024, "medium"), (9215.99, "medium"), (9216, "large")],
)
def test_coco_area_buckets(area, expected):
    assert area_size(area) == expected
