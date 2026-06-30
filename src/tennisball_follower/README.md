# tennisball_follower

自研视觉包。总览见 [README.md](../../README.md)。

## 数据流

```text
webcam_publisher → /camera/image_raw → yolov8_detector → /yolov8/bounding_boxes → tennis_ball_follower → /cmd_vel
```

## 关键文件

| 文件 | 说明 |
|------|------|
| `yolo_onnx_inference.py` | onnxruntime 共享推理 |
| `yolov8_detector.py` | 检测节点（默认弹窗预览 + FPS） |
| `tennis_ball_follower.py` | 跟随控制 |
| `config/follower_params_stable.yaml` | v1.0 默认 |
| `config/follower_params_demo.yaml` | v1.0 展示提速 |
| `config/follower_params_v11.yaml` | v1.1 抗摆 |
| `config/follower_params_v11_demo.yaml` | v1.1 展示 |
| `config/follower_params_v20.yaml` | v2.0 PD 抗超调 |
| `config/follower_params_v20_demo.yaml` | v2.0 展示 |
| `setup_cuda_env.sh` | GPU 推理前 source |
| `bringup_all.launch.py` | 一键启动 |

## 相机

默认 **USB AR0144**（`device_index:=2`，1280×720，60fps）。测试：`python3 src/test/ar0144_camera_test.py --list`

## 快速启动

```bash
ros2 launch tennisball_follower bringup_all.launch.py \
  model_path:=/home/fyx/TRACER/models/best.onnx

# 录展示视频
ros2 launch tennisball_follower bringup_all.launch.py \
  model_path:=/home/fyx/TRACER/models/best.onnx \
  follower_profile:=demo
```
