# 平台存档：笔记本 vs Jetson Xavier NX

课程设计中**控制算法版本**与**部署平台**分开记录：同一套 v1.0 算法可在两平台各有一份参数与启动说明。

## 平台对照

| 项目 | 当前（开发机） | Jetson Xavier NX（计划） |
|------|----------------|---------------------------|
| 主机 | Legion Y7000P, RTX 4060 | ARM Cortex-A57 + Volta GPU |
| ROS | Humble, amd64 | Humble, **arm64** |
| 推理 | `onnxruntime-gpu` + `setup_cuda_env.sh`（pip CUDA 库） | JetPack 自带 CUDA；可用 `onnxruntime-gpu` 或 **TensorRT** |
| 相机 | USB AR0144, `device_index:=2`, 1280×720 MJPEG | 需重测 `--list`；可能 CSI |
| CAN / 底盘 | 同左 | 同左 |
| 典型 FPS | 纯检测 ~35（CUDA） | 待测；TensorRT 通常更高 |

## Jetson 移植检查清单

```bash
# 1. 系统与 ROS（NX 上）
# JetPack + ROS 2 Humble arm64 按官方文档安装

# 2. 工作空间
cd ~/TRACER
colcon build --packages-select tennisball_follower tracer_base ...
source install/setup.bash

# 3. 推理依赖（二选一，课程报告可对比）
python3 -m pip install onnxruntime-gpu --user
# 或导出 TensorRT engine，改 yolov8_detector 加载路径（待实现）

# 4. CUDA 环境
# NX 上一般不需要笔记本的 setup_cuda_env.sh（pip nvidia 库）
# 确认：python3 -c "import onnxruntime as ort; print(ort.get_available_providers())"

# 5. 相机
python3 src/test/ar0144_camera_test.py --list
# 更新 launch 的 device_index / width / height

# 6. 控制算法
# 逻辑可不变，用 config/versions/v1.0_p_ibvs_stable.yaml
# 速度可能需略降（kp_lin / max_linear）按实车再调
```

## 平台参数存档（建议）

在 `src/tennisball_follower/config/platforms/` 下放**仅平台相关**备注（相机、推理设备），控制增益仍引用 `config/versions/`：

```text
src/tennisball_follower/config/platforms/
  laptop_y7000p.yaml
  jetson_xavier_nx.yaml
```

## Git tag 建议

- 算法：`algo-v1.0-p-ibvs`
- 平台移植完成：`platform-jetson-nx-v1.0`

两者正交，报告里可写：「算法 v1.0 在笔记本验证通过，NX 上复现 tag `platform-jetson-nx-v1.0`」。
