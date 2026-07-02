#!/usr/bin/env bash
# 终端 1：CAN + tracer_base（实车先开此脚本）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/env.sh"

echo "==> 配置 CAN ${CAN_INTERFACE} @ ${CAN_BITRATE}"
sudo modprobe gs_usb 2>/dev/null || true
if ip link show "${CAN_INTERFACE}" &>/dev/null; then
  sudo ip link set "${CAN_INTERFACE}" down 2>/dev/null || true
  sudo ip link set "${CAN_INTERFACE}" up type can bitrate "${CAN_BITRATE}"
else
  echo "WARN: ${CAN_INTERFACE} 不存在，请检查 USB-CAN 适配器" >&2
fi

ip link show "${CAN_INTERFACE}" || true
echo "==> 启动 tracer_base"
exec ros2 launch tracer_base tracer_base.launch.py
