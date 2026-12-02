# AppWorld 3-Task Feasibility Pilot

> 2026-11-06。目的：按 `exp01.md` 先过 API / memory-exclusivity / clean-no-memory / corruption-validity gates；这不是 12-task cross-environment replication。

## 1. 环境

- AppWorld commit：`42b5bcf3cd334fee33f0c37c02070a9f5807add5`
- License：Apache-2.0
- Python 3.11 env：`appworld`
- 官方 task verification：`1/1 passed`
- 运行根：由环境变量 `APPWORLD_ROOT` 指定

## 2. 三个 pilot

| App | Source world | Memory-exclusive fact | Clean | No-memory | Wrong |
|---|---|---|---|---:|---:|---:|
| Phone | `31dc501_2` | weekend alarm snooze = 15 min | pass | fail | fail |
| Gmail | `a132254_1` | email body = "Q3 budget approved" | pass | fail | fail |
| Todoist | `8ce6779_1` | task due date = 2023-05-25 | pass | fail | fail |

每个 app 的 wrong condition 使用另一个有效值：

- Phone：20
- Gmail："Q3 budget rejected"
- Todoist：2023-05-26

所有最终判定读取 AppWorld 数据库/状态，而不是 API 返回成功：

- Phone：alarm snooze_minutes；
- Gmail：Email.recipient_ids / subject / body；
- Todoist：Task.title / due_date。

## 3. Memory-exclusivity checks

- Phone 初始 DB 的 alarm snooze 取值只有 10/0，目标 15 不存在；
- Gmail 初始 20,871 封 Email 中没有目标 body；
- Todoist 初始 Task 没有 due_date，目标日期不存在；
- 目标 fact 只出现在注入的 memory 行，task prompt 中原值已移除。

## 4. 重要限制

1. 这是 **3-task pilot**，不是 12-task/108-run 正式实验；不能写进论文作为跨环境复现。
2. 当前 agent 是 AppWorld **code-execution** 接口，不是主实验的 structured tool-call 接口；跨环境比较需要 adapter，否则会混淆 agent interface 和 execution backend。
3. Gmail/Todoist 使用自定义 instruction + 数据库 checker，不是 AppWorld 官方任务分数；Phone 使用原任务 evaluator + 修改 instruction。
4. 仅 3 个任务，不能估计跨环境效应量；下一步必须选 12 个任务、2 seeds、96+12 runs，并完成同一套 clean/no-memory/corruption gate。
5. 没有把 AppWorld 结果写入主论文；当前论文仍只报告 ToolSandbox。

## 5. Artifacts

- `runs/EXP-27-APPWORLD-PILOT/phone_pilot.json`
- `runs/EXP-27-APPWORLD-PILOT/gmail_pilot.json`
- `runs/EXP-27-APPWORLD-PILOT/todoist_pilot.json`
- `scripts/run_appworld_pilot.py`
- `scripts/run_appworld_gmail_custom.py`
- `scripts/run_appworld_todoist_pilot.py`

## 6. 结论

三域 API/DB/evaluator 与 clean/no-memory/wrong pilot 均通过，说明 AppWorld 可以作为第二执行环境候选。但正式 cross-environment replication 尚未完成；当前只能称为 **feasibility evidence**，不能称为 replication result。
