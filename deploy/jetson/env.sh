#!/usr/bin/env bash
# 所有 Jetson 脚本共用环境。用法：source deploy/jetson/env.sh

_DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ -f "${_DEPLOY_DIR}/config.env" ]]; then
  # shellcheck source=config.env
  source "${_DEPLOY_DIR}/config.env"
fi

export TRACER_ROOT="${TRACER_ROOT:-${HOME}/TRACER}"
export ROS_DISTRO="${ROS_DISTRO:-humble}"

if [[ -f "/opt/ros/${ROS_DISTRO}/setup.bash" ]]; then
  # shellcheck source=/dev/null
  source "/opt/ros/${ROS_DISTRO}/setup.bash"
else
  echo "WARN: /opt/ros/${ROS_DISTRO}/setup.bash 不存在，请先安装 ROS 2 Humble" >&2
fi

if [[ -f "${TRACER_ROOT}/install/setup.bash" ]]; then
  # shellcheck source=/dev/null
  source "${TRACER_ROOT}/install/setup.bash"
fi

# Jetson：使用系统 JetPack CUDA，不加载笔记本 pip nvidia 库
unset TRACER_CUDA_SETUP
