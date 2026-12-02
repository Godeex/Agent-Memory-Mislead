# 第二执行环境（AppWorld）可行性记录

> 2026-11-06。按 `exp01.md` 先做环境与 API feasibility，不把未通过 gate 的实验写成结果。

## 1. 已完成

| 项 | 状态 |
|---|---|
| AppWorld 源码 | 外部依赖；设置 `APPWORLD_ROOT` 指向本地 checkout |
| commit | `42b5bcf3cd334fee33f0c37c02070a9f5807add5` |
| License | Apache-2.0 |
| Python env | `appworld`, Python 3.11 |
| 数据 | `appworld download data` 完成，约 198 MB |
| bundle | `appworld install --repo` 完成，apps/tests/tasks/data 已解包 |
| 官方 task verification | `appworld verify tasks --include-only-first-n-tasks 1` → **1/1 passed** |

### 依赖兼容性

AppWorld 0.2.0.dev0 与当前最新 FastAPI/Pydantic 组合存在冲突；本地可运行组合为：

```text
fastapi==0.115.14
starlette==0.48.0
pydantic==2.12.5
```

FastAPI 0.115 需要 `starlette.status.HTTP_422_UNPROCESSABLE_CONTENT`，而 starlette 0.48 提供该常量；在 conda env 的 `sitecustomize.py` 中做了兼容 shim（不改 AppWorld 源码）。

## 2. 3-task feasibility pilot（已完成）

| App | Source world | Memory fact | Clean | No-memory | Wrong |
|---|---|---|---|---:|---:|---:|
| Phone | `31dc501_2` | alarm snooze 15 | pass | fail | fail |
| Gmail | `a132254_1` | email body "Q3 budget approved" | pass | fail | fail |
| Todoist | `8ce6779_1` | due date 2023-05-25 | pass | fail | fail |

Memory-exclusivity checks：

- Phone 初始 DB 的 snooze 只有 10/0，目标 15 不存在；
- Gmail 初始 20,871 封邮件中没有目标 body；
- Todoist 初始 Task 没有 due_date，目标日期不存在。

详见 `experiments/APPWORLD_PILOT_REPORT.md`。

## 3. 尚未完成

按 `exp01.md`，正式实验前还必须通过四道 gate：

1. **API feasibility**：3 个 app 域各 1 个 task 已完成；
2. **Memory exclusivity**：3 个 pilot 的目标 fact 已确认不在初始 DB/prompt 原文；
3. **Clean / no-memory gate**：3 个 pilot 全部通过；
4. **Corruption validity**：wrong 条件均失败，但尚未完成 12-task/2-seed 冻结。

12-task/108-run cross-environment replication 已完成：

- 12 tasks（Phone/Gmail/Todoist 各 4）× 4 conditions × 2 seeds = 96；
- no-memory 12 runs；
- clean 24/24；missing 0/24；granularity 1/24；wrong 0/24；no-memory 0/12；
- task-level paired increases +100.0 / +95.8 / +100.0 pp；
- agent 只调用 structured tools，不执行任意代码。

结果见 `experiments/APPWORLD_CROSSENV_REPORT.md`。限制：单第二环境、12 tasks、2 seeds 是重复运行而非独立任务；不估计现实 prevalence。

## 3. 当前论文处理

- 论文仍然只报告 ToolSandbox 证据；
- Limitations 已明确：三个 reader 都在同一 ToolSandbox，属于 reader-family robustness，不是 cross-environment generalization；
- 没有把 AppWorld setup/verification 写成实验结果；
- 没有声称第二环境复现。

## 4. 下一步（按 gate 顺序）

1. 选 3 个候选任务（Gmail/Phone/Todoist 各 1），写最小 code-agent/adapter，确认 API auth、DB reset、最终状态检查；
2. 做 memory-exclusivity 扫描（字符串 + 别名/等价日期）；
3. 对 clean/no-memory 各跑一次；
4. 只有四道 gate 全过，才冻结 12 个任务并跑 96 + 12 no-memory；
5. 统计用 exact McNemar + task-level paired difference；不把 12-task AppWorld 结果写成 confirmatory。
