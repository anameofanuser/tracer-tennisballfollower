#!/usr/bin/env bash
# 列出 V4L2 相机并可选预览
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/env.sh"

TEST_PY="${TRACER_ROOT}/src/test/ar0144_camera_test.py"
if [[ ! -f "${TEST_PY}" ]]; then
  echo "未找到 ${TEST_PY}" >&2
  exit 1
fi

if [[ "${1:-}" == "--list" ]] || [[ -z "${1:-}" ]]; then
  python3 "${TEST_PY}" --list
  echo ""
  echo "修改 deploy/jetson/config.env 中的 CAMERA_DEVICE_INDEX，然后 ./run_vision.sh"
  exit 0
fi

DEVICE="${1:-${CAMERA_DEVICE_INDEX}}"
python3 "${TEST_PY}" \
  --device "${DEVICE}" \
  --width "${CAMERA_WIDTH}" \
  --height "${CAMERA_HEIGHT}" \
  --fps "${CAMERA_FPS}"
