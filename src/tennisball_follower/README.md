# tennisball_follower

自研视觉包。总览见 [README.md](../../README.md)。

## 数据流

```text
webcam_publisher → /camera/image_raw → yolov8_detector → /yolov8/bounding_boxes → tennis_ball_follower → /cmd_vel
```

## 关键文件

| 文件 | 说明 |
|------|------|
| `scripts/control/` | 各版控制算法（p / pd / smooth_pd） |
| `config/follower_params_*_demo.yaml` | 跟随参数（仅 demo） |
| `setup_cuda_env.sh` | GPU 推理前 source |
| `bringup_all.launch.py` | 一键启动 |

## 跟随 profile（默认 v21_demo）

| profile | 版本 |
|---------|------|
| `demo` | v1.0 |
| `v11_demo` | v1.1 |
| `v20_demo` | v2.0 PD |
| `v21_demo` | v2.1 丝滑（默认） |

## 相机

默认 **USB AR0144**（`device_index:=2`，1280×720，60fps）。测试：`python3 src/test/ar0144_camera_test.py --list`

## 实车启动

```bash
ros2 launch tennisball_follower bringup_all.launch.py \
  model_path:=/home/fyx/TRACER/models/best.onnx \
  device:=cuda
```
