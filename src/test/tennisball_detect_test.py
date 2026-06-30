#!/usr/bin/env python3
"""Standalone webcam + YOLOv8 ONNX tennis ball detection test (no ROS)."""

import argparse
import sys
import time
from pathlib import Path

import cv2

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = WORKSPACE_ROOT / "src" / "tennisball_follower" / "scripts"
DEFAULT_MODEL = WORKSPACE_ROOT / "models" / "best.onnx"
DEFAULT_CLASS_YAML = WORKSPACE_ROOT / "src" / "tennisball_follower" / "config" / "data.yaml"

sys.path.insert(0, str(SCRIPTS_DIR))
from preview_overlay import draw_detections, draw_preview_hud
from yolo_onnx_inference import YoloOnnxEngine, load_class_names


def open_camera(device_index: int, width: int, height: int, fps: int = 60) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(device_index, cv2.CAP_V4L2)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open camera at index {device_index}")
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    if width > 0:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    if height > 0:
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    if fps > 0:
        cap.set(cv2.CAP_PROP_FPS, fps)
    return cap


def main() -> int:
    parser = argparse.ArgumentParser(description="Webcam tennis ball detection test")
    parser.add_argument("--device", type=int, default=2, help="Camera device index (USB AR0144 default: 2)")
    parser.add_argument("--width", type=int, default=1280, help="Frame width")
    parser.add_argument("--height", type=int, default=720, help="Frame height")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL, help="ONNX model path")
    parser.add_argument("--classes", type=Path, default=DEFAULT_CLASS_YAML, help="Class names yaml")
    parser.add_argument("--conf", type=float, default=0.50, help="Confidence threshold")
    parser.add_argument("--nms", type=float, default=0.45, help="NMS threshold")
    parser.add_argument("--flip", action="store_true", help="Flip frame horizontally")
    parser.add_argument("--cuda", action="store_true", help="Try CUDA onnxruntime provider")
    args = parser.parse_args()

    if not args.model.exists():
        print(f"Model not found: {args.model}", file=sys.stderr)
        return 1
    if not args.classes.exists():
        print(f"Class yaml not found: {args.classes}", file=sys.stderr)
        return 1

    class_names = load_class_names(args.classes)
    engine = YoloOnnxEngine(
        model_path=args.model,
        class_names=class_names,
        device="cuda" if args.cuda else "cpu",
        conf_threshold=args.conf,
        nms_threshold=args.nms,
    )

    cap = open_camera(args.device, args.width, args.height)
    print(f"Model: {args.model}")
    print(f"Classes: {class_names}")
    print(f"Providers: {engine.active_providers}")
    print("Press 'q' to quit")

    frame_count = 0
    start = time.monotonic()

    while True:
        ok, frame = cap.read()
        if not ok:
            print("Failed to read frame", file=sys.stderr)
            break

        if args.flip:
            frame = cv2.flip(frame, 1)

        detections = engine.detect(frame)
        vis = draw_detections(frame, detections)

        frame_count += 1
        fps = frame_count / max(time.monotonic() - start, 1e-6)
        provider = engine.active_providers[0]
        vis = draw_preview_hud(
            vis,
            fps=fps,
            det_count=len(detections),
            provider=provider,
        )
        cv2.imshow("tennisball_detect_test", vis)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
