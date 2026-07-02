# 仓库依赖与完整工作空间组装说明

> **给维护者 / 课设报告 / AI 助手**：本 Git 仓库**只包含自研代码**（`tennisball_follower`、文档、`deploy/` 等）。  
> **底盘驱动与 SDK 不在本仓库内**，clone 后必须再执行下方 `git clone` 命令，否则无法编译 `tracer_base`、无法实车驱动 TRACER。

---

## 本仓库包含什么

| 路径 | 说明 | 是否在 GitHub |
|------|------|----------------|
| `src/tennisball_follower/` | 自研：摄像头、YOLO 检测、IBVS 跟随 | ✅ 是 |
| `src/test/` | 独立测试脚本（相机、检测） | ✅ 是 |
| `docs/` | 算法版本、平台、依赖说明 | ✅ 是 |
| `deploy/jetson/` | Jetson 部署脚本 | ✅ 是 |
| `models/best.onnx` | YOLOv8 ONNX 权重 | ❌ 默认忽略（见 `.gitignore`） |
| `build/` `install/` `log/` | colcon 编译产物 | ❌ 忽略 |
| `src/ugv_sdk/` | Weston Robot 底盘 SDK | ❌ **不在本仓库，需单独 clone** |
| `src/tracer_ros2/` | AgileX TRACER ROS 2 驱动 | ❌ **不在本仓库，需单独 clone** |

**原因**：`ugv_sdk` 与 `tracer_ros2` 为第三方开源项目，各自有独立 Git 历史与许可证；本课设仓库仅存档自研视觉与控制部分，避免嵌套子模块与版权混杂。

---

## 从 GitHub clone 后的必做步骤

以下假设工作空间根目录为 `~/TRACER`（Windows / Ubuntu / Jetson 路径可替换，但**目录结构须一致**）。

### 步骤 1：clone 本仓库

```bash
git clone https://github.com/<你的用户名>/TRACER.git ~/TRACER
cd ~/TRACER
```

### 步骤 2：clone 第三方底盘库（必做，否则缺 `tracer_base`）

```bash
cd ~/TRACER/src

git clone https://github.com/westonrobot/ugv_sdk.git
git clone https://github.com/agilexrobotics/tracer_ros2.git
```

克隆完成后目录应为：

```text
TRACER/
├── src/
│   ├── tennisball_follower/   ← 本仓库自带
│   ├── test/                  ← 本仓库自带
│   ├── ugv_sdk/               ← 步骤 2 单独 clone
│   └── tracer_ros2/           ← 步骤 2 单独 clone
├── models/
│   └── best.onnx              ← 需自行放置（见步骤 3）
└── deploy/
```

### 步骤 3：放置 ONNX 模型

`models/best.onnx` 默认不纳入 git。请任选其一：

- 从实验机拷贝到 `~/TRACER/models/best.onnx`
- 若已推送到 GitHub Release / 网盘，下载后放到该路径
- Jetson：`deploy/jetson/sync_from_laptop.sh --with-model`

### 步骤 4：安装 Python 推理依赖

```bash
python3 -m pip install onnxruntime-gpu --user   # 有 GPU
# 或：python3 -m pip install onnxruntime --user
```

笔记本 NVIDIA GPU 推理前还需：

```bash
source install/tennisball_follower/lib/tennisball_follower/setup_cuda_env.sh
```

Jetson 使用 JetPack 系统 CUDA，**不要** source 上述脚本（见 `deploy/jetson/README.md`）。

### 步骤 5：编译

```bash
cd ~/TRACER
source /opt/ros/humble/setup.bash

# 仅视觉包（不接底盘时）
colcon build --packages-select tennisball_follower

# 实车：需 ugv_sdk + tracer_ros2
colcon build --packages-up-to tracer_base tennisball_follower

source install/setup.bash
```

Jetson 上可用一键脚本：`deploy/jetson/02_clone_third_party.sh` + `03_build_workspace.sh`（内部即执行上述 clone 与 build）。

---

## 第三方仓库信息（写报告时可引用）

| 仓库 | 上游地址 | 用途 |
|------|----------|------|
| **ugv_sdk** | https://github.com/westonrobot/ugv_sdk | TRACER 底层 CAN 通信 SDK |
| **tracer_ros2** | https://github.com/agilexrobotics/tracer_ros2 | ROS 2 节点 `tracer_base`、消息与 launch |

本课设**自研部分**为 `tennisball_follower`（视觉检测 + IBVS 跟随）；底盘驱动沿用 AgileX / Weston Robot 官方开源实现，通过 `git clone` 集成进同一 colcon 工作空间。

---

## 仅视觉测试 vs 实车

| 场景 | 是否需要 `ugv_sdk` / `tracer_ros2` |
|------|--------------------------------------|
| 摄像头 + 检测 + 跟随（不发 `/cmd_vel` 到真车） | 否，只编 `tennisball_follower` 即可 |
| CAN + `tracer_base` + 实车运动 | **是，必须 clone 并编译** |

---

## 相关文档

- 快速开始：[README.md](../README.md)
- Jetson 部署：[deploy/jetson/README.md](../deploy/jetson/README.md)
- 算法版本：[algorithm_versions.md](algorithm_versions.md)
- 平台对照：[platforms.md](platforms.md)
