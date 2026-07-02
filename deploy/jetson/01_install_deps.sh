#!/usr/bin/env bash
# Jetson Xavier NX — 系统与 Python 依赖（需 sudo，首次部署运行一次）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=env.sh
source "${SCRIPT_DIR}/env.sh"

echo "==> TRACER Jetson 依赖安装 (ROS_DISTRO=${ROS_DISTRO})"

sudo apt-get update
sudo apt-get install -y \
  build-essential \
  cmake \
  git \
  python3-pip \
  python3-colcon-common-extensions \
  python3-rosdep \
  python3-vcstool \
  can-utils \
  v4l-utils \
  libopencv-dev \
  python3-opencv

# ROS 2 包（若已装 desktop 可跳过重复）
sudo apt-get install -y \
  "ros-${ROS_DISTRO}-cv-bridge" \
  "ros-${ROS_DISTRO}-image-transport" \
  "ros-${ROS_DISTRO}-camera-info-manager" \
  2>/dev/null || true

if ! command -v rosdep &>/dev/null; then
  sudo rosdep init 2>/dev/null || true
fi
rosdep update

echo "==> 安装 onnxruntime（Jetson arm64）"
python3 -m pip install --upgrade pip

# 优先 JetPack / NVIDIA 索引；失败则回退 CPU 版先跑通视觉
if ! python3 -m pip install --user onnxruntime-gpu 2>/dev/null; then
  echo "WARN: onnxruntime-gpu 默认 pip 失败，尝试 NVIDIA 索引..." >&2
  if ! python3 -m pip install --user onnxruntime-gpu \
    --extra-index-url https://pypi.nvidia.com 2>/dev/null; then
    echo "WARN: 安装 GPU 版失败，改用 onnxruntime (CPU) 以便先联调" >&2
    python3 -m pip install --user onnxruntime
    echo "    联调通过后请按 deploy/jetson/README.md 安装 Jetson 专用 GPU wheel"
  fi
fi

python3 -m pip install --user numpy pyyaml opencv-python-headless 2>/dev/null || true

echo ""
echo "完成。下一步："
echo "  cd ${TRACER_ROOT}/deploy/jetson"
echo "  ./02_clone_third_party.sh"
echo "  ./03_build_workspace.sh"
echo "  ./04_check_env.sh"
