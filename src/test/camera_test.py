#!/usr/bin/env python3
"""Standalone webcam test (no ROS). Run: python3 src/test/camera_test.py"""

import argparse
import os
import subprocess
import sys
import time

import cv2


def diagnose_camera(device_index: int) -> str:
    dev = f"/dev/video{device_index}"
    hints = []

    if not os.path.exists(dev):
        hints.append(f"{dev} 不存在（驱动未加载、摄像头被禁用、或合盖休眠后设备丢失）")
    else:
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
                hints.append("常见占用：ros2 launch / webcam_publisher / 其他视频软件")
        except FileNotFoundError:
            pass

    hints.append("可先执行：python3 src/test/camera_test.py --list")
    hints.append("若刚跑过 ROS：Ctrl+C 停掉 bringup_all，或 pkill -f webcam_publisher")
    hints.append("仍不行：注销重登 / 重启；联想本检查 Fn+摄像头快捷键是否关闭")
    return "\n  - ".join(hints)


def open_camera(device_index: int, width: int, height: int) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(device_index, cv2.CAP_V4L2)
    if not cap.isOpened():
        raise RuntimeError(
            f"Cannot open camera at index {device_index}\n  - {diagnose_camera(device_index)}"
        )

    if width > 0:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    if height > 0:
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    return cap


def list_video_devices(max_index: int = 10) -> list[int]:
    """Probe /dev/video* indices that OpenCV can open."""
    available = []
    for index in range(max_index):
        cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
        if cap.isOpened():
            available.append(index)
            cap.release()
    return available


def read_frame_with_retry(cap: cv2.VideoCapture, retries: int = 30) -> tuple[bool, object]:
    for _ in range(retries):
        ok, frame = cap.read()
        if ok:
            return True, frame
        time.sleep(0.05)
    return False, None


def run_preview(
    device_index: int, width: int, height: int, mirror_preview: bool
) -> int:
    cap = open_camera(device_index, width, height)

    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(
        f"Camera {device_index} opened: "
        f"{actual_width}x{actual_height}, press 'q' to quit"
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
        fps = frame_count / elapsed

        overlay = (
            f"device={device_index}  "
            f"{frame.shape[1]}x{frame.shape[0]}  "
            f"fps={fps:.1f}  q=quit"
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
        cv2.imshow("camera_test", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"Captured {frame_count} frames, average fps={fps:.1f}")
    return 0


def run_headless(device_index: int, width: int, height: int, frames: int) -> int:
    cap = open_camera(device_index, width, height)

    actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"Camera {device_index} opened: {actual_width}x{actual_height}")

    start = time.monotonic()
    for i in range(frames):
        ok, frame = read_frame_with_retry(cap)
        if not ok:
            print(f"Failed to read frame {i + 1}/{frames}", file=sys.stderr)
            cap.release()
            return 1

    elapsed = max(time.monotonic() - start, 1e-6)
    cap.release()
    print(f"Read {frames} frames in {elapsed:.2f}s ({frames / elapsed:.1f} fps)")
    print(f"Last frame shape: {frame.shape}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Test built-in webcam with OpenCV")
    parser.add_argument("--device", type=int, default=0, help="Camera device index")
    parser.add_argument("--width", type=int, default=640, help="Frame width (0=driver default)")
    parser.add_argument("--height", type=int, default=480, help="Frame height (0=driver default)")
    parser.add_argument("--list", action="store_true", help="List available camera indices")
    parser.add_argument(
        "--mirror",
        action="store_true",
        help="Horizontally flip preview for selfie-style viewing",
    )
    parser.add_argument("--headless", action="store_true", help="Read frames without GUI")
    parser.add_argument("--frames", type=int, default=30, help="Frames to read in headless mode")
    args = parser.parse_args()

    if args.list:
        devices = list_video_devices()
        if devices:
            print("Available camera indices:", ", ".join(str(i) for i in devices))
        else:
            print("No camera devices found")
            return 1
        return 0

    if args.headless:
        return run_headless(args.device, args.width, args.height, args.frames)

    return run_preview(args.device, args.width, args.height, args.mirror)


if __name__ == "__main__":
    raise SystemExit(main())
