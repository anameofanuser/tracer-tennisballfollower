#!/usr/bin/env bash
# 记录检测与图像话题频率（另开终端跑 run_vision.sh 时使用）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/env.sh"

DURATION="${1:-15}"
echo "采样 ${DURATION}s（需 run_vision.sh 已在运行）..."
echo ""

echo "--- /camera/image_raw ---"
timeout "${DURATION}" ros2 topic hz /camera/image_raw 2>/dev/null || true
echo ""
echo "--- /yolov8/bounding_boxes ---"
timeout "${DURATION}" ros2 topic hz /yolov8/bounding_boxes 2>/dev/null || true
echo ""
echo "--- follower debug ---"
timeout 3 ros2 topic echo /tennis_ball_follower/debug_text --once 2>/dev/null || true
