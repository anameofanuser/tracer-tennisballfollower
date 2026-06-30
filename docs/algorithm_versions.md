# 控制算法版本存档（课程设计）

本文件是**算法版本主索引**。每做一个可演示的版本：更新此表 + 打 git tag + 冻结参数 YAML。

## 版本一览

| 版本 | Git tag（建议） | 控制算法 | 代码位置 | 参数文件 | 平台 | 状态 |
|------|-----------------|----------|----------|----------|------|------|
| **v1.0** | `algo-v1.0-p-ibvs` | P 控制 IBVS（横向 P + 面积前进 + 居中 STOP） | `scripts/tennis_ball_follower.py` | `src/tennisball_follower/config/versions/v1.0_p_ibvs_*.yaml` | Legion Y7000P + AR0144 | **当前基线** |
| v1.1 | `algo-v1.1-p-anti-sway` | v1.0 + 转向死区 / 降 kp（减左右摆） | 同上或小幅改 | `src/tennisball_follower/config/versions/v1.1_*.yaml`（待建） | 同上 | 计划中 |
| v2.0 | `algo-v2.0-pd-ibvs` | PD 转向（加微分项抑制超调） | `scripts/control/pd_ibvs.py`（待建） | `src/tennisball_follower/config/versions/v2.0_*.yaml` | 同上 | 计划中 |
| v1.0-jetson | `algo-v1.0-jetson` | 同 v1.0 逻辑 | 同 v1.0 | `src/tennisball_follower/config/platforms/jetson_xavier_nx.yaml` | Jetson Xavier NX | 待移植 |

> **stable / demo** 是同一算法 v1.0 下的两套**速度配置**，不是不同算法。  
> `follower_profile:=stable|demo` 选用；冻结副本在 `src/tennisball_follower/config/versions/`。

---

## v1.0 — P 控制 IBVS（当前）

### 算法说明

```text
横向：angular.z = -kp_ang × filtered_error_x    （始终生效）
纵向：对准后 linear.x = kp_lin × (target_area - area_ratio)
停车：居中 + 球心/框底够低（stop_* + 滞回）
丢球：lost_timeout 内沿用上一目标，超时 → SEARCH 旋转
```

### 已知问题（课程报告可写）

**左右来回摆（蛇形 / 超调）**，原因**兼有参数与算法结构**：

| 因素 | 类型 | 说明 |
|------|------|------|
| 纯 P 无阻尼 | **算法局限** | 误差过零后仍按误差转向，没有「误差在变小就减力」的机制（缺 D 项） |
| 转向无死区 | **算法结构** | `center_tolerance` 只门控**前进**，**转向一直按 P 输出**；球近中心时仍微调 → 过冲 → 反向 |
| `kp_ang` / `max_angular` 偏大 | **参数** | demo 配置更明显（1.0 / 0.55） |
| 检测框抖动 | **感知噪声** | 球心 x 帧间跳动 → 误差跳 → 转向跳 |
| `error_filter_alpha` | **参数** | 0.3 低通不够强时跟随抖动快 |

结论：**不是 P 控制「完全不行」**，而是 v1.0 作为课程第一版合理；要明显减摆，优先 v1.1（死区 + 降增益），再 v2.0（PD）。

### 改进路线（建议写进课程「后续工作」）

1. **v1.1（只改参数 + 小逻辑）**  
   - 加 `angular_deadband`：\|err\| < 0.05 时 `angular.z = 0`  
   - 降 `kp_ang`、`max_angular`  
   - 提高 `error_filter_alpha` 平滑（如 0.2 → 更依赖历史）

2. **v2.0（改算法）**  
   - `angular.z = -kp_p×e - kd×(e - e_prev)/dt`  
   - 可选：仅当 \|e\| > 死区才转向

### 冻结参数

- `src/tennisball_follower/config/versions/v1.0_p_ibvs_stable.yaml`
- `src/tennisball_follower/config/versions/v1.0_p_ibvs_demo.yaml`

### 如何复现 v1.0

```bash
git checkout algo-v1.0-p-ibvs   # 打完 tag 后
colcon build --packages-select tennisball_follower
source install/setup.bash
ros2 launch tennisball_follower bringup_all.launch.py \
  model_path:=/path/to/best.onnx follower_profile:=stable
```

---

## 存档流程（每完成一版必做）

```bash
cd ~/TRACER

# 1. 确认代码与参数已写入 src/tennisball_follower/config/versions/vX.Y_*.yaml

# 2. 更新本文件「版本一览」表

# 3. 提交并打 tag
git add docs/ src/tennisball_follower/config/versions/ src/tennisball_follower/
git commit -m "algo: v1.0 P-IBVS baseline with stable/demo params"
git tag -a algo-v1.0-p-ibvs -m "v1.0 P control IBVS, STOP with center+hysteresis"

# 4. 课程报告附录：贴 tag 名、参数 YAML、一段实车视频链接
```

---

## 检测 / 推理版本（与跟随分开记）

| 组件 | 当前 | Jetson 计划 |
|------|------|-------------|
| 模型 | `models/best.onnx` | 同模型或 TensorRT `.engine` |
| 推理 | onnxruntime-gpu（笔记本） | onnxruntime / TensorRT on NX |
| 相机 | USB AR0144 `/dev/video2` | 可能换 CSI/USB，需重测 `device_index` |

检测管线版本建议单独 tag：`perception-v1.0-onnx`。

---

## 相关文档

- 平台差异（笔记本 vs Jetson）：[platforms.md](platforms.md)
- 日常运行：[../README.md](../README.md)
