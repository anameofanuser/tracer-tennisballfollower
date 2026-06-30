#!/usr/bin/env python3
"""Standalone USB AR0144 camera preview (no ROS).

Typical use after plugging in the camera:

  python3 src/test/ar0144_camera_test.py --list
  python3 src/test/ar0144_camera_test.py --device 2
  python3 src/test/ar0144_camera_test.py --device 2 --width 1280 --height 800 --fps 60

Press 'q' to quit the preview window.
"""

from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys
import time

import cv2

# Common AR0144 USB module modes (driver may pick nearest supported size).
DEFAULT_WIDTH = 1280
DEFAULT_HEIGHT = 800
DEFAULT_FPS = 60


def read_v4l2_device_name(video_index: int) -> str:
    name_path = f"/sys/class/video4linux/video{video_index}/name"
    try:
        with open(name_path, encoding="utf-8") as stream:
            return stream.read().strip()
    except OSError:
        return "unknown"


def diagnose_camera(device_index: int) -> str:
    dev = f"/dev/video{device_index}"
    hints = []

    if not os.path.exists(dev):
        hints.append(f"{dev} 不存在（USB 未插好、线材供电不足、或驱动未识别）")
    else:
        hints.append(f"设备名: {read_v4l2_device_name(device_index)}")
        try:
            result = subprocess.run(
                ["fuser", dev],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.stdout.strip():
                pids = result.stdout.strip().replace(dev, "").split()
                hints.append(f"{dev} 正被占用，PID: {', '.join(pids)}")
        except FileNotFoundError:
            pass

    hints.append("先执行: python3 src/test/ar0144_camera_test.py --list")
    hints.append("若刚跑过 ROS: Ctrl+C 停 bringup_all，或 pkill -f webcam_publisher")
    hints.append("可尝试: v4l2-ctl --list-devices  查看哪路是 AR0144")
    return "\n  - ".join(hints)


def set_fourcc(cap: cv2.VideoCapture, fourcc: str) -> None:
    fourcc = fourcc.strip().lower()
    if fourcc in ("", "auto"):
        return
    if fourcc == "mjpeg":
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    elif fourcc == "yuyv":
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"YUYV"))
    else:
        raise ValueError(f"Unsupported fourcc: {fourcc} (use mjpeg or yuyv)")


def open_camera(
    device_index: int,
    width: int,
    height: int,
    fps: int,
    fourcc: str,
) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(device_index, cv2.CAP_V4L2)
    if not cap.isOpened():
        raise RuntimeError(
            f"Cannot open camera at index {device_index}\n  - {diagnose_camera(device_index)}"
        )

    set_fourcc(cap, fourcc)

    if width > 0:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    if height > 0:
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    if fps > 0:
        cap.set(cv2.CAP_PROP_FPS, fps)

    return cap


def probe_device(index: int) -> dict | None:
    cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
    if not cap.isOpened():
        cap.release()
        return None

    set_fourcc(cap, "mjpeg")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, DEFAULT_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, DEFAULT_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, DEFAULT_FPS)

    ok, frame = cap.read()
    info = {
        "index": index,
        "name": read_v4l2_device_name(index),
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "fps": cap.get(cv2.CAP_PROP_FPS),
        "readable": ok and frame is not None,
    }
    cap.release()
    return info


def list_video_devices(max_index: int = 10) -> list[dict]:
    devices = []
    for index in range(max_index):
        info = probe_device(index)
        if info is not None:
            devices.append(info)
    return devices


def read_frame_with_retry(cap: cv2.VideoCapture, retries: int = 30) -> tuple[bool, object]:
    for _ in range(retries):
        ok, frame = cap.read()
        if ok:
            return True, frame
        time.sleep(0.05)
    return False, None


def run_preview(
    device_index: int,
    width: int,
    height: int,
    fps: int,
    fourcc: str,
    mirror_preview: bool,
) -> int:
    cap = open_camera(device_index, width, height, fps, fourcc)

    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    actual_fps = cap.get(cv2.CAP_PROP_FPS)
    device_name = read_v4l2_device_name(device_index)

    print(
        f"AR0144 preview opened: device={device_index} ({device_name}) "
        f"{actual_width}x{actual_height} @ {actual_fps:.1f} fps, press 'q' to quit"
    )

    frame_count = 0
    start = time.monotonic()

    while True:
        ok, frame = read_frame_with_retry(cap)
        if not ok:
            print("Failed to read frame from camera", file=sys.stderr)
            cap.release()
            cv2.destroyAllWindows()
            return 1

        if mirror_preview:
            frame = cv2.flip(frame, 1)

        frame_count += 1
        elapsed = max(time.monotonic() - start, 1e-6)
        measured_fps = frame_count / elapsed

        overlay = (
            f"AR0144 dev={device_index}  "
            f"{frame.shape[1]}x{frame.shape[0]}  "
            f"fps={measured_fps:.1f}  q=quit"
        )
        cv2.putText(
            frame,
            overlay,
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
            cv2.LINE_AA,
        )
        cv2.imshow("ar0144_camera_test", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"Captured {frame_count} frames, average fps={measured_fps:.1f}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preview USB AR0144 camera (OpenCV + V4L2, no ROS)"
    )
    parser.add_argument("--device", type=int, default=0, help="V4L2 device index (/dev/videoN)")
    parser.add_argument(
        "--width",
        type=int,
        default=DEFAULT_WIDTH,
        help=f"Requested frame width (0=driver default, default {DEFAULT_WIDTH})",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=DEFAULT_HEIGHT,
        help=f"Requested frame height (0=driver default, default {DEFAULT_HEIGHT})",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=DEFAULT_FPS,
        help=f"Requested FPS (0=driver default, default {DEFAULT_FPS})",
    )
    parser.add_argument(
        "--fourcc",
        choices=("mjpeg", "yuyv", "auto"),
        default="mjpeg",
        help="Pixel format; mjpeg is recommended for USB bandwidth (default: mjpeg)",
    )
    parser.add_argument("--list", action="store_true", help="List probe-able camera indices")
    parser.add_argument(
        "--mirror",
        action="store_true",
        help="Horizontally flip preview (usually not needed for external camera)",
    )
    args = parser.parse_args()

    if args.list:
        devices = list_video_devices()
        if not devices:
            print("No camera devices found")
            return 1

        print("Index  Name                         Resolution   FPS    Readable")
        print("-----  ---------------------------  -----------  -----  --------")
        for dev in devices:
            readable = "yes" if dev["readable"] else "no"
            print(
                f"{dev['index']:<5}  "
                f"{dev['name'][:27]:<27}  "
                f"{dev['width']}x{dev['height']:<8}  "
                f"{dev['fps']:<5.0f}  "
                f"{readable}"
            )
        return 0

    return run_preview(
        args.device,
        args.width,
        args.height,
        args.fps,
        args.fourcc,
        args.mirror,
    )


if __name__ == "__main__":
    raise SystemExit(main())
