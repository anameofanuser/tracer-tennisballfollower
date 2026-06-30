"""Shared YOLOv8 ONNX inference via onnxruntime."""

from __future__ import annotations

from pathlib import Path
from typing import Union

import cv2
import numpy as np
import onnxruntime as ort
import yaml


def load_class_names(yaml_path: Union[str, Path]) -> list[str]:
    with open(yaml_path, "r", encoding="utf-8") as stream:
        config = yaml.safe_load(stream) or {}
    names = config.get("names", [])
    if isinstance(names, dict):
        ordered_keys = sorted(names.keys(), key=lambda key: int(key))
        return [str(names[key]) for key in ordered_keys]
    if isinstance(names, list):
        return [str(name) for name in names]
    raise ValueError(f"Invalid 'names' field in {yaml_path}")


class YoloOnnxEngine:
    def __init__(
        self,
        model_path: Union[str, Path],
        class_names: list[str],
        device: str = "cpu",
        conf_threshold: float = 0.50,
        nms_threshold: float = 0.45,
        imgsz: int = 640,
    ):
        self.class_names = class_names
        self.conf_threshold = conf_threshold
        self.nms_threshold = nms_threshold
        self.imgsz = imgsz

        providers = self.build_providers(device)
        self.session = ort.InferenceSession(str(model_path), providers=providers)
        self.input_name = self.session.get_inputs()[0].name
        self.active_providers = self.session.get_providers()

    @staticmethod
    def build_providers(device: str) -> list[str]:
        device = str(device).strip().lower()
        available = ort.get_available_providers()
        if device == "cuda" and "CUDAExecutionProvider" in available:
            return ["CUDAExecutionProvider", "CPUExecutionProvider"]
        return ["CPUExecutionProvider"]

    def letterbox(self, image: np.ndarray):
        height, width = image.shape[:2]
        scale = min(float(self.imgsz) / float(height), float(self.imgsz) / float(width))
        resized_w = int(round(width * scale))
        resized_h = int(round(height * scale))

        resized = cv2.resize(image, (resized_w, resized_h), interpolation=cv2.INTER_LINEAR)
        canvas = np.full((self.imgsz, self.imgsz, 3), 114, dtype=np.uint8)

        pad_x = (self.imgsz - resized_w) // 2
        pad_y = (self.imgsz - resized_h) // 2
        canvas[pad_y:pad_y + resized_h, pad_x:pad_x + resized_w] = resized
        return canvas, scale, pad_x, pad_y

    def preprocess(self, image: np.ndarray) -> tuple[np.ndarray, float, int, int]:
        letterboxed, scale, pad_x, pad_y = self.letterbox(image)
        blob = cv2.dnn.blobFromImage(
            letterboxed,
            scalefactor=1.0 / 255.0,
            size=(self.imgsz, self.imgsz),
            mean=(0.0, 0.0, 0.0),
            swapRB=True,
            crop=False,
        )
        return blob, scale, pad_x, pad_y

    def class_name_for_id(self, class_id: int) -> str:
        if 0 <= class_id < len(self.class_names):
            return self.class_names[class_id]
        return str(class_id)

    def detect(self, frame: np.ndarray) -> list[dict]:
        blob, scale, pad_x, pad_y = self.preprocess(frame)
        outputs = self.session.run(None, {self.input_name: blob})
        return self.decode_outputs(outputs[0], frame.shape[:2], scale, pad_x, pad_y)

    def decode_outputs(self, outputs, original_shape, scale, pad_x, pad_y):
        predictions = np.squeeze(outputs)
        if predictions.ndim != 2:
            return []
        if predictions.shape[0] < predictions.shape[1]:
            predictions = predictions.transpose()

        image_h, image_w = original_shape
        boxes = []
        scores = []
        class_ids = []

        for row in predictions:
            if row.shape[0] < 5:
                continue

            class_scores = row[4:]
            if class_scores.size == 0:
                continue

            class_id = int(np.argmax(class_scores))
            score = float(class_scores[class_id])
            if score < self.conf_threshold:
                continue

            cx, cy, width, height = row[:4]
            x1 = (cx - width / 2.0 - pad_x) / scale
            y1 = (cy - height / 2.0 - pad_y) / scale
            x2 = (cx + width / 2.0 - pad_x) / scale
            y2 = (cy + height / 2.0 - pad_y) / scale

            x1 = max(0.0, min(float(image_w - 1), x1))
            y1 = max(0.0, min(float(image_h - 1), y1))
            x2 = max(0.0, min(float(image_w - 1), x2))
            y2 = max(0.0, min(float(image_h - 1), y2))

            box_w = max(0.0, x2 - x1)
            box_h = max(0.0, y2 - y1)
            if box_w <= 1.0 or box_h <= 1.0:
                continue

            boxes.append([int(x1), int(y1), int(box_w), int(box_h)])
            scores.append(score)
            class_ids.append(class_id)

        if not boxes:
            return []

        kept = cv2.dnn.NMSBoxes(boxes, scores, self.conf_threshold, self.nms_threshold)
        if kept is None or len(kept) == 0:
            return []

        detections = []
        for idx in np.array(kept).reshape(-1):
            x, y, w, h = boxes[int(idx)]
            class_id = class_ids[int(idx)]
            detections.append({
                "xmin": x,
                "ymin": y,
                "xmax": x + w,
                "ymax": y + h,
                "score": scores[int(idx)],
                "class_id": class_id,
                "class_name": self.class_name_for_id(class_id),
            })
        return detections
