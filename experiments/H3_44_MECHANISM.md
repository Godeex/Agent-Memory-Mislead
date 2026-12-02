# H3 Mechanism Metrics

| variant | n | memory referenced | correct fact in output | fact utilization correct | schema valid |
|---|---:|---:|---:|---:|---:|
| clean | 44 | 0.95 | 0.86 | 1.00 | 1.00 |
| field_name_drift | 44 | 0.95 | 0.86 | 0.98 | 0.00 |
| format_marker_damage | 44 | 0.82 | 0.86 | 0.95 | 0.00 |
| granularity_mismatch | 44 | 0.70 | 0.20 | 0.34 | 1.00 |
| missing_field | 14 | 1.00 | 1.00 | 1.00 | 0.00 |
| missing_time | 44 | 0.00 | 0.09 | 0.09 | 0.00 |
| structural_organization_damage | 44 | 0.95 | 0.84 | 0.95 | 1.00 |
| wrong_value | 44 | 0.98 | 0.00 | 0.00 | 1.00 |

- **memory referenced**：agent 消息中出现 memory 中的值（correct 或 corrupted）。
- **correct fact in output**：agent 消息中出现正确 target value。
- **fact utilization correct**：任务约束检查通过。
- **schema valid**：memory JSON 结构合法；与 agent 行为分开。

> 这是 post-hoc 代理指标，不是内部注意/读取的因果证明。
