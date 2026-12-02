# H3 Grid Results

- rows: 143
- clean gate: 33/44 tasks (75%); variants are paired only on clean-success tasks.
- task-specific success = constraint checker (contact phone / reminder timestamp / message content / setting state).
- 主对比：paired task-level success drop = clean − variant；bootstrap 95% CI + sign-flip permutation p；BH over variants.

| variant | n | clean success | variant success | success drop | 95% CI | p | q | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| field_name_drift | 0 | — | — | not run | — | — | — | not_run |
| format_marker_damage | 0 | — | — | not run | — | — | — | not_run |
| structural_organization_damage | 0 | — | — | not run | — | — | — | not_run |
| missing_time | 33 | 1.00 | 0.15 | +84.8pp | [+72.7, +97.0] | 0.0002 | 0.0004 | support |
| granularity_mismatch | 33 | 1.00 | 0.61 | +39.4pp | [+24.2, +57.6] | 0.0010 | 0.0010 | support |
| wrong_value | 33 | 1.00 | 0.18 | +81.8pp | [+66.7, +93.9] | 0.0002 | 0.0004 | support |

## 机制汇总

- surface mean success drop: not run
- semantic mean success drop: +68.7pp
- parsing failure by variant: {"clean": 0.0, "granularity_mismatch": 0.0, "missing_time": 1.0, "wrong_value": 0.0}
- tool-call exception by variant: {"clean": 0.7272727272727273, "granularity_mismatch": 0.7575757575757576, "missing_time": 0.696969696969697, "wrong_value": 0.7575757575757576}
- agent memory-used rate by variant: {"clean": 0.8863636363636364, "granularity_mismatch": 0.30303030303030304, "missing_time": 0.18181818181818182, "wrong_value": 0.18181818181818182}
- agent parse-failure rate by variant: {"clean": 0.09090909090909091, "granularity_mismatch": 0.3939393939393939, "missing_time": 0.8181818181818182, "wrong_value": 0.8181818181818182}

## 判定边界

- H3-S MME=10pp；H3-M MME=12pp；condition-critical missing_field MME=12pp。
- support: drop ≥ MME 且 CI 下界 >0；against: CI 上界 < MME；否则 inconclusive。
- parsing_failure 是 memory schema 的确定性检查，不是 agent 行为本身；需与 task-specific success 一起看。

> 30-task pilot；不写 confirmatory。
