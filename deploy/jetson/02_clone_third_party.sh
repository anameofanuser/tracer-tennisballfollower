#!/usr/bin/env bash
# 克隆底盘第三方库（本仓库 .gitignore 未包含）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/env.sh"

SRC="${TRACER_ROOT}/src"
mkdir -p "${SRC}"

clone_if_missing() {
  local name="$1"
  local url="$2"
  if [[ -d "${SRC}/${name}/.git" ]]; then
    echo "已存在 ${SRC}/${name}，跳过 clone"
  else
    echo "==> git clone ${name}"
    git clone "${url}" "${SRC}/${name}"
  fi
}

clone_if_missing ugv_sdk https://github.com/westonrobot/ugv_sdk.git
clone_if_missing tracer_ros2 https://github.com/agilexrobotics/tracer_ros2.git

echo "完成。下一步：./03_build_workspace.sh"
