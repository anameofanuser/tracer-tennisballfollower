# 控制算法版本存档（课程设计）

本文件是**算法版本主索引**。每完成一版：更新此表 + `git commit` + `git tag`。  
参数只保留一份：`src/tennisball_follower/config/follower_params_*.yaml`（launch 直接读，Git 历史可回溯）。

## 版本一览

| 版本 | Git tag | 控制算法 | 代码 | 参数 YAML | launch `follower_profile` |
|------|---------|----------|------|-----------|---------------------------|
| **v1.0** | `algo-v1.0-p-ibvs` | P-IBVS | `tennis_ball_follower.py` | `follower_params_stable.yaml` / `demo.yaml` | `stable` / `demo` |
| **v1.1** | `algo-v1.1-p-anti-sway` | + 转向死区 | 同上 | `follower_params_v11.yaml` / `v11_demo.yaml` | `v11` / `v11_demo` |
| v2.0 | `algo-v2.0-pd-ibvs`（计划） | PD 转向 | 待建 | `follower_params_v20.yaml`（计划） | `v20`（计划） |

## 存档在哪里？

| 类型 | 位置 |
|------|------|
| **代码 + 参数** | Git 提交与 tag：`git show algo-v1.0-p-ibvs` |
| **参数文件** | `config/follower_params_*.yaml`（见上表） |
| **算法说明** | 本文件 |

```bash
git tag -l
git show algo-v1.0-p-ibvs:src/tennisball_follower/config/follower_params_stable.yaml
git diff algo-v1.0-p-ibvs algo-v1.1-p-anti-sway -- src/tennisball_follower/
```

## 存档流程

```bash
cd ~/TRACER
# 1. 改好 follower_params_*.yaml 与代码
# 2. 更新本文件「版本一览」
git add docs/ src/tennisball_follower/
git commit -m "algo: v1.x ..."
git tag -a algo-v1.x-... -m "..."
```

---

## v1.0 — P 控制 IBVS

```text
横向：angular.z = -kp_ang × filtered_error_x
纵向：对准后 linear.x = kp_lin × (target_area - area_ratio)
停车：居中 + 球心/框底够低（stop_* + 滞回）
```

已知问题：纯 P 易左右超调。参数：`follower_params_stable.yaml` / `demo.yaml`。

复现：`follower_profile:=stable` 或 `git checkout algo-v1.0-p-ibvs`。

---

## v1.1 — 转向死区

```text
若 |filtered_error| < angular_deadband → angular.z = 0
否则 angular.z = clamp(-kp_ang × filtered_error, ±max_angular)
```

参数：`follower_params_v11.yaml` / `v11_demo.yaml`。launch：`follower_profile:=v11`。

相对 v1.0 主要数值：死区 0.05，kp_ang↓，error_filter_alpha 0.22。效果仍有限 → 计划 v2.0 PD。

---

## v2.0（计划）

`angular.z = -kp_p×e - kd×(e - e_prev)/dt`

---

## 相关文档

- [platforms.md](platforms.md)
- [../README.md](../README.md)
