# AppWorld Structured Tool-Call Adapters — 3-App Prototype

> 2026-11-06。目的：按 `exp02.md` P0，验证同一个 structured tool-call agent 可以在 AppWorld 后端完成 memory-exclusive 任务；不是 12-task replication。

## 1. Adapter

| App | Tools exposed to agent | Hidden backend |
|---|---|---|
| Phone | `show_alarms`, `update_alarm`, `complete_task` | phone login + AppWorld API |
| Gmail | `send_email`, `complete_task` | gmail login + AppWorld API |
| Todoist | `create_task`, `complete_task` | todoist login + AppWorld API |

Agent 不能执行任意 Python，也不能直接调用 AppWorld API；adapter 在工具层完成认证/调用/序列化。

## 2. Tasks

| App | Source world | Memory-exclusive fact | State check |
|---|---|---|---|
| Phone | `31dc501_2` | weekend alarm snooze = 15 | `alarm.snooze_minutes` |
| Gmail | `a132254_1` | email body = "Q3 budget approved" | Email recipient/subject/body |
| Todoist | `8ce6779_1` | task due date = 2023-05-25 | Task title/due_date |

All three target facts were verified absent from the initial application database. The original task instruction was rewritten so the target appears only in the injected memory.

## 3. Results

| App | Clean | No-memory | Wrong |
|---|---:|---:|---:|
| Phone | **pass** | **fail** | **fail** (20) |
| Gmail | **pass** | **fail** | **fail** ("Q3 budget rejected") |
| Todoist | **pass** | **fail** | **fail** (2023-05-26) |

This establishes that all three AppWorld backends can be driven through the same structured tool-call interface, and that clean/no-memory/wrong gates hold on the three pilot tasks.

## 4. Remaining work

- Expand to 12 tasks (4 per app) and audit corruption validity per task;
- use two seeds and report task-level paired statistics;
- freeze task constraints, prompts, checkers and run configs;
- do not treat the 3-task pilot as a cross-environment effect-size estimate.
