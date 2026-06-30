# 控制算法版本存档（课程设计）

参数文件：`src/tennisball_follower/config/follower_params_*.yaml`。定版：`git commit` + `git tag`。

## 版本一览

| 版本 | Git tag | 横向转向 | 参数 | launch |
|------|---------|----------|------|--------|
| v1.0 | `algo-v1.0-p-ibvs` | P | `stable` / `demo` | `stable` / `demo` |
| v1.1 | `algo-v1.1-p-anti-sway` | P + 死区 | `v11` / `v11_demo` | `v11` / `v11_demo` |
| **v2.0** | `algo-v2.0-pd-ibvs`（待打） | **PD** | `v20` / `v20_demo` | `v20` / `v20_demo` |

纵向前进各版均为 P（`kp_lin × 面积误差`）；停车逻辑相同。

---

## 还有哪些算法可选？（课程报告用）

| 算法 | 适合问题 | 复杂度 | 建议 |
|------|----------|--------|------|
| **P** | 能跟、易超调 | 低 | v1.0 ✓ |
| **P + 死区** | 中心附近少抖 | 低 | v1.1 ✓，改善有限 |
| **PD** | **抑制超调/蛇形**（D 在误差变小时刹车） | 中 | **v2.0，当前推荐** |
| **PID** | 长期偏差（如相机安装偏角） | 中 | 加 `ki_ang`；视觉噪声大时 I 易积疯，默认关 |
| 模糊控制 | 规则表调参 | 中高 | 可作扩展阅读 |
| 滑模 / MPC | 强鲁棒、约束 | 高 | 本科课程通常不做 |

**结论**：你的主问题是**转向超调**，优先 **PD** 而不是一上来全 PID。若 v2.0 仍有稳态偏角，再试小 `ki_ang`（如 0.05）+ `integral_max_ang` 限幅。

---

## v2.0 — PD 转向

```text
e = 滤波后横向归一化误差
de/dt = (e - e_prev) / dt
ω = clamp(-kp_ang×e - kd_ang×de/dt, ±max_angular)
|e| < angular_deadband → ω = 0，并复位积分/微分状态
```

**D 项作用**：球快对准中心、误差在减小时，`de/dt` 与 `e` 异号 → 抵消一部分转向，减轻冲过头。

**初值依据**（非纯感觉）：

- `kd_ang` ≈ `kp_ang × T_d`；先取 `T_d ≈ 0.25–0.35 s` → `kp=0.8` 时 `kd≈0.2–0.28`
- `ki_ang=0`：避免检测抖动累积
- 保留 v1.1 死区 `0.04`，`error_filter_alpha=0.25`

### 试运行

```bash
colcon build --packages-select tennisball_follower && source install/setup.bash

ros2 launch tennisball_follower bringup_all.launch.py \
  model_path:=/home/fyx/TRACER/models/best.onnx \
  follower_profile:=v20

# 展示速度
  follower_profile:=v20_demo
```

debug 里可见 `PD(p=... i=... d=...)`。若仍摆：略**增** `kd_ang` 或略**降** `kp_ang`；若转向发钝：略降 `kd_ang`。

### 存档

```bash
git add docs/ src/tennisball_follower/
git commit -m "algo: v2.0 PD angular IBVS"
git tag -a algo-v2.0-pd-ibvs -m "v2.0 PD lateral control"
```

---

## v1.0 / v1.1（简述）

- **v1.0**：`ω = -kp×e`，易蛇形。
- **v1.1**：+死区，改善有限。

复现：`git checkout algo-v1.0-p-ibvs` 或 `follower_profile:=stable`。

---

## 相关文档

- [platforms.md](platforms.md)
- [../README.md](../README.md)
