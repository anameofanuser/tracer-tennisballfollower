#!/usr/bin/env bash
# SSH 无显示器：关闭 OpenCV 预览窗口
export SHOW_PREVIEW=false
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${SCRIPT_DIR}/run_vision.sh"
