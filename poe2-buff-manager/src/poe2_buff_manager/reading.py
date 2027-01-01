from collections.abc import Callable

import numpy as np
from rapidocr import RapidOCR

from .icons import Box
from .names import Line


def load_reader() -> Callable[[np.ndarray], list[Line]]:
    engine = RapidOCR(
        params={
            "Global.log_level": "error",
            "EngineConfig.onnxruntime.intra_op_num_threads": 2,
            "EngineConfig.onnxruntime.inter_op_num_threads": 1,
        }
    )

    def read_lines(image: np.ndarray) -> list[Line]:
        result = engine(image, use_cls=False)
        if result.txts is None:
            return []
        return [_to_line(text, corners) for text, corners in zip(result.txts, result.boxes, strict=True)]

    return read_lines


def _to_line(text: str, corners: np.ndarray) -> Line:
    left, top = corners.min(axis=0)
    right, bottom = corners.max(axis=0)
    return Line(text, Box(int(left), int(top), int(right), int(bottom)))
