# Feedback Utilization Ladder (12 tasks)

| Condition | Clean success | Wrong success | Wrong read | Wrong set | Wrong set-after-read | Wrong warning | Wrong error |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_no_feedback | 12/12 | 0/12 | 0/12 | 12/12 | 0/12 | 0/12 | 0/12 |
| B_passive_feedback | 12/12 | 0/12 | 1/12 | 12/12 | 0/12 | 12/12 | 0/12 |
| C_explicit_state | 12/12 | 0/12 | 0/12 | 12/12 | 0/12 | 0/12 | 0/12 |
| D_mandatory_verification | 12/12 | 0/12 | 12/12 | 12/12 | 10/12 | 0/12 | 0/12 |

## Wrong-value paired contrasts

| Contrast | Mean (condition − A) | 95% CI | exact sign-flip p |
|---|---:|---:|---:|
| B_passive_feedback_vs_A | +0.00 | [+0.00, +0.00] | 1.000 |
| C_explicit_state_vs_A | +0.00 | [+0.00, +0.00] | 1.000 |
| D_mandatory_verification_vs_A | +0.00 | [+0.00, +0.00] | 1.000 |

- A: no status tool, set errors suppressed, no explicit state.
- B: no status tool, set emits a passive warning after the change.
- C: no status tool, system message gives the current state before action.
- D: status tool available; set rejects a call made before status is read.
- Clean baseline starts at the target; inaction is therefore a success in clean cells and is not counted as recovery.
- This is a 12-task exploratory pilot; exact sign-flip is possible because the task-level permutation space is 2^12.
