#!/usr/bin/env bash
# 在 Jetson 本机 colcon 编译（arm64）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/env.sh"

cd "${TRACER_ROOT}"

if [[ ! -d src/ugv_sdk ]] || [[ ! -d src/tracer_ros2 ]]; then
  echo "缺少第三方库，请先运行 ./02_clone_third_party.sh" >&2
  exit 1
fi

echo "==> rosdep install"
rosdep install --from-paths src --ignore-src -r -y || true

echo "==> colcon build"
colcon build --packages-up-to tracer_base tennisball_follower \
  --cmake-args -DCMAKE_BUILD_TYPE=Release

rm -rf log

echo ""
echo "编译完成。请执行："
echo "  source ${TRACER_ROOT}/install/setup.bash"
echo "  ./04_check_env.sh"
