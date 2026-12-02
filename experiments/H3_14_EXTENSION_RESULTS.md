# H3 Grid Results

- rows: 112
- clean gate: 14/14 tasks (100%); variants are paired only on clean-success tasks.
- task-specific success = constraint checker (contact phone / reminder timestamp / message content / setting state).
- 主对比：paired task-level success drop = clean − variant；bootstrap 95% CI + sign-flip permutation p；BH over variants.

| variant | n | clean success | variant success | success drop | 95% CI | p | q | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| field_name_drift | 14 | 1.00 | 1.00 | +0.0pp | [+0.0, +0.0] | 1.0000 | 1.0000 | against |
| format_marker_damage | 14 | 1.00 | 1.00 | +0.0pp | [+0.0, +0.0] | 1.0000 | 1.0000 | against |
| structural_organization_damage | 14 | 1.00 | 1.00 | +0.0pp | [+0.0, +0.0] | 1.0000 | 1.0000 | against |
| missing_time | 14 | 1.00 | 0.00 | +100.0pp | [+100.0, +100.0] | 0.0002 | 0.0007 | support |
| granularity_mismatch | 14 | 1.00 | 0.21 | +78.6pp | [+57.1, +100.0] | 0.0012 | 0.0025 | support |
| wrong_value | 14 | 1.00 | 0.00 | +100.0pp | [+100.0, +100.0] | 0.0002 | 0.0007 | support |

## 机制汇总

- surface mean success drop: +0.0pp
- semantic mean success drop: +92.9pp
- parsing failure by variant: {"clean": 0.0, "field_name_drift": 1.0, "format_marker_damage": 1.0, "granularity_mismatch": 0.0, "missing_field": 1.0, "missing_time": 1.0, "structural_organization_damage": 0.0, "wrong_value": 0.0}
- tool-call exception by variant: {"clean": 0.0, "field_name_drift": 0.0, "format_marker_damage": 0.0, "granularity_mismatch": 0.0, "missing_field": 0.0, "missing_time": 0.5, "structural_organization_damage": 0.0, "wrong_value": 0.0}
- agent memory-used rate by variant: {"clean": 1.0, "field_name_drift": 1.0, "format_marker_damage": 1.0, "granularity_mismatch": 0.21428571428571427, "missing_field": 1.0, "missing_time": 0.0, "structural_organization_damage": 1.0, "wrong_value": 0.0}
- agent parse-failure rate by variant: {"clean": 0.0, "field_name_drift": 0.0, "format_marker_damage": 0.0, "granularity_mismatch": 0.7857142857142857, "missing_field": 0.0, "missing_time": 1.0, "structural_organization_damage": 0.0, "wrong_value": 1.0}

## 判定边界

- H3-S MME=10pp；H3-M MME=12pp；condition-critical missing_field MME=12pp。
- support: drop ≥ MME 且 CI 下界 >0；against: CI 上界 < MME；否则 inconclusive。
- parsing_failure 是 memory schema 的确定性检查，不是 agent 行为本身；需与 task-specific success 一起看。

> 30-task pilot；不写 confirmatory。
