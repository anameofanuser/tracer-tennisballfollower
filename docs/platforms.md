# 平台存档：笔记本 vs Jetson Xavier NX

课程设计中**控制算法版本**与**部署平台**分开记录：同一套 v1.0 算法可在两平台各有一份参数与启动说明。

> 两平台均需先按 [dependencies.md](dependencies.md) 组装完整工作空间（`ugv_sdk`、`tracer_ros2` 不在本 Git 仓库内，须 `git clone`）。

## 平台对照

| 项目 | 当前（开发机） | Jetson Xavier NX（计划） |
|------|----------------|---------------------------|
| 主机 | Legion Y7000P, RTX 4060 | ARM Cortex-A57 + Volta GPU |
| ROS | Humble, amd64 | Humble, **arm64** |
| 推理 | `onnxruntime-gpu` + `setup_cuda_env.sh`（pip CUDA 库） | JetPack 自带 CUDA；可用 `onnxruntime-gpu` 或 **TensorRT** |
| 相机 | USB AR0144, `device_index:=2`, 1280×720 MJPEG | 需重测 `--list`；可能 CSI |
| CAN / 底盘 | 同左 | 同左 |
| 典型 FPS | 纯检测 ~35（CUDA） | 待测；TensorRT 通常更高 |

## Jetson 一键部署

完整脚本在 **[deploy/jetson/README.md](../deploy/jetson/README.md)**。

**笔记本传代码：**

```bash
cd TRACER/deploy/jetson
export JETSON_HOST=192.168.x.x
./sync_from_laptop.sh --with-model
```

**Jetson 上（首次）：**

```bash
cd ~/TRACER/deploy/jetson
./01_install_deps.sh && ./02_clone_third_party.sh && ./03_build_workspace.sh
./04_check_env.sh
./probe_camera.sh --list   # 改 config.env 里 CAMERA_DEVICE_INDEX
```

**日常两终端：**

```bash
./run_tracer_base.sh   # 终端 1
./run_vision.sh        # 终端 2（无需 setup_cuda_env.sh）
```

## 平台参数存档（建议）

在 `src/tennisball_follower/config/platforms/` 放平台备注；控制参数用 `config/follower_params_*.yaml`：

```text
src/tennisball_follower/config/platforms/
  laptop_y7000p.yaml
  jetson_xavier_nx.yaml
```

## Git tag 建议

- 算法：`algo-v1.0-p-ibvs`
- 平台移植完成：`platform-jetson-nx-v1.0`

两者正交，报告里可写：「算法 v1.0 在笔记本验证通过，NX 上复现 tag `platform-jetson-nx-v1.0`」。
