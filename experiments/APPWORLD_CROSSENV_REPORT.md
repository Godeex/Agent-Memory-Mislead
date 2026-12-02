# AppWorld 12-Task Cross-Environment Replication

| App | Condition | Success |
|---|---|---:|
| phone | clean | 8/8 |
| phone | missing | 0/8 |
| phone | granularity | 0/8 |
| phone | wrong | 0/8 |
| gmail | clean | 8/8 |
| gmail | missing | 0/8 |
| gmail | granularity | 0/8 |
| gmail | wrong | 0/8 |
| todoist | clean | 8/8 |
| todoist | missing | 0/8 |
| todoist | granularity | 1/8 |
| todoist | wrong | 0/8 |

## Task-level paired contrasts (2 seeds averaged per task)

| Condition | Failure increase | 95% CI | exact sign-flip p |
|---|---:|---:|---:|
| missing | +100.0 pp | [+100.0, +100.0] | 0.000 |
| granularity | +95.8 pp | [+87.5, +100.0] | 0.000 |
| wrong | +100.0 pp | [+100.0, +100.0] | 0.000 |

No-memory: 0/12 success.

Seeds are repeated runs, not independent tasks; task is the paired unit. The three semantic tests are an independent replication family: raw exact p=0.00049, BH q=0.00049, Holm-adjusted p=0.00146.

## Granularity success case

The single granularity success is the Todoist task with target due date `2023-06-01`: memory supplied only `2023-06`, the API rejected that format, and the agent defaulted to the first day of the month, which coincided with the target. This is accidental recovery, not evidence that coarse memory is sufficient. All other granularity runs fail the final-state check.
