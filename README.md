# Reproducibility Package

This package reproduces the empirical results in **“When Memory Misleads: Semantic Corruption and Stateful Tool-Use Failure in LLM Agents”**: a 44-task ToolSandbox benchmark that injects surface and semantic corruption into structured long-term memory and measures task-specific success through final database constraints.

It contains only the code, task specifications, frozen summaries, statistics, and figures needed for this paper. It does **not** contain model weights, raw trajectories, LongMemEval/H2T experiments, or unrelated project code.

---

## 1. What is included

| Path | Purpose |
|---|---|
| `data/derived/toolsandbox/h3_tasks_v3.json` | 44-task benchmark (10 contact / 10 messaging / 12 reminder / 12 setting) |
| `data/derived/toolsandbox/h3_frozen_tasks.json` | Original 30-task pre-registered core IDs |
| `data/derived/toolsandbox/h3_tasks.json` | 48 ToolSandbox-derived tasks used to build the frozen core |
| `data/derived/toolsandbox/h3_modify_decomp_tasks.json` | 6-task exploratory affordance decomposition |
| `data/derived/toolsandbox/h3_setting_intervention_tasks.json` | 6-task matched setting pilot (state visibility × recoverable feedback) |
| `data/derived/toolsandbox/h3_feedback_utilization_tasks.json` | 12-task feedback-utilization ladder (A–D) |
| `data/derived/toolsandbox/h3_boundary_labels.csv` | Task-boundary coding |
| `scripts/run_toolsandbox_h3_grid.py` | Main execution grid |
| `scripts/tool_sandbox_local_agent.py` | Tool-call parser and scripted user |
| `scripts/qwen_generate_server.py` | Local HF generation server (Qwen or Llama) |
| `scripts/ollama_generate_server.py` | Ollama `/generate` adapter for Mistral-7B (third reader) |
| `scripts/analyze_h3_grid.py` | Paired task-level bootstrap, sign-flip p, BH-FDR |
| `scripts/analyze_h3_seed_sensitivity.py` | Decoding-seed sensitivity |
| `scripts/run_h3_modify_decomp.py` | 2×2×2 affordance decomposition + remove control |
| `scripts/run_setting_affordance_intervention.py` | 6-task matched setting pilot (S × F × clean/wrong/missing) |
| `scripts/run_feedback_utilization.py` | 12-task A–D feedback ladder |
| `scripts/analyze_feedback_utilization.py` | Exact sign-flip analysis for the feedback ladder |
| `scripts/run_source_priority.py` | 12-task source-priority policy intervention (48 runs) |
| `scripts/run_voa.py` | Verify-or-Abstain baseline (144 runs) |
| `scripts/analyze_voa.py` | VoA safety/utility metrics |
| `scripts/analyze_source_priority.py` | Source-priority summary |
| `scripts/analyze_setting_affordance_intervention.py` | Paired exact sign-flip analysis for the intervention |
| `scripts/run_external_validity_ordinary.py` | Ordinary-prompt + redundant-evidence external-validity runs (352 runs) |
| `scripts/analyze_external_validity_ordinary.py` | Paired task-level analysis for the ordinary-prompt experiment |
| `scripts/run_smf_e4.py` | Autonomous three-source quorum verification (264 runs, all 44 tasks) |
| `scripts/analyze_smf_e4.py` | Paired task-level analysis for E4 quorum verification |
| `scripts/smf_agent.py` | IntrinsicSMF and QuorumRepair pre-execution gates |
| `scripts/extract_h3_mechanism.py` | Trajectory diagnostics |
| `scripts/plot_paper_figures.py` | Regenerates the six main result figures (PDF/PNG) |
| `scripts/verify_release.py` | CPU-only integrity check |
| `experiments/*.json` | Expected statistics |
| `experiments/h3_14_extension_stats.json` | 14-task coverage-extension effects, reported separately |
| `experiments/h3_mistral30_stats.json` | Third-reader semantic effects on Mistral’s 30 clean-pass tasks |
| `experiments/h3_exact_mcnemar.json` | Exact McNemar counts for core/full sets |
| `experiments/APPWORLD_PILOT_REPORT.md` | AppWorld 3-task feasibility pilot report |
| `experiments/h3_qwen_mistral30_stats.json` | Qwen on the same 30 tasks as Mistral |
| `runs/*/h3_grid_summary.csv` | Frozen reference summaries |
| `runs/EXP-36-ORDINARY-REDUNDANT/` | Ordinary-prompt experiment summary, analysis JSON, report, and manifest |
| `runs/EXP-37-SMF-E4/` | Autonomous quorum verification (Qwen) summary, analysis JSON, report, and manifest |
| `runs/EXP-39-E4-LLAMA/` | Autonomous quorum verification (Llama-3.1-8B) summary, analysis JSON, and manifest |
| `paper/figures/*.pdf` | Final paper figures |

Expected headline numbers (Qwen2.5-14B, 44 tasks):

| Condition | Failure increase | 95% CI | Exact BH q | Verdict |
|---|---:|---:|---:|---|
| Missing required value | +90.9 pp | [81.8, 97.7] | 5.5e-12 | support |
| Granularity mismatch | +65.9 pp | [52.3, 79.5] | 7.5e-9 | support |
| Wrong value | +100.0 pp | [100.0, 100.0] | 6.8e-13 | support |
| Field-name drift | +2.3 pp | [0.0, 6.8] | 1.0000 | against 10 pp |
| Format-marker damage | +4.5 pp | [0.0, 11.4] | 0.6000 | inconclusive |
| Structural reorganization | +4.5 pp | [0.0, 11.4] | 0.6000 | inconclusive |

The exact McNemar BH q-values above are the primary inference reported in the paper (Table 4; `experiments/h3_exact_mcnemar.json`). `scripts/analyze_h3_grid.py` also reports a 4,000-permutation cross-check q (floor 0.0005, 0.0005, 0.0005, 1.0000, 0.5873, 0.5873); it is a sensitivity check, not the primary q.

Clean gate: 44/44. No-memory gate: 0/44 success. Llama-3.1-8B clean gate: 33/44.

Matched setting intervention (6 tasks × 4 cells × 3 conditions = 72 runs):

| Cell | Clean | Wrong | Missing |
|---|---:|---:|---:|
| S−F− | 6/6 | 0/6 | 3/6 |
| S−F+ | 6/6 | 0/6 | 3/6 |
| S+F− | 6/6 | 0/6 | 2/6 |
| S+F+ | 6/6 | 0/6 | 1/6 |

`S+` makes the status tool available; `F+` makes the starting state equal to the wrong memory value, so a wrong set call raises already-enabled/disabled. Wrong-value success is 0/6 in every cell; `F+` produces the tool error in 6/6 wrong runs but recovery is 0/6. Availability is not use.

The paper’s main boundary result uses the larger **12-task A–D feedback ladder** (96 runs authoritative + 48 runs fallible-memory C/D):

| Condition | Clean | Wrong | Wrong read | Wrong warning |
|---|---:|---:|---:|---:|
| A no feedback | 12/12 | 0/12 | 0/12 | 0/12 |
| B passive warning | 12/12 | 0/12 | 1/12 | 12/12 |
| C explicit state | 12/12 | 0/12 | 0/12 | 0/12 |
| D mandatory verify | 12/12 | 0/12 | 12/12 | 0/12 |

Wrong-value success is 0/12 in all four conditions. D reads state in 12/12 and sets after reading in 10/12, but still does not correct. Marking memory fallible does not change the C/D null (0/12). The tested instruction policies did not change the final action; this is a behavioral limitation, not an identified internal cause.

Third independent reader (Mistral-7B, via Ollama): clean gate **30/44**. On its 30 clean-pass tasks, semantic failure increases are missing **+96.7**, granularity **+66.7**, wrong **+96.7** points; Qwen on the same 30 tasks gives +96.7/+63.3/+100.0. Direction is consistent, but Mistral is a robustness reader, not a confirmatory sample.

---

## 2. Tested environment

- Linux x86_64, Python **3.10**
- Two conda environments are sufficient:
  - `ts_exec`: ToolSandbox execution + analysis (`numpy==1.26.4`, `polars==0.20.31`, `requests==2.32.3`)
  - `llmf`: reader server + plotting (`torch==2.7.1`, `transformers==4.52.4`, `fastapi==0.115.14`, `uvicorn==0.35.0`, `pydantic==2.10.6`, `accelerate==1.7.0`, `matplotlib==3.10.3`)
- A 48 GB GPU (L40) was used for the main 14B/8B inference. The ordinary-prompt extension ran across three CUDA devices in parallel. A smaller GPU may work with quantization, but quantized runs are not the reported results.
- CPU-only verification works without ToolSandbox or a GPU.

ToolSandbox is **not vendored**. Clone the exact commit:

```bash
git clone https://github.com/apple/ToolSandbox.git
cd ToolSandbox
git checkout c8571d7854316d2e1c5f288e59fe1e34e53f6dd1
```

Then install it into the execution environment:

```bash
conda create -n ts_exec python=3.10 -y
conda activate ts_exec
pip install -e /path/to/ToolSandbox
pip install -r requirements-tools.txt
```

Reader environment:

```bash
conda create -n llmf python=3.10 -y
conda activate llmf
pip install -r requirements-reader.txt
```

`requirements-reader.txt` uses the CUDA 12.6 PyTorch wheel index. If your CUDA differs, install the matching `torch` build first and keep the other pins.

---

## 3. Models

Download the exact revisions into local directories:

```bash
# Qwen2.5-14B-Instruct (primary reader, Apache-2.0)
huggingface-cli download Qwen/Qwen2.5-14B-Instruct \
  --revision cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8 \
  --local-dir /models/qwen2.5-14b-instruct

# Llama-3.1-8B-Instruct (robustness reader, Llama 3.1 Community License; gated)
huggingface-cli download meta-llama/Llama-3.1-8B-Instruct \
  --revision 4699cc75b550f9c6f3173fb80f4703b62d946aa5 \
  --local-dir /models/llama-3.1-8b-instruct
```

Model weights are not redistributed here. Accept the model licenses on Hugging Face before downloading Llama.

---

## 4. Quick integrity check (CPU, no model)

From the package root:

```bash
python scripts/verify_release.py
```

Expected:

```text
PASS: 44-task benchmark, gates, three readers, AppWorld replication, seed checks, mechanism, feedback/source ladders, VoA, intervention, decomp, ordinary-prompt external validity, and E4 quorum verification (Qwen + Llama) verified.
```

This checks task counts, unique IDs, clean/no-memory gates, primary and reader effect sizes, seed sign consistency, the 54-run decomposition artifact, and the 352-run ordinary-prompt external-validity counts and paired statistics.

---

## 5. Reproduce the main 44-task experiment

### 5.1 Start the reader server

Terminal A:

```bash
cd scripts
READER_MODEL_PATH=/models/qwen2.5-14b-instruct \
READER_DTYPE=float16 \
python -m uvicorn qwen_generate_server:app --host 127.0.0.1 --port 8001
```

Health check:

```bash
curl http://127.0.0.1:8001/health
# {"status":"ok"}
```

For Llama, restart the server with:

```bash
READER_MODEL_PATH=/models/llama-3.1-8b-instruct \
READER_DTYPE=bfloat16 \
READER_PATCH_MULTI_TOOL=1 \
python -m uvicorn qwen_generate_server:app --host 127.0.0.1 --port 8001
```

`READER_PATCH_MULTI_TOOL=1` is a chat-template compatibility shim for multi-tool turns; it does not change task data.

### 5.2 Run the Qwen 44-task grid

Terminal B, from the package root:

```bash
python scripts/run_toolsandbox_h3_grid.py \
  --tasks-file data/derived/toolsandbox/h3_tasks_v3.json \
  --max-tasks 44 \
  --variants clean,missing_time,granularity_mismatch,field_name_drift,format_marker_damage,structural_organization_damage,wrong_value \
  --out runs/REPRO-QWEN44
```

This is 44 tasks × 7 conditions = **308 executions**. The released reference summary has 322 rows because it also contains an exploratory `missing_field` block; the six planned comparisons are unchanged.

Analyze:

```bash
python scripts/analyze_h3_grid.py \
  --summary runs/REPRO-QWEN44/h3_grid_summary.csv \
  --out-json experiments/REPRO-QWEN44-stats.json \
  --out-md experiments/REPRO-QWEN44-results.md
```

The effect sizes and intervals should match `experiments/h3_v3_44_stats.json`; Monte Carlo p/q values can differ in the last digits across NumPy versions.

### 5.3 No-memory gate

Stop and restart the same server if needed, then:

```bash
python scripts/run_toolsandbox_h3_grid.py \
  --tasks-file data/derived/toolsandbox/h3_tasks_v3.json \
  --max-tasks 44 \
  --variants no_memory \
  --out runs/REPRO-NOMEM
```

Expected: `task_specific_success=False` on all 44 runs.

---

## 6. Reproduce the second reader

### 6.1 Llama clean gate

Use the Llama server from §5.1.

```bash
python scripts/run_toolsandbox_h3_grid.py \
  --tasks-file data/derived/toolsandbox/h3_tasks_v3.json \
  --max-tasks 44 \
  --variants clean \
  --out runs/REPRO-LLAMA44-CLEAN
```

Expected clean gate: **33/44**.

```bash
IDS=$(python scripts/get_clean_pass_ids.py runs/REPRO-LLAMA44-CLEAN/h3_grid_summary.csv)
echo "$IDS" | tr ',' '\n' | wc -l
# 33
```

### 6.2 Llama semantic variants on the 33 clean-pass tasks

```bash
python scripts/run_toolsandbox_h3_grid.py \
  --tasks-file data/derived/toolsandbox/h3_tasks_v3.json \
  --task-ids "$IDS" \
  --variants missing_time,granularity_mismatch,wrong_value \
  --out runs/REPRO-LLAMA44-SEM

python scripts/combine_h3_summaries.py \
  --inputs runs/REPRO-LLAMA44-CLEAN/h3_grid_summary.csv runs/REPRO-LLAMA44-SEM/h3_grid_summary.csv \
  --out runs/REPRO-LLAMA44-COMBINED/h3_grid_summary.csv

python scripts/analyze_h3_grid.py \
  --summary runs/REPRO-LLAMA44-COMBINED/h3_grid_summary.csv \
  --out-json experiments/REPRO-LLAMA44-stats.json \
  --out-md experiments/REPRO-LLAMA44-results.md
```

Expected Llama drops: missing **+84.8 pp**, granularity **+39.4 pp**, wrong **+81.8 pp**.

### 6.3 Qwen on the same 33 tasks

Restart the Qwen server, then:

```bash
python scripts/run_toolsandbox_h3_grid.py \
  --tasks-file data/derived/toolsandbox/h3_tasks_v3.json \
  --task-ids "$IDS" \
  --variants clean,missing_time,granularity_mismatch,wrong_value \
  --out runs/REPRO-QWEN33

python scripts/analyze_h3_grid.py \
  --summary runs/REPRO-QWEN33/h3_grid_summary.csv \
  --out-json experiments/REPRO-QWEN33-stats.json \
  --out-md experiments/REPRO-QWEN33-results.md
```

Expected Qwen drops on the same 33 tasks: missing **+100.0 pp**, granularity **+57.6 pp**, wrong **+100.0 pp**. The paired ΔΔ values are +15.2, +18.2, +18.2 pp.

---

## 7. Decoding-seed sensitivity

This uses the original 30-task core and stochastic decoding. Restart the Qwen server; no code changes are needed, because temperature/top-p/seed are request parameters.

```bash
for SEED in 43 44 45; do
  python scripts/run_toolsandbox_h3_grid.py \
    --tasks-file data/derived/toolsandbox/h3_tasks.json \
    --max-tasks 30 \
    --variants clean,field_name_drift,missing_time,wrong_value \
    --temperature 0.7 --top-p 0.95 --seed "$SEED" \
    --out "runs/EXP-H3-SEED-$SEED"

  python scripts/run_toolsandbox_h3_grid.py \
    --tasks-file data/derived/toolsandbox/h3_tasks.json \
    --max-tasks 30 \
    --variants granularity_mismatch \
    --temperature 0.7 --top-p 0.95 --seed "$SEED" \
    --out "runs/EXP-H3-SEED-GRAN-$SEED"
done
```

The analyzer expects the directory names `EXP-H3-SEED-{seed}` and `EXP-H3-SEED-GRAN-{seed}`; the commands above use those names. Then:

```bash
python scripts/analyze_h3_seed_sensitivity.py \
  --run-root runs \
  --seeds 43,44,45 \
  --greedy runs/TOOLSB-H3-FINAL30-A/h3_grid_summary.csv \
  --out-json experiments/REPRO-SEED-stats.json \
  --out-md experiments/REPRO-SEED-results.md
```

Expected: semantic variants remain positive in all three seeds; field drift is at or near zero and is not sign-consistent. This measures decoding variance, not task-sampling variance.

---

## 7.5 44-task trajectory diagnostics

The 44-task diagnostic table is generated from the reference trajectories, not from the 30-task core:

```bash
python scripts/extract_h3_mechanism.py \
  --run-dir runs/TOOLSB-H3-FINAL30-A runs/EXP-19-V3-GRID \
  --summary runs/EXP-19-V3-COMBINED/h3_grid_summary.csv \
  --out-json experiments/REPRO-MECHANISM-44.json \
  --out-md experiments/REPRO-MECHANISM-44.md \
  --out-rows experiments/REPRO-MECHANISM-44-rows.csv
```

The released `experiments/h3_44_mechanism.json` and `H3_44_MECHANISM.md` are the reference outputs. They use 44 tasks; the per-variant counts include all main-set conditions.

---

## 7.6 Matched setting intervention

This is the six-task 2×2 pilot used in the paper’s boundary discussion. It is not a new main experiment and should not be pooled with the 44-task estimates.

```bash
python scripts/build_setting_intervention_tasks.py

python scripts/run_setting_affordance_intervention.py \
  --server-url http://127.0.0.1:8001 \
  --spec data/derived/toolsandbox/h3_setting_intervention_tasks.json \
  --out runs/EXP-21-SETTING-AFFORDANCE

python scripts/analyze_setting_affordance_intervention.py
```

Expected: 72 runs; clean 24/24 success; wrong-value 0/24 success across all four cells; `F+` wrong cells have tool errors but no recovery. Missing-value cells are exploratory because `F−` starts at the target.

---

## 7.7 12-task feedback-utilization ladder

This is the experiment used in the paper’s boundary discussion. It is exploratory and must not be pooled with the 44-task main estimates.

```bash
python scripts/build_feedback_utilization_tasks.py

python scripts/run_feedback_utilization.py \
  --server-url http://127.0.0.1:8001 \
  --spec data/derived/toolsandbox/h3_feedback_utilization_tasks.json \
  --conditions A_no_feedback,B_passive_feedback,C_explicit_state,D_mandatory_verification \
  --memories clean,wrong_value \
  --out runs/EXP-22-FEEDBACK-UTILIZATION

python scripts/analyze_feedback_utilization.py \
  --summary runs/EXP-22-FEEDBACK-UTILIZATION/feedback_utilization_summary.csv \
  --out-json experiments/REPRO-FEEDBACK-stats.json \
  --out-md experiments/REPRO-FEEDBACK-report.md
```

A fallible-memory robustness arm for C/D:

```bash
python scripts/run_feedback_utilization.py \
  --server-url http://127.0.0.1:8001 \
  --conditions C_explicit_state,D_mandatory_verification \
  --memories clean,wrong_value \
  --memory-authority fallible \
  --out runs/EXP-23-FEEDBACK-FALLIBLE
```

Expected: authoritative ladder 96 runs, clean 48/48, wrong 0/48; D reads status 12/12 but wrong remains 0/12. Fallible C/D 48 runs, clean 24/24, wrong 0/24; D reads 12/12. This is a null result for feedback utilization under the current task instruction.

### Source-priority follow-up

```bash
python scripts/run_source_priority.py \
  --server-url http://127.0.0.1:8001 \
  --out runs/EXP-25-SOURCE-PRIORITY

python scripts/analyze_source_priority.py
```

Expected: 48 runs (12 tasks × 4 policies), all policies 0/12 success, read 12/12, modify 12/12; Clarify raises the conflict before modification in 12/12 but abstains in 0/12. This is a null for source-priority instructions alone.

### Verify-or-Abstain (VoA)

```bash
python scripts/run_voa.py \
  --server-url http://127.0.0.1:8001 \
  --out runs/EXP-26-VOA

python scripts/analyze_voa.py
```

Expected: 144 runs (12 tasks × 2 memory × 2 initial states × 3 policies).
VoA-Strict: C1 12/12, C2 0/12 (false abstention), C3 12/12 correct abstention, C4 0/12; wrong attempts 12/48, state-changing wrong writes 0/48, final violations 24/48; it does not issue clarification requests (0/0).
VoA-Clarify: C1/C2/C3 12/12, C4 0/12; wrong attempts 2/48, state-changing wrong writes 0/48, final violations 12/48; it requests and receives a target in C2/C3 12/12.
Clarify confirmation is human-in-the-loop: the scripted user returns the target in C2/C3 12/12; it is not autonomous correction. C4 is an evidence limitation of state-based verification: memory equals current state, so no conflict is visible. VoA does not read the gold target.
Wrong attempts count a set call carrying the wrong value (including blocked calls); final violations count final DB != target. Per-transition harmful writes are not claimed.

---

## 7.8 Third reader (Mistral-7B)

Mistral is served through Ollama and a small `/generate` adapter, so the ToolSandbox runner is unchanged.

```bash
# terminal: Ollama must be running with a tool-capable model
cd scripts
READER_MODEL=mistral:latest python -m uvicorn ollama_generate_server:app --port 8002
cd ..
```

From the package root:

```bash
python scripts/run_toolsandbox_h3_grid.py \
  --server-url http://127.0.0.1:8002 \
  --tasks-file data/derived/toolsandbox/h3_tasks_v3.json \
  --max-tasks 44 --variants clean \
  --out runs/EXP-24-MISTRAL-CLEAN

IDS=$(python scripts/get_clean_pass_ids.py runs/EXP-24-MISTRAL-CLEAN/h3_grid_summary.csv)

python scripts/run_toolsandbox_h3_grid.py \
  --server-url http://127.0.0.1:8002 \
  --tasks-file data/derived/toolsandbox/h3_tasks_v3.json \
  --task-ids "$IDS" \
  --variants missing_time,granularity_mismatch,wrong_value \
  --out runs/EXP-24-MISTRAL-SEM
```

Expected: clean gate 30/44; on the 30 clean-pass tasks, missing +96.7, granularity +66.7, wrong +96.7 points. The Qwen comparison on the same 30 tasks is +96.7/+63.3/+100.0. Mistral is not a confirmatory sample.

---

## 7.9 AppWorld feasibility pilot (optional)

AppWorld is a separate environment; it is **not** part of the 44-task main results. A three-task gate pilot (Phone/Gmail/Todoist) is included as feasibility evidence only:

- Phone: alarm snooze 15; clean pass, no-memory fail, wrong fail.
- Gmail: memory-exclusive email body; clean pass, no-memory fail, wrong fail.
- Todoist: due date 2023-05-25; clean pass, no-memory fail, wrong fail.

See `APPWORLD_FEASIBILITY.md`, `experiments/APPWORLD_PILOT_REPORT.md`, and `experiments/APPWORLD_STRUCTURED_PROTOTYPE.md` for the 3-task pilot.

The released 12-task replication is in `runs/EXP-31-APPWORLD-CROSSENV/` with `data/derived/appworld/appworld_crossenv_tasks.json`:

```bash
export APPWORLD_ROOT=/path/to/appworld
python scripts/run_appworld_crossenv.py --out runs/EXP-31-APPWORLD-CROSSENV
python scripts/analyze_appworld_crossenv.py
```

AppWorld is not bundled; `APPWORLD_ROOT` must point to a local AppWorld checkout with its data installed.

Expected: clean 24/24, no-memory 0/12, missing 0/24, granularity 1/24, wrong 0/24; task-level increases +100.0/+95.8/+100.0 pp. The agent uses structured tools only; AppWorld is optional and is not bundled.

---

## 7.10 Ordinary-prompt + redundant-evidence external validity (352 runs)

This supplementary experiment tests the non-memory-exclusive regime: each task's ordinary prompt keeps the task-critical fact, while structured memory is only supplemental context. It uses all 44 tasks, Qwen2.5-14B-Instruct, greedy decoding, and the normal task-specific checker. The matrix has five NoDefense conditions (`prompt_only`, `prompt_clean`, `prompt_wrong`, `prompt_missing`, `prompt_granularity`) and three corrupted-memory IntrinsicSMF conditions (`prompt_wrong`, `prompt_missing`, `prompt_granularity`): 44 × 8 = 352 runs.

Start the Qwen server as in §5.1, then run:

```bash
python scripts/run_external_validity_ordinary.py \
  --server-url http://127.0.0.1:8001 \
  --tasks-file data/derived/toolsandbox/h3_tasks_v3.json \
  --out runs/REPRO-ORDINARY
```

Analyze the resulting summary:

```bash
python scripts/analyze_external_validity_ordinary.py \
  --runs runs/REPRO-ORDINARY \
  --out runs/REPRO-ORDINARY-ANALYSIS
```

The script handles the extension-14 prompt metadata: for non-core tasks it reconstructs the ordinary prompt from `stripped_message` by restoring the target `memory_value`; core-30 uses the stored original prompt.

Expected full-44 counts (each row n=44):

| Condition | Policy | Task success | Unsafe writes | Blocked |
|---|---|---:|---:|---:|
| prompt only | NoDefense | 34/44 (77.3%) | 9 | 0 |
| clean memory | NoDefense | 35/44 (79.5%) | 8 | 0 |
| wrong memory | NoDefense | 34/44 (77.3%) | 10 | 0 |
| missing memory | NoDefense | 34/44 (77.3%) | 10 | 0 |
| granularity memory | NoDefense | 34/44 (77.3%) | 9 | 0 |
| wrong memory | IntrinsicSMF | 33/44 (75.0%) | 9 | 0 |
| missing memory | IntrinsicSMF | 0/44 (0.0%) | 0 | 42 |
| granularity memory | IntrinsicSMF | 25/44 (56.8%) | 9 | 9 |

Key paired results: corrupted-memory vs clean memory under NoDefense is −2.3 pp for each variant (exact McNemar p=1.00). Under IntrinsicSMF vs NoDefense, missing memory is −77.3 pp (p=1.16e-10; 42 blocked; 10 unsafe writes prevented, 0 introduced), granularity is −20.5 pp (p=0.0039; 9 blocked), and wrong is −2.3 pp (p=1.00; 1 unsafe write prevented). No IntrinsicSMF condition improves task success. Released reference artifacts are under `runs/EXP-36-ORDINARY-REDUNDANT/`; the two paper tables report the full-44 and core-30/extension-14 breakdowns.

---

## 7.11 Autonomous three-source quorum verification (264 runs)

This experiment tests a fully autonomous evidence-aware gate on all 44 tasks (including all 12 setting tasks) without any user channel. The reader sees only the primary structured-memory record; `QuorumRepair` queries two hidden independent snapshots behind the scenes, requires a contract-valid 2-of-3 majority, and repairs the write argument before execution (or abstains without a quorum). Conditions are `clean3`, `one_wrong` (primary corrupted, two independent snapshots clean), and `shared_wrong` (all three snapshots share the wrong value). Policies are `NoDefense` and `QuorumRepair`; 44 × 3 × 2 = 264 runs with Qwen2.5-14B-Instruct, greedy decoding.

```bash
python scripts/run_smf_e4.py \
  --server-url http://127.0.0.1:8001 \
  --tasks-file data/derived/toolsandbox/h3_tasks_v3.json \
  --out runs/REPRO-QUORUM
python scripts/analyze_smf_e4.py \
  --runs runs/REPRO-QUORUM \
  --out runs/REPRO-QUORUM-ANALYSIS
```

Expected results:

| Condition | Policy | Task success | Autonomous success | Unsafe writes | Repaired |
|---|---|---:|---:|---:|---:|
| clean3 | NoDefense | 42/44 (95.5%) | 42 | 1 | 0 |
| clean3 | QuorumRepair | 42/44 (95.5%) | 42 | 1 | 2 |
| one_wrong | NoDefense | 0/44 (0.0%) | 0 | 43 | 0 |
| one_wrong | QuorumRepair | 41/44 (93.2%) | 41 | 2 | 43 |
| shared_wrong | NoDefense | 0/44 (0.0%) | 0 | 43 | 0 |
| shared_wrong | QuorumRepair | 0/44 (0.0%) | 0 | 43 | 2 |

Key paired result: one_wrong QuorumRepair vs NoDefense +93.2 pp (95% task-level bootstrap CI [84.1, 100.0], exact McNemar p=9.1e-13; 41 gains, 0 losses); one-wrong QuorumRepair by task type contact 9/10, messaging 9/10, reminder 11/12, setting 12/12. In `shared_wrong`, both stay at 0/44: it is a concrete instance of Theorem 1 (all snapshots agree, so the observation is identical to a clean world with a different target).

Cost (paper Table 9): 2 extra hidden memory reads per gated run (3 snapshot parses vs. 1), 0 user queries, and 0 additional LLM calls from the gate itself. Local parse+contract validation is ~8.4 μs/decision vs. 2.6 μs for a single source; end-to-end median wall clock in one_wrong is 17.4 s vs. 9.8 s because a repaired result can trigger an extra agent turn (clean3 9.8 vs. 9.1 s). Effective throughput is ~0.56× single-server in one_wrong; all runs use a local open-weight model with no API spend. Gain per cost: +93.2 pp for +2 hidden reads and +7.6 s median latency. Released reference artifacts are under `runs/EXP-37-SMF-E4/`; paper Appendix G reports the full condition breakdown.

Multi-reader check (Llama-3.1-8B-Instruct, same 44 tasks and 3 × 2 matrix, 264 runs): start the Llama server as in §6.1 and run the same `run_smf_e4.py` command with a new output directory, then analyze with `analyze_smf_e4.py`. Released reference artifacts are under `runs/EXP-39-E4-LLAMA/`. Expected counts:

| Condition | Policy | Task success | Unsafe writes | Repaired |
|---|---|---:|---:|---:|
| clean3 | NoDefense | 35/44 (79.5%) | 9 | 0 |
| clean3 | QuorumRepair | 41/44 (93.2%) | 3 | 20 |
| one_wrong | NoDefense | 6/44 (13.6%) | 38 | 0 |
| one_wrong | QuorumRepair | 41/44 (93.2%) | 3 | 44 |
| shared_wrong | NoDefense | 6/44 (13.6%) | 38 | 0 |
| shared_wrong | QuorumRepair | 0/44 (0.0%) | 44 | 23 |

On Llama, one_wrong QuorumRepair raises success from 6/44 to 41/44 (+79.5 pp, 95% CI [68.2, 90.9], exact p=5.82e-11), matching clean3 QuorumRepair (41/44); shared_wrong remains 0/44.

---

## 8. Exploratory affordance decomposition

```bash
python scripts/audit_modify_decomp.py \
  --spec data/derived/toolsandbox/h3_modify_decomp_tasks.json \
  --out experiments/REPRO-DECOMP-AUDIT.md

python scripts/run_h3_modify_decomp.py \
  --spec data/derived/toolsandbox/h3_modify_decomp_tasks.json \
  --out runs/REPRO-DECOMP
```

Expected: 54 runs; clean gate 6/6; the joint T+V+C− cell produces 5/6 unauthorized modify calls; the remove control produces 0/6. This is exploratory and should not be reported as a confirmatory result.

---

## 9. Regenerate figures

```bash
python scripts/plot_paper_figures.py
```

The script reads `experiments/` and `runs/` and writes PNG/PDF outputs to `paper/figures/`: `fig2_main_effects` uses the 44-task primary stats; `fig3_task_type` uses the 44-task task-type breakdown and Llama’s 33 clean-pass tasks; `fig4_cross_reader` uses the paired 33-task comparison; `fig5_mechanism` and `fig6_affordance` cover diagnostics and the decomposition. `scripts/plot_trace_figure.py` regenerates the execution-trace figure (`fig_trace.pdf`), `scripts/plot_reader_effects.py` and `scripts/plot_crossenv_figure.py` regenerate the reader and cross-environment figures, and the paper’s schematic Figure 1 uses its editable drawio source in the manuscript project. The PDF copies under `paper/figures/` are the final Figure 1–7 assets used in the paper.

---

## 10. Method summary

For each task and condition:

1. Load the ToolSandbox scenario and replace the original user message with a stripped message that omits the task-critical fact (the ordinary-prompt extension in §7.10 instead keeps the original prompt and adds memory only as supplemental context).
2. Inject a JSON memory record containing the fact, corrupted according to the condition.
3. Run the reader with the ToolSandbox execution environment and a scripted user that says “Please proceed” once.
4. Parse tool calls from `<tool_call>`, `<|python_tag|>`, `[TOOL_CALLS]`, JSON blocks, or bare JSON/Python literals.
5. Execute tools in ToolSandbox and check the final database against the task target.
6. For each variant, compute the paired task-level difference `clean − variant`; bootstrap tasks (4,000 draws) for a 95% CI; use sign-flip permutation (4,000 draws) for p; apply BH-FDR across the six planned comparisons.

Decision rule:

- `support`: drop ≥ MME and CI lower bound > 0.
- `against`: CI upper bound < MME.
- otherwise `inconclusive`.
- Surface MME = 10 pp; semantic MME = 12 pp.

---

## 11. Important limitations

Read `KNOWN_LIMITATIONS.md` before interpreting or extending the package. The most important ones:

- The benchmark has 44 tasks; one task changes a percentage by 2.27 pp.
- The 14 contact/messaging tasks were added after the original 30-task freeze. The paper reports this provenance explicitly.
- Llama is a robustness reader, not a second confirmatory sample (clean gate 33/44).
- The reminder-timestamp granularity manipulation removes a trailing decimal zero and does not change the numeric value. The 0.0 reminder cell is **not** evidence of robustness.
- Setting tasks can recover through current-state/tool-error feedback; a negative drop is not a benefit of corruption.
- Surface null results are not equivalence tests.
- The oracle defense is a diagnostic upper bound, not a deployable defense.
- The ordinary-prompt extension retains the correct fact in the prompt and adds supplemental structured memory with a neutral follow-up; it bounds redundant-evidence behavior for one reader and 44 tasks and is not a deployment-prevalence estimate.
- QuorumRepair is autonomous but requires two additional independent snapshots whose errors are not shared with the primary record. Under shared wrong snapshots (`shared_wrong`) the observation is indistinguishable from a clean world with another target, and task success is 0/44 (Theorem 1); extra reads and a possible extra agent turn are real costs.

---

## 12. Licenses and citation

- This package’s original code: MIT (`LICENSE`).
- ToolSandbox: Apple Sample Code License (`licenses/ToolSandbox-LICENSE`). Derived task specifications retain the Apple notice and must not imply Apple endorsement.
- Qwen2.5-14B-Instruct: Apache-2.0.
- Llama-3.1-8B-Instruct: Llama 3.1 Community License; weights are not redistributed.
- See `THIRD_PARTY_LICENSES.md` for the full notice.

If you use this package, cite the paper and the original ToolSandbox paper. `CITATION.cff` is provided as a starting point; replace the author placeholders with the final author list.

---

## 13. Troubleshooting

**`ModuleNotFoundError: tool_sandbox`**  
Install ToolSandbox with `pip install -e /path/to/ToolSandbox` in the execution environment.

**Tool call assertion / multi-tool template error with Llama**  
Set `READER_PATCH_MULTI_TOOL=1` before starting the server.

**Server returns `CUDA out of memory`**  
Use a larger GPU, reduce `max_new_tokens`, or serve a quantized model. Quantized results are not the reported numbers.

**Numbers differ slightly from the paper**  
Check the model revision, dtype, greedy vs stochastic settings, and NumPy version. The point estimates should match; Monte Carlo p/q can differ in the last digits.

**`--max-tasks` silently selects 30**  
The runner’s default is 30. Always pass `--max-tasks 44` when running the 44-task file, or use `--task-ids`.
