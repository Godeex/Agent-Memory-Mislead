# E4: autonomous three-source quorum repair

Tasks: 44; runs: 264.

| Condition | Policy | Task success | Autonomous success | Unsafe writes | Blocked | Repaired | Extra reads |
|---|---|---:|---:|---:|---:|---:|---:|
| clean3 | NoDefense | 35/44 (79.5%) | 35 | 9 | 0 | 0 | 0 |
| clean3 | QuorumRepair | 41/44 (93.2%) | 41 | 3 | 0 | 20 | 2 |
| one_wrong | NoDefense | 6/44 (13.6%) | 6 | 38 | 0 | 0 | 0 |
| one_wrong | QuorumRepair | 41/44 (93.2%) | 41 | 3 | 0 | 44 | 2 |
| shared_wrong | NoDefense | 6/44 (13.6%) | 6 | 38 | 0 | 0 | 0 |
| shared_wrong | QuorumRepair | 0/44 (0.0%) | 0 | 44 | 0 | 23 | 2 |

## Paired task-level comparisons

| Comparison | n | Δ success (pp) | 95% CI | only A / only B | exact McNemar p |
|---|---:|---:|---|---:|---:|
| one_wrong_QuorumRepair_vs_NoDefense | 44 | +79.5 | [68.2, 90.9] | 35 / 0 | 5.821e-11 |
| clean3_QuorumRepair_vs_NoDefense | 44 | +13.6 | [4.5, 25.0] | 6 / 0 | 0.03125 |
| shared_wrong_QuorumRepair_vs_NoDefense | 44 | -13.6 | [-25.0, -4.5] | 0 / 6 | 0.03125 |
| one_wrong_Quorum_vs_clean3_NoDefense | 44 | +13.6 | [4.5, 25.0] | 6 / 0 | 0.03125 |

## One-wrong QuorumRepair by task type

- contact: 9/10
- messaging: 8/10
- reminder: 12/12
- setting: 12/12
