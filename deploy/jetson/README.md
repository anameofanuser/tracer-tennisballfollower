# Jetson Xavier NX 部署包

把本目录随 `TRACER` 仓库一起传到 Jetson，在 **NX 本机** 按顺序执行脚本即可。  
笔记本开发机路径示例：`/home/fyx/TRACER` → Jetson：`~/TRACER`。

---

## 一、传到 Jetson 的三种方式

### 方式 A：rsync（推荐，笔记本执行）

```bash
cd /home/fyx/TRACER/deploy/jetson
export JETSON_HOST=192.168.x.x      # Jetson IP
export JETSON_USER=jetson           # SSH 用户名

./sync_from_laptop.sh               # 不传模型（小）
./sync_from_laptop.sh --with-model  # 含 models/best.onnx
```

### 方式 B：tar 包 + U 盘

```bash
cd /home/fyx/TRACER/deploy/jetson
./pack_for_jetson.sh
# 或含模型：./pack_for_jetson.sh --with-model
# 拷贝 tracer_jetson_bundle.tar.gz 到 Jetson 后：
# tar xzf tracer_jetson_bundle.tar.gz -C ~
```

### 方式 C：git clone（Jetson 能访问你的远程仓库时）

```bash
git clone <你的仓库URL> ~/TRACER
cd ~/TRACER/src
# 本仓库不含底盘驱动，必须再 clone 两个第三方库（见 docs/dependencies.md）
git clone https://github.com/westonrobot/ugv_sdk.git
git clone https://github.com/agilexrobotics/tracer_ros2.git
# 模型需单独拷贝
scp 笔记本:/home/fyx/TRACER/models/best.onnx ~/TRACER/models/
```

或 clone 后执行：`./02_clone_third_party.sh`（与文档中的命令等价）。

---

## 二、Jetson 首次部署（SSH 登录 NX）

```bash
cd ~/TRACER/deploy/jetson
chmod +x *.sh

# 1. 系统依赖 + onnxruntime（需 sudo，约 10～30 分钟）
./01_install_deps.sh

# 2. 克隆底盘库 ugv_sdk、tracer_ros2
./02_clone_third_party.sh

# 3. colcon 编译 arm64
./03_build_workspace.sh

# 4. 自检
./04_check_env.sh

# 5. 查相机编号（USB AR0144）
./probe_camera.sh --list
# 编辑 config.env：CAMERA_DEVICE_INDEX=...
```

**配置**：复制或编辑 `config.env`（模型路径、相机 index、是否预览等）。

```bash
cp config.env.example config.env   # 可选
nano config.env
```

---

## 三、日常运行（两终端，与笔记本相同）

**终端 1 — 底盘**

```bash
cd ~/TRACER/deploy/jetson
./run_tracer_base.sh
```

**终端 2 — 视觉跟随**

```bash
cd ~/TRACER/deploy/jetson
./run_vision.sh
```

纯 SSH、无显示器：

```bash
./run_vision_headless.sh
```

测话题频率（另开终端，vision 已运行时）：

```bash
./bench_fps.sh 15
```

---

## 四、与笔记本的差异

| 项目 | 笔记本 | Jetson NX |
|------|--------|-----------|
| 架构 | amd64 | arm64 |
| CUDA | `source .../setup_cuda_env.sh` | **不需要**，用 JetPack 系统 CUDA |
| 相机 `device_index` | 常为 `2` | 常为 `0`，以 `probe_camera.sh` 为准 |
| 编译 | 本机 colcon | **必须在 NX 上** colcon build |

---

## 五、onnxruntime GPU（若 04_check_env 无 CUDA EP）

JetPack 版本不同，wheel 来源不同。常见做法：

```bash
# 1) 先试 NVIDIA 索引
python3 -m pip install --user --upgrade onnxruntime-gpu \
  --extra-index-url https://pypi.nvidia.com

# 2) 查 JetPack 版本
cat /etc/nv_tegra_release

# 3) 仍失败：先用 CPU 跑通联调
#    编辑 config.env: INFERENCE_DEVICE=cpu
#    或 run_vision.sh 会自动降级
```

课程报告可记录：笔记本 CUDA FPS vs Jetson CUDA/CPU FPS。

---

## 六、文件说明

| 文件 | 作用 |
|------|------|
| `config.env` | 路径、相机、模型、算法 profile |
| `env.sh` | source ROS + 工作空间（所有脚本共用） |
| `01_install_deps.sh` | apt + pip 依赖 |
| `02_clone_third_party.sh` | ugv_sdk、tracer_ros2 |
| `03_build_workspace.sh` | colcon build |
| `04_check_env.sh` | 部署自检 |
| `probe_camera.sh` | 相机列表 / 预览 |
| `run_tracer_base.sh` | CAN + 底盘 |
| `run_vision.sh` | 完整视觉链路 |
| `run_vision_headless.sh` | 无 GUI 预览 |
| `bench_fps.sh` | 话题 Hz 采样 |
| `sync_from_laptop.sh` | 笔记本 → Jetson rsync |
| `pack_for_jetson.sh` | 打 tar 包 |

---

## 七、报告用数据（建议记录）

```bash
./bench_fps.sh 20
ros2 topic echo /tennis_ball_follower/debug_text --once
```

对比项：推理 providers、图像 Hz、检测 Hz、实车是否需略降 `kp_lin`（`follower_params_v21_demo.yaml`）。

平台存档：`src/tennisball_follower/config/platforms/jetson_xavier_nx.yaml`  
移植完成后可打 tag：`platform-jetson-nx-v1.0`
