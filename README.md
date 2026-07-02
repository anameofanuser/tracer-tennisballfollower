# TRACER 网球捡球机器人

基于 **AgileX TRACER** 底盘的 ROS 2 网球跟随/捡球工作空间。视觉链路：**USB AR0144 摄像头 → YOLOv8 ONNX（onnxruntime）→ 检测框 → /cmd_vel 跟随**。

> **课程设计 / 版本存档**：控制算法与平台移植见 [docs/algorithm_versions.md](docs/algorithm_versions.md)、[docs/platforms.md](docs/platforms.md)。  
> **Jetson Xavier NX 部署**：见 [deploy/jetson/README.md](deploy/jetson/README.md)（rsync / tar 传代码 + 一键脚本）。

> **文档维护约定**：修改启动方式、话题名、依赖、目录结构、速度参数或核心节点逻辑时，请同步更新本 README。

---

## ⚠️ 从 GitHub clone 后必读

本仓库**不包含**底盘第三方代码。clone 本仓库后，**必须**在 `src/` 下再执行：

```bash
cd ~/TRACER/src
git clone https://github.com/westonrobot/ugv_sdk.git
git clone https://github.com/agilexrobotics/tracer_ros2.git
```

否则无法编译/运行 `tracer_base`，实车 CAN 驱动不可用。  
另需自行放置 `models/best.onnx`（默认不纳入 git）。

完整说明（含目录结构、仅视觉 vs 实车、Jetson 脚本）：**[docs/dependencies.md](docs/dependencies.md)**

---

## 系统架构

```text
USB AR0144 摄像头 (V4L2, /dev/video2)
  webcam_publisher.py
    → /camera/image_raw
    → yolov8_detector.py（onnxruntime，可弹窗预览）
    → /yolov8/bounding_boxes
    → tennis_ball_follower.py
    → /cmd_vel
    → tracer_base → TRACER 底盘
```

## 控制方式：基于图像的视觉伺服（IBVS）

本系统属于 **基于图像的视觉伺服（Image-Based Visual Servoing, IBVS）**，**不是**基于位置的视觉伺服（PBVS）。

| | 本系统（IBVS） | 位置视觉伺服（PBVS） |
|---|---|---|
| 输入 | 图像里检测框的**像素位置**和**面积** | 球在相机/世界坐标系下的 **3D 位姿** |
| 转向 | 球心偏离画面中心的横向误差 → `angular.z` | 根据 3D 目标方位角计算 |
| 前进 | 检测框面积占画面比例（越大越近）→ `linear.x` | 根据 3D 距离计算 |
| 是否用里程计/定位 | **不用** | 通常需要 |
| 是否用深度相机 | **不用**（面积近似距离） | 常用深度或立体视觉 |

控制逻辑（`tennis_ball_follower.py`）直接在图像域闭环：

- **横向**：`error_x = 球心 x − 画面中心 x` → 比例控制转向（`kp_ang=0.9`，上限 `max_angular=0.45`）
- **纵向**：对准后按 `area_ratio` 缓慢前进；**停车**须球在画面**横向居中**，且球心/框底足够靠下（见 `stop_*` 参数）；面积过大作备用
- **丢球**：`SEARCH` 状态慢速原地旋转；短时丢检保留上一帧目标（`lost_timeout`），避免球出画面底部立刻乱转
- **STOP 不是退出程序**：只是 `cmd_vel=0` 的跟随状态；检测框在阈值附近抖动时可能短暂 STOP↔TRACK，已用居中条件 + 滞回缓解

这是简化的 IBVS（启发式 P 控制），没有完整的图像交互矩阵，但本质仍是**看图像误差直接发速度**，不是先估计世界坐标再规划。

---

## 快速开始

### 1. 环境（一次性）

```bash
# ROS 2 Humble 已安装前提下，给系统 Python 装 onnxruntime
python3 -m pip install onnxruntime-gpu --user   # 有 GPU
# 或：python3 -m pip install onnxruntime --user  # 仅 CPU

# GPU 还需 CUDA 运行库（若已按本项目配置可跳过）
# 见下方「GPU 推理」

# 第三方底盘库（不在本 GitHub 仓库内，必做 — 见 docs/dependencies.md）
cd ~/TRACER/src
git clone https://github.com/westonrobot/ugv_sdk.git
git clone https://github.com/agilexrobotics/tracer_ros2.git
```

### 2. 编译

```bash
cd /home/fyx/TRACER
colcon build --packages-select tennisball_follower
rm -rf log    # colcon 会自动生成编译 log，用完即删即可
source install/setup.bash
```

### 3. 实车运行（两终端）

底盘和视觉是**两个独立 launch**，日常习惯**开两个终端**分开跑。  
**终端 1** 管 CAN + 底盘；**终端 2** 管摄像头 + 检测 + 跟随。先开终端 1，再开终端 2。

**终端 1 — 底盘（先开，保持运行）**

```bash
# 重启/拔插 USB-CAN 后可能需要（can0 已 UP 可跳过）
sudo modprobe gs_usb
sudo ip link set can0 up type can bitrate 500000

source /opt/ros/humble/setup.bash
source /home/fyx/TRACER/install/setup.bash
ros2 launch tracer_base tracer_base.launch.py
```

**终端 2 — 视觉跟随（底盘起来后再开）**

```bash
source /opt/ros/humble/setup.bash
source /home/fyx/TRACER/install/setup.bash
source install/tennisball_follower/lib/tennisball_follower/setup_cuda_env.sh

ros2 launch tennisball_follower bringup_all.launch.py \
  model_path:=/home/fyx/TRACER/models/best.onnx \
  device:=cuda \
  show_preview:=true
```

默认 `follower_profile:=v21_demo`（v2.1 丝滑 PD）。换算法版本：

```bash
  follower_profile:=demo        # v1.0
  follower_profile:=v11_demo      # v1.1
  follower_profile:=v20_demo    # v2.0 PD
  follower_profile:=v21_demo    # v2.1（默认）
```

**停止**：先 **Ctrl+C** 停终端 2（视觉），再停终端 1（底盘）。

预览窗口 **`tennisball_detection`**：绿框 + HUD（SEARCH / TRACK / STOP、FPS）。按 `q` 只关窗口；无显示器加 `show_preview:=false`。

#### CAN 速查（只在终端 1 需要）

| 命令 | 何时跑 |
|------|--------|
| `sudo modprobe gs_usb` | 重启后、`can0` 不存在时 |
| `sudo ip link set can0 up type can bitrate 500000` | `can0` 为 DOWN、拔插适配器后 |

```bash
ip link show can0    # 应 state UP
candump can0         # 小车上电后有数据（Ctrl+C 退出）
```

### 4. 仅视觉测试（单终端，不接底盘）

不让车动、只测摄像头和检测时，**只开终端 2**，不需要 CAN 和 `tracer_base`。

```bash
source /opt/ros/humble/setup.bash
source install/setup.bash

ros2 launch tennisball_follower bringup_all.launch.py \
  model_path:=/home/fyx/TRACER/models/best.onnx
```

GPU：终端里先 `source install/tennisball_follower/lib/tennisball_follower/setup_cuda_env.sh`，再加 `device:=cuda`。  
日志应出现：`onnxruntime_providers=['CUDAExecutionProvider', ...]`

### 5. 接底盘补充说明

#### 车不动？常见原因

TRACER 通过 **CAN 转 USB**（`can0`）与底盘通信；`tracer_base` 只在终端 1 跑。  
首次调试可装：`sudo apt install -y can-utils`

1. **遥控器模式不对（很常见）**  
   TRACER 要接受 `/cmd_vel`，底盘通常需处于 **CAN 控制模式**（`control_mode = 1`）。  
   - 遥控器**建议开着**（AgileX 常作安全链路）  
   - 模式开关（常见是 **SWB**）拨到**中间档**（CAN / 指令控制），不是纯遥控档  
   - 查看：`ros2 topic echo /tracer_status` 里的 `control_mode`  
     - `0` = STANDBY（不动）  
     - `1` = CAN（应能响应 `/cmd_vel`）  
     - `3` = RC（只听遥控器）

2. **视觉没发出前进指令**  
   `tennis_ball_follower` 逻辑：  
   - 没检测到球 → 只有慢速旋转搜索（`linear.x = 0`）  
   - 检测到球但不在画面中心 → 只转向，不前进  
   - 球在中心且不够近 → 才前进  
   看：`ros2 topic echo /tennis_ball_follower/debug_text`（`SEARCH` / `TRACK` / `STOP`）

3. **CAN 未通**  
   `ip link show can0` 非 UP，或 `tracer_base` 启动报错。

**快速自检（第三个终端）：**

```bash
source /opt/ros/humble/setup.bash
source /home/fyx/TRACER/install/setup.bash

ros2 topic echo /cmd_vel                          # 有没有速度指令？
ros2 topic echo /tracer_status                      # control_mode 是否为 1？
ros2 topic echo /tennis_ball_follower/debug_text    # 是否在 TRACK？

# 绕过视觉，直接测底盘（SWB 已在 CAN 档时）
ros2 topic pub --rate 10 /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.1}, angular: {z: 0.0}}"
```

#### 怎么看运行日志

| 位置 | 内容 |
|------|------|
| **两个 launch 终端** | 实时输出（首选，直接看） |
| `~/.ros/log/` | ROS 2 运行日志（仅排查 launch 问题时再看） |

> **编译 log**（`TRACER/log/`）是 `colcon build` 自动生成的，**不必保留**；编译完 `rm -rf log` 即可。排查编译错误时再看终端输出或临时保留当次 log。

```bash
# 仅需查 ROS 运行日志时
ls -lt ~/.ros/log/ | head -5
```

---

## 独立测试（不依赖 ROS）

```bash
# USB AR0144 摄像头预览（先确认 device=2）
python3 src/test/ar0144_camera_test.py --list
python3 src/test/ar0144_camera_test.py --device 2

# 通用摄像头测试
python3 src/test/camera_test.py --list
python3 src/test/camera_test.py --device 2

# 摄像头 + 检测画框（默认 USB 相机 device=2, 1280x720）
source install/tennisball_follower/lib/tennisball_follower/setup_cuda_env.sh  # GPU 时需要
python3 src/test/tennisball_detect_test.py --cuda
python3 src/test/tennisball_detect_test.py --device 2 --cuda
```

---

## 相机安装（USB AR0144）

- 默认设备：**`/dev/video2`**（`DECXIN CAMERA`，1280×720 @ 60fps MJPEG）
- 摄像头朝向 = 小车**前进方向**，镜头略向下看地面
- 固定在车顶中轴线；外置相机**不需要** `flip_horizontal`（默认 `false`）
- 换电脑或拔插 USB 后先跑：`python3 src/test/ar0144_camera_test.py --list`

**是否需要标定？**

| 场景 | 是否需要 |
|------|----------|
| 当前 IBVS 跟球（看框中心 + 面积） | **不必**，可直接跑 |
| 更准的距离（不靠框面积近似） | 建议做 **相机内参标定**（`camera_calibration`） |
| 球在 3D 世界坐标 / 多机协同 | 需要内参 + **外参/手眼标定** |

`webcam_publisher` 发布的 `camera_info` 目前是**粗略占位**（fx≈图像宽度），够跟随用；以后要做测距或落点预测再标定即可。

---

## 跟随参数（仅 demo 配置）

`src/tennisball_follower/config/` 只保留展示/实车用参数：

| follower_profile | 文件 | 算法 |
|------------------|------|------|
| `demo` | `follower_params_demo.yaml` | v1.0 P |
| `v11_demo` | `follower_params_v11_demo.yaml` | v1.1 死区 |
| `v20_demo` | `follower_params_v20_demo.yaml` | v2.0 PD |
| **`v21_demo`（默认）** | `follower_params_v21_demo.yaml` | v2.1 丝滑 PD |

版本演进与 Git tag 见 [docs/algorithm_versions.md](docs/algorithm_versions.md)。开阔平地试跑，建议有人看护。

---

## 目录结构

```text
TRACER/
├── README.md
├── models/best.onnx              # YOLOv8 模型（本地，不纳入 git）
├── src/
│   ├── tennisball_follower/      # 自研：摄像头、检测、跟随
│   │   ├── scripts/
│   │   │   ├── yolo_onnx_inference.py
│   │   │   ├── webcam_publisher.py
│   │   │   ├── yolov8_detector.py
│   │   │   ├── tennis_ball_follower.py
│   │   │   └── setup_cuda_env.sh
│   │   └── launch/bringup_all.launch.py
│   ├── tracer_ros2/              # 第三方：git clone（不在本仓库）
│   ├── ugv_sdk/                  # 第三方：git clone（不在本仓库）
│   └── test/
│       ├── camera_test.py
│       └── tennisball_detect_test.py
├── build/ install/               # colcon 产物（log/ 可编译后删除）
```

---

## 主要 ROS 话题

| 话题 | 说明 |
|------|------|
| `/camera/image_raw` | 摄像头图像 |
| `/yolov8/bounding_boxes` | 检测结果 |
| `/cmd_vel` | 底盘速度指令 |
| `/tennis_ball_follower/debug_text` | 跟随状态（SEARCH / TRACK / STOP） |

### 常用调试

```bash
ros2 topic hz /camera/image_raw
ros2 topic echo /yolov8/bounding_boxes
ros2 topic echo /tennis_ball_follower/debug_text
ros2 topic echo /cmd_vel
```

---

## 关键 launch 参数

| 参数 | 默认 | 说明 |
|------|------|------|
| `model_path` | （必填） | `models/best.onnx` |
| `device` | `cpu` | 推理设备：`cpu` / `cuda` |
| `show_preview` | `true` | 弹出检测预览（含 FPS） |
| `flip_horizontal` | `false` | 外置 USB 相机一般不需镜像；内置前置可设 `true` |
| `device_index` | `2` | USB AR0144（`DECXIN CAMERA`） |
| `width` / `height` | `1280` / `720` | 采集分辨率 |
| `fps` | `60` | 采集帧率 |
| `fourcc` | `mjpeg` | USB 高帧率推荐 MJPEG |
| `conf_threshold` | `0.50` | 检测置信度阈值 |
| `follower_profile` | `v21_demo` | `demo` / `v11_demo` / `v20_demo` / `v21_demo` |

---

## 环境说明

- **无需 `conda activate yolo`**：ROS 节点使用系统 Python + onnxruntime
- OpenCV 4.5.4（系统 apt）仅用于图像处理；**推理由 onnxruntime 负责**
- `build/`、`install/` 为 colcon 自动生成；`log/` 同理但**不必保留**，`colcon build` 后 `rm -rf log` 即可

---

## 已知限制

- **IBVS 简化版**：距离靠框面积近似，无深度测距，精度受光照/角度影响
- 预览按 `q` 关闭后节点仍运行；完全退出用 `Ctrl+C` 停 launch

---

## 相关文档

- **依赖与 clone 后组装**：[docs/dependencies.md](docs/dependencies.md)（`ugv_sdk` / `tracer_ros2` 必 clone）
- 视觉包：`src/tennisball_follower/README.md`
- 底盘 CAN：`src/tracer_ros2/README.md`（clone 后才有此路径）
