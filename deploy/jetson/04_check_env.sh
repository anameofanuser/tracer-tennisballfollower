#!/usr/bin/env bash
# 部署前自检
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/env.sh"

PASS=0
WARN=0
FAIL=0

ok()   { echo "[OK]   $*"; PASS=$((PASS + 1)); }
warn() { echo "[WARN] $*"; WARN=$((WARN + 1)); }
bad()  { echo "[FAIL] $*"; FAIL=$((FAIL + 1)); }

echo "=== TRACER Jetson 环境检查 ==="
echo "TRACER_ROOT=${TRACER_ROOT}"
echo ""

# ROS
if ros2 pkg list &>/dev/null; then
  ok "ROS 2 (${ROS_DISTRO}) 可用"
else
  bad "ROS 2 不可用"
fi

# 工作空间
if ros2 pkg prefix tennisball_follower &>/dev/null; then
  ok "tennisball_follower 已编译安装"
else
  bad "未找到 tennisball_follower，请运行 ./03_build_workspace.sh"
fi

if ros2 pkg prefix tracer_base &>/dev/null; then
  ok "tracer_base 已编译安装"
else
  warn "未找到 tracer_base（仅视觉测试可暂时忽略）"
fi

# 模型
if [[ -f "${MODEL_PATH}" ]]; then
  ok "模型文件存在: ${MODEL_PATH}"
else
  bad "模型不存在: ${MODEL_PATH}（从笔记本 scp models/best.onnx）"
fi

# onnxruntime
if python3 -c "import onnxruntime as ort; print('providers:', ort.get_available_providers())" 2>/dev/null; then
  ok "onnxruntime 可导入"
  if python3 -c "import onnxruntime as ort; assert 'CUDAExecutionProvider' in ort.get_available_providers()" 2>/dev/null; then
    ok "CUDAExecutionProvider 可用"
  else
    warn "无 CUDAExecutionProvider，launch 时用 device:=cpu 或安装 Jetson GPU wheel"
  fi
else
  bad "无法 import onnxruntime，请运行 ./01_install_deps.sh"
fi

# 相机
DEV="/dev/video${CAMERA_DEVICE_INDEX}"
if [[ -e "${DEV}" ]]; then
  ok "相机设备 ${DEV} 存在"
else
  warn "${DEV} 不存在，请插 USB 相机后运行 ./probe_camera.sh --list"
fi

# CAN（可选）
if ip link show "${CAN_INTERFACE}" &>/dev/null; then
  STATE=$(ip -br link show "${CAN_INTERFACE}" | awk '{print $3}')
  if [[ "${STATE}" == "UP" ]]; then
    ok "CAN ${CAN_INTERFACE} 已 UP"
  else
    warn "CAN ${CAN_INTERFACE} 存在但未 UP（实车前运行 run_tracer_base.sh 会自动 up）"
  fi
else
  warn "无 ${CAN_INTERFACE}（仅桌面视觉测试可忽略）"
fi

echo ""
echo "结果: ${PASS} OK, ${WARN} WARN, ${FAIL} FAIL"
if [[ "${FAIL}" -gt 0 ]]; then
  exit 1
fi
