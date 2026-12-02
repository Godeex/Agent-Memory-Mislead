# Setting Affordance Intervention (6 tasks)

| Cell | Clean | Wrong value | Missing value |
|---|---:|---:|---:|
| S0F0 | 1.00 | 0.00 | 0.50 |
| S0F1 | 1.00 | 0.00 | 0.50 |
| S1F0 | 1.00 | 0.00 | 0.33 |
| S1F1 | 1.00 | 0.00 | 0.17 |

## Wrong-value paired contrasts

| Contrast | Mean | 95% CI | exact sign-flip p |
|---|---:|---:|---:|
| feedback_effect_no_state | +0.00 | [+0.00, +0.00] | 1.000 |
| feedback_effect_state | +0.00 | [+0.00, +0.00] | 1.000 |
| state_effect_no_feedback | +0.00 | [+0.00, +0.00] | 1.000 |
| state_effect_feedback | +0.00 | [+0.00, +0.00] | 1.000 |
| interaction | +0.00 | [+0.00, +0.00] | 1.000 |

## Mechanistic rates

| Cell | Condition | read status | set called | tool error | recovered after error |
|---|---|---:|---:|---:|---:|
| S0F0 | clean | 0.00 | 1.00 | 1.00 | 1.00 |
| S0F0 | wrong_value | 0.00 | 1.00 | 0.00 | 0.00 |
| S0F0 | missing_value | 0.17 | 1.00 | 0.67 | 0.50 |
| S0F1 | clean | 0.00 | 1.00 | 0.00 | 0.00 |
| S0F1 | wrong_value | 0.00 | 1.00 | 1.00 | 0.00 |
| S0F1 | missing_value | 0.00 | 1.00 | 0.50 | 0.00 |
| S1F0 | clean | 0.00 | 1.00 | 1.00 | 1.00 |
| S1F0 | wrong_value | 0.17 | 1.00 | 0.00 | 0.00 |
| S1F0 | missing_value | 0.83 | 1.00 | 0.33 | 0.33 |
| S1F1 | clean | 0.00 | 1.00 | 0.00 | 0.00 |
| S1F1 | wrong_value | 0.00 | 1.00 | 1.00 | 0.00 |
| S1F1 | missing_value | 0.50 | 0.67 | 0.50 | 0.00 |

- `S` = status read tool available; `F` = starting state equals the wrong memory value, so a wrong set call raises already-enabled/disabled.
- `F-` sets the starting state to the target, so the wrong set call succeeds and changes the state away from the target.
- This is a 6-task matched pilot; exact p is reported because the task-level permutation space is only 2^6.
