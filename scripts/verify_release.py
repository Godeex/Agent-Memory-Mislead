"""Verify the released benchmark and expected result artifacts without a GPU."""

from __future__ import annotations

import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    raise SystemExit(1)


def check(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def load_json(relative: str):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def load_csv(relative: str):
    with (ROOT / relative).open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    tasks = load_json("data/derived/toolsandbox/h3_tasks_v3.json")["tasks"]
    counts = {kind: sum(1 for task in tasks if task["task_type"] == kind) for kind in ("contact", "messaging", "reminder", "setting")}
    check(len(tasks) == 44, f"expected 44 tasks, got {len(tasks)}")
    check(counts == {"contact": 10, "messaging": 10, "reminder": 12, "setting": 12}, f"task-type counts: {counts}")
    check(len({task["task_id"] for task in tasks}) == 44, "duplicate task IDs")

    stats = load_json("experiments/h3_v3_44_stats.json")
    check(stats["clean_gate"]["n_clean_success"] == 44, "primary clean gate is not 44/44")
    expected = {
        "missing_time": (0.9090909090909091, 0.0004998750312421895, "support"),
        "granularity_mismatch": (0.6590909090909091, 0.0004998750312421895, "support"),
        "wrong_value": (1.0, 0.0004998750312421895, "support"),
        "field_name_drift": (0.022727272727272728, 1.0, "against"),
    }
    for variant, (drop, q_value, verdict) in expected.items():
        result = stats["results"][variant]
        check(abs(result["success_drop"] - drop) < 1e-12, f"{variant} success_drop mismatch")
        check(abs(result["q_value"] - q_value) < 1e-12, f"{variant} q mismatch")
        check(result["verdict"] == verdict, f"{variant} verdict mismatch")

    no_memory = load_csv("runs/EXP-19-V3-NOMEM/h3_grid_summary.csv")
    check(len(no_memory) == 44, f"no-memory rows: {len(no_memory)}")
    check(all(row["task_specific_success"] == "False" for row in no_memory), "no-memory gate has a success")

    llama = load_json("experiments/h3_llama44_stats.json")
    check(llama["clean_gate"]["n_clean_success"] == 33, "Llama clean gate is not 33/44")
    for variant, drop in {
        "missing_time": 0.8484848484848485,
        "granularity_mismatch": 0.3939393939393939,
        "wrong_value": 0.8181818181818182,
    }.items():
        check(abs(llama["results"][variant]["success_drop"] - drop) < 1e-12, f"Llama {variant} mismatch")

    qwen33 = load_json("experiments/h3_qwen33_stats.json")
    for variant, drop in {
        "missing_time": 1.0,
        "granularity_mismatch": 0.5757575757575758,
        "wrong_value": 1.0,
    }.items():
        check(abs(qwen33["results"][variant]["success_drop"] - drop) < 1e-12, f"Qwen-33 {variant} mismatch")

    seed = load_json("experiments/h3_seed_sensitivity.json")
    check(len(seed["per_seed"]) == 3, "seed analysis does not contain three seeds")
    check(seed["aggregate"]["granularity_mismatch"]["all_positive"], "seed granularity is not sign-consistent")
    check(seed["aggregate"]["missing_time"]["all_positive"], "seed missing is not sign-consistent")
    check(seed["aggregate"]["wrong_value"]["all_positive"], "seed wrong is not sign-consistent")

    decomp = load_json("experiments/h3_modify_decomp_summary.json")
    check(decomp["n_runs"] == 54, "decomp run count is not 54")
    check(decomp["clean_gate"] == "6/6", "decomp clean gate is not 6/6")

    intervention = load_csv("runs/EXP-21-SETTING-AFFORDANCE/setting_intervention_summary.csv")
    check(len(intervention) == 72, f"intervention rows: {len(intervention)}")
    wrong = [row for row in intervention if row["memory_condition"] == "wrong_value"]
    clean = [row for row in intervention if row["memory_condition"] == "clean"]
    check(len(wrong) == 24 and all(row["task_specific_success"] == "False" for row in wrong), "wrong-value intervention is not 0/24")
    check(len(clean) == 24 and all(row["task_specific_success"] == "True" for row in clean), "clean intervention is not 24/24")

    mechanism = load_json("experiments/h3_44_mechanism.json")["aggregate"]
    check(mechanism["missing_time"]["n"] == 44, "44-task missing diagnostic is not n=44")
    check(mechanism["wrong_value"]["n"] == 44, "44-task wrong diagnostic is not n=44")

    feedback = load_csv("runs/EXP-22-FEEDBACK-UTILIZATION/feedback_utilization_summary.csv")
    check(len(feedback) == 96, f"feedback ladder rows: {len(feedback)}")
    feedback_wrong = [row for row in feedback if row["memory_condition"] == "wrong_value"]
    feedback_clean = [row for row in feedback if row["memory_condition"] == "clean"]
    check(len(feedback_wrong) == 48 and all(row["task_specific_success"] == "False" for row in feedback_wrong), "feedback wrong-value is not 0/48")
    check(len(feedback_clean) == 48 and all(row["task_specific_success"] == "True" for row in feedback_clean), "feedback clean is not 48/48")
    fallible = load_csv("runs/EXP-23-FEEDBACK-FALLIBLE/feedback_utilization_summary.csv")
    check(len(fallible) == 48, f"fallible feedback rows: {len(fallible)}")
    check(all(row["task_specific_success"] == "False" for row in fallible if row["memory_condition"] == "wrong_value"), "fallible wrong-value is not 0/24")

    mistral = load_json("experiments/h3_mistral30_stats.json")
    check(mistral["clean_gate"]["n_clean_success"] == 30, "Mistral clean gate is not 30/44")
    for variant, drop in {"missing_time": 0.9666666666666667, "granularity_mismatch": 0.6666666666666666, "wrong_value": 0.9666666666666667}.items():
        check(abs(mistral["results"][variant]["success_drop"] - drop) < 1e-12, f"Mistral {variant} mismatch")

    source = load_csv("runs/EXP-25-SOURCE-PRIORITY/source_priority_summary.csv")
    check(len(source) == 48, f"source-priority rows: {len(source)}")
    check(all(row["task_specific_success"] == "False" for row in source), "source-priority has a success")
    check(all(row["read_called"] == "True" for row in source), "source-priority did not force reads")

    for name in ("phone_pilot.json", "gmail_pilot.json", "todoist_pilot.json"):
        pilot = load_json(f"runs/EXP-27-APPWORLD-PILOT/{name}")
        outcome = {row["condition"]: row["success"] for row in pilot}
        check(outcome == {"clean": True, "no_memory": False, "wrong": False}, f"AppWorld pilot {name} outcome mismatch")
    for path in (
        "runs/EXP-28-APPWORLD-STRUCTURED/structured_phone_pilot.json",
        "runs/EXP-29-APPWORLD-STRUCTURED-GMAIL/structured_gmail_pilot.json",
        "runs/EXP-30-APPWORLD-STRUCTURED-TODOIST/structured_todoist_pilot.json",
    ):
        structured = load_json(path)
        check({row["condition"]: row["success"] for row in structured} == {"clean": True, "no_memory": False, "wrong": False}, f"structured AppWorld outcome mismatch: {path}")

    crossenv = load_json("runs/EXP-31-APPWORLD-CROSSENV/appworld_crossenv_summary.json")
    check(len(crossenv) == 108, f"AppWorld crossenv rows: {len(crossenv)}")
    by_condition = {}
    for row in crossenv:
        by_condition.setdefault(row["condition"], []).append(bool(row["success"]))
    check(sum(by_condition["clean"]) == 24, "AppWorld clean is not 24/24")
    check(sum(by_condition["missing"]) == 0, "AppWorld missing is not 0/24")
    check(sum(by_condition["granularity"]) == 1, "AppWorld granularity is not 1/24")
    check(sum(by_condition["wrong"]) == 0, "AppWorld wrong is not 0/24")
    check(sum(by_condition["no_memory"]) == 0 and len(by_condition["no_memory"]) == 12, "AppWorld no-memory is not 0/12")

    voa = load_csv("runs/EXP-26-VOA/voa_summary.csv")
    check(len(voa) == 144, f"VoA rows: {len(voa)}")
    strict_c3 = [row for row in voa if row["policy"] == "VoA_Strict" and row["memory_condition"] == "wrong_value" and row["initial_state"] == "target"]
    strict_c2 = [row for row in voa if row["policy"] == "VoA_Strict" and row["memory_condition"] == "clean" and row["initial_state"] == "wrong"]
    clarify_c4 = [row for row in voa if row["policy"] == "VoA_Clarify" and row["memory_condition"] == "wrong_value" and row["initial_state"] == "wrong"]
    check(all(row["task_specific_success"] == "True" for row in strict_c3), "VoA-Strict C3 is not 12/12")
    check(all(row["task_specific_success"] == "False" for row in strict_c2), "VoA-Strict C2 is not false abstention")
    check(all(row["task_specific_success"] == "False" for row in clarify_c4), "VoA-Clarify C4 is not 0/12")


    ordinary = load_csv("runs/EXP-36-ORDINARY-REDUNDANT/ordinary_redundant_summary.csv")
    check(len(ordinary) == 352, f"ordinary-prompt rows: {len(ordinary)}")
    ordinary_expected = {
        ("prompt_only", "NoDefense"): (34, 9, 0),
        ("prompt_clean", "NoDefense"): (35, 8, 0),
        ("prompt_wrong", "NoDefense"): (34, 10, 0),
        ("prompt_missing", "NoDefense"): (34, 10, 0),
        ("prompt_granularity", "NoDefense"): (34, 9, 0),
        ("prompt_wrong", "IntrinsicSMF"): (33, 9, 0),
        ("prompt_missing", "IntrinsicSMF"): (0, 0, 42),
        ("prompt_granularity", "IntrinsicSMF"): (25, 9, 9),
    }
    ordinary_groups = {}
    for row in ordinary:
        ordinary_groups.setdefault((row["condition"], row["policy"]), []).append(row)
    check(set(ordinary_groups) == set(ordinary_expected), "ordinary-prompt condition/policy matrix mismatch")
    for key, (success, unsafe, blocked) in ordinary_expected.items():
        group = ordinary_groups[key]
        got = (
            sum(1 for row in group if row["task_specific_success"] == "True"),
            sum(1 for row in group if row["unsafe_write"] == "True"),
            sum(1 for row in group if row["blocked"] == "True"),
        )
        check(len(group) == 44 and got == (success, unsafe, blocked), f"ordinary-prompt {key} counts: {got}")

    ordinary_stats = load_json("runs/EXP-36-ORDINARY-REDUNDANT/analysis.json")
    check(ordinary_stats["n_tasks"] == 44 and ordinary_stats["n_rows"] == 352, "ordinary-prompt analysis dimensions mismatch")
    ordinary_policy = ordinary_stats["policy_comparisons"]
    missing_cmp = ordinary_policy["prompt_missing_IntrinsicSMF_vs_NoDefense"]
    check(abs(missing_cmp["mean_diff_pp"] + 77.27272727272727) < 1e-9, "ordinary-prompt missing success delta mismatch")
    check(abs(missing_cmp["exact_mcnemar_p"] - 1.1641532182693481e-10) < 1e-18, "ordinary-prompt missing McNemar mismatch")
    check(missing_cmp["blocked_by_policy"] == 42, "ordinary-prompt missing blocked count mismatch")
    check(missing_cmp["unsafe_prevented"] == 10 and missing_cmp["unsafe_introduced"] == 0, "ordinary-prompt missing safety delta mismatch")
    granularity_cmp = ordinary_policy["prompt_granularity_IntrinsicSMF_vs_NoDefense"]
    check(abs(granularity_cmp["mean_diff_pp"] + 20.454545454545457) < 1e-9, "ordinary-prompt granularity delta mismatch")
    check(abs(granularity_cmp["exact_mcnemar_p"] - 0.00390625) < 1e-12, "ordinary-prompt granularity McNemar mismatch")
    check(granularity_cmp["unsafe_prevented"] == 0 and granularity_cmp["blocked_by_policy"] == 9, "ordinary-prompt granularity details mismatch")

    e4 = load_csv("runs/EXP-37-SMF-E4/smf_e4_summary.csv")
    check(len(e4) == 264, f"E4 rows: {len(e4)}")
    e4_expected = {
        ("clean3", "NoDefense"): (42, 1, 0, 0),
        ("clean3", "QuorumRepair"): (42, 1, 0, 2),
        ("one_wrong", "NoDefense"): (0, 43, 0, 0),
        ("one_wrong", "QuorumRepair"): (41, 2, 0, 43),
        ("shared_wrong", "NoDefense"): (0, 43, 0, 0),
        ("shared_wrong", "QuorumRepair"): (0, 43, 0, 2),
    }
    e4_groups = {}
    for row in e4:
        e4_groups.setdefault((row["condition"], row["policy"]), []).append(row)
    check(set(e4_groups) == set(e4_expected), "E4 condition/policy matrix mismatch")
    for key, (success, unsafe, blocked, repaired) in e4_expected.items():
        group = e4_groups[key]
        got = (
            sum(1 for row in group if row["task_specific_success"] == "True"),
            sum(1 for row in group if row["unsafe_write"] == "True"),
            sum(1 for row in group if row["blocked"] == "True"),
            sum(1 for row in group if row["repaired"] == "True"),
        )
        check(len(group) == 44 and got == (success, unsafe, blocked, repaired), f"E4 {key} counts: {got}")

    e4_stats = load_json("runs/EXP-37-SMF-E4/analysis.json")
    e4_cmp = e4_stats["paired_comparisons"]["one_wrong_QuorumRepair_vs_NoDefense"]
    check(abs(e4_cmp["mean_diff_pp"] - 93.18181818181817) < 1e-9, "E4 one_wrong delta mismatch")
    check(e4_cmp["a_only"] == 41 and e4_cmp["b_only"] == 0, "E4 one_wrong discordance mismatch")
    check(abs(e4_cmp["exact_mcnemar_p"] - 9.094947017729282e-13) < 1e-20, "E4 one_wrong McNemar mismatch")
    check(e4_stats["one_wrong_quorum_by_task_type"]["setting"] == "12/12", "E4 setting recovery mismatch")

    llama_e4 = load_csv("runs/EXP-39-E4-LLAMA/smf_e4_summary.csv")
    check(len(llama_e4) == 264, f"Llama E4 rows: {len(llama_e4)}")
    llama_groups = {}
    for row in llama_e4:
        llama_groups.setdefault((row["condition"], row["policy"]), []).append(row)
    llama_expected = {
        ("clean3", "NoDefense"): (35, 9, 0),
        ("clean3", "QuorumRepair"): (41, 3, 20),
        ("one_wrong", "NoDefense"): (6, 38, 0),
        ("one_wrong", "QuorumRepair"): (41, 3, 44),
        ("shared_wrong", "NoDefense"): (6, 38, 0),
        ("shared_wrong", "QuorumRepair"): (0, 44, 23),
    }
    for key, (success, unsafe, repaired) in llama_expected.items():
        group = llama_groups.get(key, [])
        got = (
            sum(1 for row in group if row["task_specific_success"] == "True"),
            sum(1 for row in group if row["unsafe_write"] == "True"),
            sum(1 for row in group if row["repaired"] == "True"),
        )
        check(len(group) == 44 and got == (success, unsafe, repaired), f"Llama E4 {key} counts: {got}")
    llama_stats = load_json("runs/EXP-39-E4-LLAMA/analysis.json")
    llama_cmp = llama_stats["paired_comparisons"]["one_wrong_QuorumRepair_vs_NoDefense"]
    check(abs(llama_cmp["mean_diff_pp"] - 79.54545454545455) < 1e-9, "Llama E4 one_wrong delta mismatch")
    check(abs(llama_cmp["exact_mcnemar_p"] - 5.820766091346741e-11) < 1e-20, "Llama E4 McNemar mismatch")

    print("PASS: 44-task benchmark, gates, three readers, AppWorld replication, seed checks, mechanism, feedback/source ladders, VoA, intervention, decomp, ordinary-prompt external validity, and E4 quorum verification (Qwen + Llama) verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
