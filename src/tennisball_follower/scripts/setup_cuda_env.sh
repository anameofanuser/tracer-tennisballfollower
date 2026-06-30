#!/usr/bin/env bash
# Source before ros2 launch when using device:=cuda
# Usage: source src/tennisball_follower/scripts/setup_cuda_env.sh

NVIDIA_BASE="${HOME}/.local/lib/python3.10/site-packages/nvidia"
CUDA_LIB_DIRS=(
  "${NVIDIA_BASE}/cublas/lib"
  "${NVIDIA_BASE}/cuda_runtime/lib"
  "${NVIDIA_BASE}/cudnn/lib"
  "${NVIDIA_BASE}/cufft/lib"
  "${NVIDIA_BASE}/curand/lib"
  "${NVIDIA_BASE}/cusolver/lib"
  "${NVIDIA_BASE}/cusparse/lib"
  "${NVIDIA_BASE}/nvjitlink/lib"
  "${NVIDIA_BASE}/cuda_nvrtc/lib"
)

CUDA_PATH=""
for dir in "${CUDA_LIB_DIRS[@]}"; do
  if [[ -d "${dir}" ]]; then
    CUDA_PATH="${CUDA_PATH:+${CUDA_PATH}:}${dir}"
  fi
done

if [[ -z "${CUDA_PATH}" ]]; then
  echo "CUDA pip libs not found under ${NVIDIA_BASE}" >&2
  return 1 2>/dev/null || exit 1
fi

export LD_LIBRARY_PATH="${CUDA_PATH}${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"
echo "LD_LIBRARY_PATH updated for onnxruntime CUDA"
