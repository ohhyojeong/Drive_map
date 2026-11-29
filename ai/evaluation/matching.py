"""박스 IoU 계산과 이미지 단위 TP/FP/FN 매칭.

직접 구현하는 부분이다. 아래 규칙을 읽고 두 함수를 채운 뒤
`pytest ai/tests/test_iou_matching.py` 를 통과시키면 된다.
(처음엔 순수 파이썬으로 쓰고, 느리면 그때 numpy 로 바꾼다.)
"""

from __future__ import annotations

from typing import Sequence

Box = Sequence[float]  # [x1, y1, x2, y2], 절대 픽셀 xyxy


def box_iou(a: Box, b: Box) -> float:
    """두 xyxy 박스의 IoU (0.0 ~ 1.0).

    - 겹치지 않거나 변/점이 맞닿기만 하면 0.0
    - 합집합 넓이가 0이면(넓이 0인 박스끼리 등) ZeroDivisionError 없이 0.0
    - 인자 순서를 바꿔도 결과가 같아야 한다
    """
    raise NotImplementedError


def match_image(
    gts: Sequence[dict],
    preds: Sequence[dict],
    *,
    iou_thr: float = 0.5,
    conf_thr: float = 0.25,
) -> list[dict]:
    """이미지 한 장의 GT와 예측을 TP / FP / FN 으로 판정한다.

    입력
        gts   : {"gt_id", "class", "bbox"}
        preds : {"pred_id", "class", "score", "bbox"}

    규칙
        1. score >= conf_thr 인 예측만 사용한다 (경계값 포함).
        2. 예측을 score 내림차순으로 처리한다. 점수가 같으면 입력 순서가 앞선 것이 먼저.
           (입력 순서가 달라도 점수가 다르면 결과는 같아야 한다)
        3. 각 예측은 "같은 클래스" 이고 "아직 매칭 안 된" GT 중
           IoU >= iou_thr (경계값 포함) 인 것들 가운데 IoU 가 가장 큰 GT 와 짝지어 TP.
           그런 GT 가 없으면 FP.
        4. 끝까지 매칭되지 못한 GT 는 FN.
        5. 클래스가 다르면 위치가 완벽히 겹쳐도 매칭하지 않는다 (FP 하나 + FN 하나).

    반환: 레코드 리스트 (순서는 보장하지 않는다). 이미지 키는 호출하는 쪽에서 붙인다.
        TP: {"outcome": "TP", "class": 예측 클래스, "pred_id", "gt_id", "iou", "score", "error_type": None}
        FP: {"outcome": "FP", "class": 예측 클래스, "pred_id", "gt_id": None, "iou": None, "score", "error_type": None}
        FN: {"outcome": "FN", "class": GT 클래스, "pred_id": None, "gt_id", "iou": None, "score": None, "error_type": None}
    """
    raise NotImplementedError
