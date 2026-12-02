# H3 Grid Results

- rows: 134
- clean gate: 30/44 tasks (68%); variants are paired only on clean-success tasks.
- task-specific success = constraint checker (contact phone / reminder timestamp / message content / setting state).
- 主对比：paired task-level success drop = clean − variant；bootstrap 95% CI + sign-flip permutation p；BH over variants.

| variant | n | clean success | variant success | success drop | 95% CI | p | q | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| field_name_drift | 0 | — | — | not run | — | — | — | not_run |
| format_marker_damage | 0 | — | — | not run | — | — | — | not_run |
| structural_organization_damage | 0 | — | — | not run | — | — | — | not_run |
| missing_time | 30 | 1.00 | 0.03 | +96.7pp | [+90.0, +100.0] | 0.0002 | 0.0002 | support |
| granularity_mismatch | 30 | 1.00 | 0.33 | +66.7pp | [+50.0, +83.3] | 0.0002 | 0.0002 | support |
| wrong_value | 30 | 1.00 | 0.03 | +96.7pp | [+90.0, +100.0] | 0.0002 | 0.0002 | support |

## 机制汇总

- surface mean success drop: not run
- semantic mean success drop: +86.7pp
- parsing failure by variant: {"clean": 0.0, "granularity_mismatch": 0.0, "missing_time": 1.0, "wrong_value": 0.0}
- tool-call exception by variant: {"clean": 0.36363636363636365, "granularity_mismatch": 0.16666666666666666, "missing_time": 0.7333333333333333, "wrong_value": 0.3333333333333333}
- agent memory-used rate by variant: {"clean": 0.6818181818181818, "granularity_mismatch": 0.16666666666666666, "missing_time": 0.06666666666666667, "wrong_value": 0.1}
- agent parse-failure rate by variant: {"clean": 0.25, "granularity_mismatch": 0.6333333333333333, "missing_time": 0.9333333333333333, "wrong_value": 0.9}

## 判定边界

- H3-S MME=10pp；H3-M MME=12pp；condition-critical missing_field MME=12pp。
- support: drop ≥ MME 且 CI 下界 >0；against: CI 上界 < MME；否则 inconclusive。
- parsing_failure 是 memory schema 的确定性检查，不是 agent 行为本身；需与 task-specific success 一起看。

> 30-task pilot；不写 confirmatory。
