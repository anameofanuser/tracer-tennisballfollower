# 控制算法版本存档

参数：`config/follower_params_*_demo.yaml`（仅 demo 配置）。  
算法：`scripts/control/*.py`。节点壳：`scripts/tennis_ball_follower.py`。

## 版本一览

| 版本 | Git tag | control_type | follower_profile |
|------|---------|--------------|------------------|
| v1.0 | `algo-v1.0-p-ibvs` | `p_ibvs` | `demo` |
| v1.1 | `algo-v1.1-p-anti-sway` | `p_deadband_ibvs` | `v11_demo` |
| v2.0 | `algo-v2.0-pd-ibvs` | `pd_ibvs` | `v20_demo` |
| **v2.1** | `algo-v2.1-smooth-pd` | `smooth_pd_ibvs` | **`v21_demo`（默认）** |

## 文件夹结构

```text
scripts/
├── tennis_ball_follower.py
└── control/
    ├── p_ibvs.py
    ├── p_deadband_ibvs.py
    ├── pd_ibvs.py
    └── smooth_pd_ibvs.py
```

## v2.1（当前默认）

- 边转边走 + 速度斜坡 + 25 Hz
- `follower_profile:=v21_demo`

```bash
ros2 launch tennisball_follower bringup_all.launch.py \
  model_path:=/home/fyx/TRACER/models/best.onnx \
  device:=cuda
```

## 存档

```bash
git tag -l
git diff algo-v2.0-pd-ibvs algo-v2.1-smooth-pd -- src/tennisball_follower/scripts/control/
```

## 相关文档

- [platforms.md](platforms.md)
- [../README.md](../README.md)
