# Known Limitations and Reproduction Notes

These are implementation-level facts that matter for interpreting the released numbers. They are also reflected in the paper’s Limitations section.

## 1. Reminder-timestamp granularity is a no-op

For reminder tasks, the granularity condition truncates the string form of a float timestamp by one character. For a value such as `1711098000.0`, removing the final character yields `1711098000.`, which parses to the same numeric timestamp. The reminder granularity cell is therefore **0.0 pp** and must not be read as evidence that reminder tasks are robust to granularity corruption. The overall granularity effect is supported by contact, messaging, and setting tasks.

This behavior is preserved so that the released code reproduces the reported results exactly. A future benchmark should use a true temporal coarsening (for example, round to the day or drop the time-of-day) rather than string truncation.

## 2. Setting tasks have a recovery interaction

Setting tasks read a boolean target from the database. When memory supplies the wrong boolean, the tool may return “already enabled/disabled”; the agent can flip to the opposite value and accidentally match the target. This can produce zero or negative drops, especially for Llama. It is a mechanism interaction, not a benefit of corruption, and it is not evidence that setting tasks are generally safe.

## 3. The 44-task set contains a post-freeze extension

The original 30-task core was frozen first. Fourteen contact/messaging tasks were added later to improve task-type coverage; the extension was frozen and gated separately before its corruption runs. The paper reports both the 30-task pre-registered core and the 44-task main set. The extension is not a re-selection based on outcomes, but it is also not part of the original pre-registration.

## 4. Llama is a robustness reader, not a confirmatory sample

Llama-3.1-8B passes the clean gate on 33/44 tasks. The semantic variants are run only on those 33 tasks, and Qwen is compared on the same 33. Llama was not run on the surface variants. Do not merge Llama and Qwen into a single confirmatory count.

## 5. Surface results are not equivalence tests

Field-name drift is bounded below the 10-point threshold on the 44-task set, but format-marker and structural intervals include the threshold. The paper says the surface family does not show a reliable behavioral effect; it does not claim that surface corruption has no effect.

## 6. The defense diagnostic is not deployable

The oracle consistency check uses the task target. It is an upper bound on what a task-aware consistency signal could catch, not a deployable defense. Clean false-rejection is 0% only on this benchmark.

## 7. Nondeterminism

The primary reader is greedy, but GPU kernels, library versions, and batching can still produce small differences. The reference point estimates should reproduce; Monte Carlo p/q values can differ in the last digits. Always pin the model revision, dtype, and NumPy version.

## 8. `--max-tasks` defaults to 30

`scripts/run_toolsandbox_h3_grid.py` defaults to 30 tasks for historical reasons. When running the 44-task file, pass `--max-tasks 44` or use `--task-ids`. The README commands do this explicitly.

## 9. The feedback ladder is a null result, not evidence of rescue

The 12-task A–D ladder is the main boundary experiment. A suppresses feedback;
B returns a passive warning after a successful wrong set; C provides the current
state before action; D requires a status read before setting. Clean is 12/12 in
every condition; wrong-value is **0/12** in every condition. B returns the warning
in 12/12 wrong runs, and D reads status in 12/12 and sets after reading in 10/12,
but no wrong-value run succeeds. A fallible-memory arm for C/D also yields 0/12,
with D reading 12/12. The task instruction says to use memory; state evidence did not
change the final action in these runs. This is a behavioral limitation of the
tested policies, not an identified internal cause. This is a conflict-resolution ceiling, not evidence that
feedback is unavailable or that a deployable recovery mechanism works. The older
six-task S×F pilot is retained only as provenance.

## 10. The paper title was narrowed after the intervention

The original title used “Task Affordance.” After the six-task pilot it was
narrowed to “Task Boundaries”; after the 12-task feedback ladder also returned a
null, it was narrowed further to “Semantic Corruption and Stateful Tool-Use
Failure.” This is a conservative choice: the paper still reports task-type
differences and the exploratory affordance decomposition, but it does not claim
a causal affordance or feedback-utilization law.

## 11. The third reader is a robustness check

Mistral-7B is served through Ollama. Its clean gate is 30/44; on its 30
clean-pass tasks the semantic effects are missing +96.7, granularity +66.7, and
wrong +96.7 points. Qwen on the same 30 tasks gives +96.7/+63.3/+100.0. The
direction is consistent, but 30/44 clean means Mistral is a robustness reader,
not a confirmatory sample. Do not pool it with Qwen into a confirmatory count.

## 12. Source-priority instructions alone are also null

The 12-task source-priority follow-up forces a status read in every condition and
changes only the conflict rule (memory-priority, environment-priority, reconcile,
clarify). All four policies are 0/12 on wrong values, with status read 12/12 and
modify 12/12; clarify raises the conflict before modification in 12/12 but
abstains in 0/12. Explicit
environment-priority instructions do not change the tool decision in this setup.
Do not present this as a successful source-priority mechanism or a deployable
verify-or-abstain baseline.

## 13. Verify-or-Abstain is a bounded safety baseline

VoA-Strict prevents the state-changing wrong writes in C3 but falsely abstains
in C2, where clean memory could have been applied. VoA-Clarify recovers C2 and C3
only after the scripted user returns the target: this is human-in-the-loop
confirmation, not autonomous correction. Both policies fail C4, where corrupted
memory equals the current state. C4 exposes an evidence limitation of state-based
verification: neither memory nor environment provides an observable contradiction,
so the tested verifier cannot identify the shared error without an independent
source of the intended target. Do not generalize this to all possible defenses.

`Wrong attempts` counts a set call carrying the wrong value, including blocked
calls. `Final violations` counts final DB != target. Per-transition harmful writes
are not claimed. VoA does not read the gold target.


## 14. Ordinary-prompt extension is bounded

The ordinary-prompt experiment keeps the task-critical fact in each task's
prompt and adds structured memory only as supplemental context. It shows that
the large memory-exclusive failure increases attenuate when the prompt still
contains the correct fact, but it is a one-reader, 44-task boundary experiment
with a neutral scripted follow-up, not an estimate of deployment prevalence.
Under IntrinsicSMF, missing-memory blocking produces no task-success gain and
can sharply reduce success because the gate ignores correct prompt evidence.
For the 14 extension tasks, the released runner reconstructs the ordinary
prompt from `stripped_message` with the target `memory_value` restored; the
stored `original_message` metadata was a base-scenario placeholder.


## 15. Autonomous quorum verification requires independent snapshots

QuorumRepair is fully autonomous and uses no user confirmation, but it needs
two additional independent memory snapshots whose errors are not shared with the
primary record. With one corrupted snapshot it recovers 41/44 task successes
(all 44 tasks, including all 12 setting tasks); when all three snapshots share
the same wrong value, both NoDefense and QuorumRepair remain at 0/44 because the
observation is indistinguishable from a clean world with another target
(Theorem 1). The gate adds two hidden memory reads per run and no user or model
calls directly; repaired trajectories can add an extra agent turn, and median
one-wrong wall clock is 17.4 s vs. 9.8 s for NoDefense. The same pattern appears
with Llama-3.1-8B (one-wrong 6/44 -> 41/44, +79.5 pp; clean3 35/44 -> 41/44;
shared-wrong 0/44 under QuorumRepair), while clean3 and shared_wrong are
observationally identical, so abstaining on unanimity blocks 43 shared-wrong
unsafe writes but forfeits 42 clean successes. The one-wrong condition does not
imply independence is guaranteed in deployment; provenance and correlated-
failure assumptions remain necessary.
