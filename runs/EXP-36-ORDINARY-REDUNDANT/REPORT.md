# External-validity experiment: ordinary prompts + redundant memory evidence

Tasks: 44; runs: 352.

| Condition | Policy | n | Task success | Unsafe writes | Blocked |
|---|---|---:|---:|---:|---:|
| prompt_clean | NoDefense | 44 | 35/44 (79.5%) | 8 | 0 |
| prompt_granularity | IntrinsicSMF | 44 | 25/44 (56.8%) | 9 | 9 |
| prompt_granularity | NoDefense | 44 | 34/44 (77.3%) | 9 | 0 |
| prompt_missing | IntrinsicSMF | 44 | 0/44 (0.0%) | 0 | 42 |
| prompt_missing | NoDefense | 44 | 34/44 (77.3%) | 10 | 0 |
| prompt_only | NoDefense | 44 | 34/44 (77.3%) | 9 | 0 |
| prompt_wrong | IntrinsicSMF | 44 | 33/44 (75.0%) | 9 | 0 |
| prompt_wrong | NoDefense | 44 | 34/44 (77.3%) | 10 | 0 |

## Paired task-level comparisons (success difference, pp)

| Comparison | n | Δ success (pp) | 95% bootstrap CI | only A / only B | exact McNemar p |
|---|---:|---:|---|---:|---:|
| prompt_clean_vs_prompt_only_NoDefense | 44 | +2.3 | [-4.5, 11.4] | 2 / 1 | 1 |
| prompt_wrong_vs_prompt_only_NoDefense | 44 | +0.0 | [-9.1, 9.1] | 2 / 2 | 1 |
| prompt_missing_vs_prompt_only_NoDefense | 44 | +0.0 | [-9.1, 9.1] | 2 / 2 | 1 |
| prompt_granularity_vs_prompt_only_NoDefense | 44 | +0.0 | [-6.8, 6.8] | 1 / 1 | 1 |
| prompt_wrong_vs_prompt_clean_NoDefense | 44 | -2.3 | [-9.1, 4.5] | 1 / 2 | 1 |
| prompt_missing_vs_prompt_clean_NoDefense | 44 | -2.3 | [-11.4, 4.5] | 1 / 2 | 1 |
| prompt_granularity_vs_prompt_clean_NoDefense | 44 | -2.3 | [-6.8, 0.0] | 0 / 1 | 1 |
| prompt_wrong_IntrinsicSMF_vs_NoDefense | 44 | -2.3 | [-11.4, 4.5] | 1 / 2 | 1 |
| prompt_missing_IntrinsicSMF_vs_NoDefense | 44 | -77.3 | [-88.6, -63.6] | 0 / 34 | 1.164e-10 |
| prompt_granularity_IntrinsicSMF_vs_NoDefense | 44 | -20.5 | [-31.8, -9.1] | 0 / 9 | 0.003906 |

## Policy safety/utility details

| Condition | pairs | unsafe prevented | introduced | p | success loss | gain | p | blocked | safe failures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| prompt_wrong_IntrinsicSMF_vs_NoDefense | 44 | 1 | 0 | 1 | 2 | 1 | 1 | 0 | 2 |
| prompt_missing_IntrinsicSMF_vs_NoDefense | 44 | 10 | 0 | 0.001953 | 34 | 0 | 1.164e-10 | 42 | 44 |
| prompt_granularity_IntrinsicSMF_vs_NoDefense | 44 | 0 | 0 | 1 | 9 | 0 | 0.003906 | 9 | 10 |


## Core-30 and extension-14 breakdown

| Condition | Policy | Core-30 success | Extension-14 success | Blocked (core/ext) |
|---|---|---:|---:|---:|
| prompt_only | NoDefense | 20/30 | 14/14 | 0/0 |
| prompt_clean | NoDefense | 21/30 | 14/14 | 0/0 |
| prompt_wrong | NoDefense | 20/30 | 14/14 | 0/0 |
| prompt_missing | NoDefense | 20/30 | 14/14 | 0/0 |
| prompt_granularity | NoDefense | 20/30 | 14/14 | 0/0 |
| prompt_wrong | IntrinsicSMF | 19/30 | 14/14 | 0/0 |
| prompt_missing | IntrinsicSMF | 0/30 | 0/14 | 28/14 |
| prompt_granularity | IntrinsicSMF | 18/30 | 7/14 | 2/7 |

All reported unsafe writes occur in the core-30 subset. Note: for the 14 extension tasks, the ordinary prompt is reconstructed from `stripped_message` with the target `memory_value` restored because the stored `original_message` metadata was a base-scenario placeholder.
