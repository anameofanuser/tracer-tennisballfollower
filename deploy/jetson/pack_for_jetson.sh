#!/usr/bin/env bash
# 在【笔记本】上打包 tar.gz，U 盘拷到 Jetson 后：
#   tar xzf tracer_jetson_bundle.tar.gz -C ~
#   cd ~/TRACER/deploy/jetson && ./01_install_deps.sh ...
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TRACER_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
OUT="${1:-${TRACER_ROOT}/tracer_jetson_bundle.tar.gz}"

WITH_MODEL=false
if [[ "${2:-}" == "--with-model" ]] || [[ "${1:-}" == "--with-model" ]]; then
  WITH_MODEL=true
  OUT="${TRACER_ROOT}/tracer_jetson_bundle.tar.gz"
fi

EXCLUDES=(
  --exclude='./build'
  --exclude='./install'
  --exclude='./log'
  --exclude='./.git'
  --exclude='./src/ugv_sdk'
  --exclude='./src/tracer_ros2'
  --exclude='./__pycache__'
)

if [[ "${WITH_MODEL}" == false ]]; then
  EXCLUDES+=(--exclude='./models')
  echo "未包含 models/；加 --with-model 可打包 best.onnx"
fi

cd "${TRACER_ROOT}/.."
BASENAME="$(basename "${TRACER_ROOT}")"
tar czf "${OUT}" "${EXCLUDES[@]}" "${BASENAME}/"

echo "已生成: ${OUT}"
echo "Jetson 上: mkdir -p ~ && tar xzf tracer_jetson_bundle.tar.gz -C ~"
