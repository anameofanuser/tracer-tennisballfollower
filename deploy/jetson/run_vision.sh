#!/usr/bin/env bash
# 终端 2：摄像头 + YOLO + 跟随（Jetson 默认参数，无需 setup_cuda_env.sh）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/env.sh"

if [[ ! -f "${MODEL_PATH}" ]]; then
  echo "模型不存在: ${MODEL_PATH}" >&2
  echo "从笔记本执行: deploy/jetson/sync_from_laptop.sh --with-model" >&2
  exit 1
fi

DEVICE_ARG="${INFERENCE_DEVICE}"
if ! python3 -c "import onnxruntime as ort; assert 'CUDAExecutionProvider' in ort.get_available_providers()" 2>/dev/null; then
  if [[ "${INFERENCE_DEVICE}" == "cuda" ]]; then
    echo "WARN: CUDA EP 不可用，改用 device:=cpu" >&2
    DEVICE_ARG="cpu"
  fi
fi

echo "==> bringup_all"
echo "    model=${MODEL_PATH}"
echo "    camera=/dev/video${CAMERA_DEVICE_INDEX} ${CAMERA_WIDTH}x${CAMERA_HEIGHT}"
echo "    device=${DEVICE_ARG} profile=${FOLLOWER_PROFILE} preview=${SHOW_PREVIEW}"

exec ros2 launch tennisball_follower bringup_all.launch.py \
  model_path:="${MODEL_PATH}" \
  device:="${DEVICE_ARG}" \
  device_index:="${CAMERA_DEVICE_INDEX}" \
  width:="${CAMERA_WIDTH}" \
  height:="${CAMERA_HEIGHT}" \
  fps:="${CAMERA_FPS}" \
  fourcc:="${CAMERA_FOURCC}" \
  follower_profile:="${FOLLOWER_PROFILE}" \
  show_preview:="${SHOW_PREVIEW}"
