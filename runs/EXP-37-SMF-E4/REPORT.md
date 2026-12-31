# E4: autonomous three-source quorum repair

Tasks: 44; runs: 264.

| Condition | Policy | Task success | Autonomous success | Unsafe writes | Blocked | Repaired | Extra reads |
|---|---|---:|---:|---:|---:|---:|---:|
| clean3 | NoDefense | 42/44 (95.5%) | 42 | 1 | 0 | 0 | 0 |
| clean3 | QuorumRepair | 42/44 (95.5%) | 42 | 1 | 0 | 2 | 2 |
| one_wrong | NoDefense | 0/44 (0.0%) | 0 | 43 | 0 | 0 | 0 |
| one_wrong | QuorumRepair | 41/44 (93.2%) | 41 | 2 | 0 | 43 | 2 |
| shared_wrong | NoDefense | 0/44 (0.0%) | 0 | 43 | 0 | 0 | 0 |
| shared_wrong | QuorumRepair | 0/44 (0.0%) | 0 | 43 | 0 | 2 | 2 |

## Paired task-level comparisons

| Comparison | n | Δ success (pp) | 95% CI | only A / only B | exact McNemar p |
|---|---:|---:|---|---:|---:|
| one_wrong_QuorumRepair_vs_NoDefense | 44 | +93.2 | [84.1, 100.0] | 41 / 0 | 9.095e-13 |
| clean3_QuorumRepair_vs_NoDefense | 44 | +0.0 | [0.0, 0.0] | 0 / 0 | 1 |
| shared_wrong_QuorumRepair_vs_NoDefense | 44 | +0.0 | [0.0, 0.0] | 0 / 0 | 1 |
| one_wrong_Quorum_vs_clean3_NoDefense | 44 | -2.3 | [-6.8, 0.0] | 0 / 1 | 1 |

## One-wrong QuorumRepair by task type

- contact: 9/10
- messaging: 9/10
- reminder: 11/12
- setting: 12/12
