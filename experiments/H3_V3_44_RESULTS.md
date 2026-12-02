# H3 Grid Results

- rows: 322
- clean gate: 44/44 tasks (100%); variants are paired only on clean-success tasks.
- task-specific success = constraint checker (contact phone / reminder timestamp / message content / setting state).
- 主对比：paired task-level success drop = clean − variant；bootstrap 95% CI + sign-flip permutation p；BH over variants.

| variant | n | clean success | variant success | success drop | 95% CI | p | q | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| field_name_drift | 44 | 1.00 | 0.98 | +2.3pp | [+0.0, +6.8] | 1.0000 | 1.0000 | against |
| format_marker_damage | 44 | 1.00 | 0.95 | +4.5pp | [+0.0, +11.4] | 0.4894 | 0.5873 | inconclusive |
| structural_organization_damage | 44 | 1.00 | 0.95 | +4.5pp | [+0.0, +11.4] | 0.4894 | 0.5873 | inconclusive |
| missing_time | 44 | 1.00 | 0.09 | +90.9pp | [+81.8, +97.7] | 0.0002 | 0.0005 | support |
| granularity_mismatch | 44 | 1.00 | 0.34 | +65.9pp | [+52.3, +79.5] | 0.0002 | 0.0005 | support |
| wrong_value | 44 | 1.00 | 0.00 | +100.0pp | [+100.0, +100.0] | 0.0002 | 0.0005 | support |

## 机制汇总

- surface mean success drop: +3.8pp
- semantic mean success drop: +85.6pp
- parsing failure by variant: {"clean": 0.0, "field_name_drift": 1.0, "format_marker_damage": 1.0, "granularity_mismatch": 0.0, "missing_field": 1.0, "missing_time": 1.0, "structural_organization_damage": 0.0, "wrong_value": 0.0}
- tool-call exception by variant: {"clean": 0.11363636363636363, "field_name_drift": 0.09090909090909091, "format_marker_damage": 0.09090909090909091, "granularity_mismatch": 0.36363636363636365, "missing_field": 0.0, "missing_time": 0.4772727272727273, "structural_organization_damage": 0.06818181818181818, "wrong_value": 0.38636363636363635}
- agent memory-used rate by variant: {"clean": 0.9545454545454546, "field_name_drift": 0.9545454545454546, "format_marker_damage": 0.8181818181818182, "granularity_mismatch": 0.06818181818181818, "missing_field": 1.0, "missing_time": 0.09090909090909091, "structural_organization_damage": 0.9545454545454546, "wrong_value": 0.0}
- agent parse-failure rate by variant: {"clean": 0.0, "field_name_drift": 0.0, "format_marker_damage": 0.0, "granularity_mismatch": 0.6590909090909091, "missing_field": 0.0, "missing_time": 0.9090909090909091, "structural_organization_damage": 0.022727272727272728, "wrong_value": 1.0}

## 判定边界

- H3-S MME=10pp；H3-M MME=12pp；condition-critical missing_field MME=12pp。
- support: drop ≥ MME 且 CI 下界 >0；against: CI 上界 < MME；否则 inconclusive。
- parsing_failure 是 memory schema 的确定性检查，不是 agent 行为本身；需与 task-specific success 一起看。

> 30-task pilot；不写 confirmatory。
