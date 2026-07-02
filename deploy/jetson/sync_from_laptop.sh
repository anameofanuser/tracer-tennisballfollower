#!/usr/bin/env bash
# 在【笔记本】上运行：把 TRACER 工作空间同步到 Jetson
# 用法：
#   export JETSON_HOST=192.168.1.50 JETSON_USER=jetson
#   ./sync_from_laptop.sh
#   ./sync_from_laptop.sh --with-model    # 同时传 models/best.onnx
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TRACER_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

JETSON_USER="${JETSON_USER:-jetson}"
JETSON_HOST="${JETSON_HOST:-}"
JETSON_PORT="${JETSON_PORT:-22}"
REMOTE_DIR="${REMOTE_DIR:-${JETSON_USER}@${JETSON_HOST}:~/TRACER}"

WITH_MODEL=false
for arg in "$@"; do
  case "${arg}" in
    --with-model) WITH_MODEL=true ;;
    -h|--help)
      sed -n '1,12p' "$0"
      exit 0
      ;;
    *)
      echo "未知参数: ${arg}" >&2
      exit 1
      ;;
  esac
done

if [[ -z "${JETSON_HOST}" ]]; then
  echo "请设置 JETSON_HOST，例如：" >&2
  echo "  export JETSON_HOST=192.168.1.50" >&2
  echo "  export JETSON_USER=jetson   # 可选，默认 jetson" >&2
  exit 1
fi

RSYNC_EXCLUDES=(
  --exclude '.git/'
  --exclude 'build/'
  --exclude 'install/'
  --exclude 'log/'
  --exclude '__pycache__/'
  --exclude '*.pyc'
  --exclude 'src/ugv_sdk/'
  --exclude 'src/tracer_ros2/'
)

if [[ "${WITH_MODEL}" == false ]]; then
  RSYNC_EXCLUDES+=(--exclude 'models/')
  echo "提示: 未传 models/，Jetson 上需单独 scp best.onnx 或使用 --with-model"
fi

echo "==> rsync ${TRACER_ROOT} -> ${REMOTE_DIR}"
rsync -avz --progress -e "ssh -p ${JETSON_PORT}" \
  "${RSYNC_EXCLUDES[@]}" \
  "${TRACER_ROOT}/" \
  "${REMOTE_DIR}/"

echo ""
echo "==> 远程 chmod deploy 脚本"
ssh -p "${JETSON_PORT}" "${JETSON_USER}@${JETSON_HOST}" \
  "chmod +x ~/TRACER/deploy/jetson/*.sh"

echo ""
echo "完成。SSH 登录 Jetson 后："
echo "  cd ~/TRACER/deploy/jetson"
echo "  ./01_install_deps.sh      # 首次"
echo "  ./02_clone_third_party.sh"
echo "  ./03_build_workspace.sh"
echo "  ./04_check_env.sh"
echo "  ./probe_camera.sh --list"
echo "  ./run_vision.sh"
