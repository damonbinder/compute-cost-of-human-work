"""Build the SWE-Marathon v1.2 candidate rows.

Adapted from dataset/research/swe-marathon/make_rows.py (v1.1). Same compute recipe:
the published per-rollout token total C is the whole prefix re-read on every API call
plus the output, so for an append-only dialog with k API turns

    P    = 2C/k        processed positions, one weights pass each
    Nbar = C/k         mean attended context (held at 200,000 where larger)
    flops = 2*N_active*P + 4*L*d_attn*Nbar*P

per trial, averaged over the cell's passing trials.

What differs from v1.1, and why:
- k. v1.2 links one trajectory per (task, configuration) for six configurations per task,
  120 in all. Every v1.2 trial does publish `steps`, which on all 120 linked trajectories
  equals the trajectory's row count (one row per tool call), not its API-turn count
  max(step). k is therefore measured where the trial's trajectory is linked and otherwise
  taken as steps / rho, rho being the median steps-to-turns ratio for that agent harness
  over the 120 v1.2 trajectories (Muse Code has none in v1.2 and takes its v1.1 median,
  0.991 over 91 trajectories, from the v1.1 turns table).
- The output check. Each linked trajectory measures that trial's output tokens O, a hard
  floor on P. The cell's one linked trajectory is the cell's check, whatever its reward,
  because the check tests whether the harness kept an append-only context on that task.
  O/P > 1 withholds the cell, as in v1.1. A cell with no linked trajectory is unchecked;
  it is written to the held-back file, not the candidate file (open case in the note).
- Cost. v1.2 trials publish no dollar figure, so ai_cost_basis is not_available.
- Models not in models.csv (GPT-6.3 Astra) get every column except compute_flops,
  its range and attention_ratio; row-arithmetic.csv carries P and Nbar per trial so the
  FLOPs follow once the registry entry exists. Re-running with that entry in models.csv
  (or in --extra-models) fills them.

Usage   python3 make_rows_v12.py --derived derived --models <dataset/models.csv>
                 --points <dataset/points.csv> --out .
        [--extra-models <csv with the models.csv header>]
Reads   derived/{cells,trials,turns,task-meta}.csv from extract_v12.py and fetch_turns_v12.py
        dataset/models.csv; dataset/points.csv (only to reuse task names, ids and texts)
        dataset/research/attention-correction/architectures.py (attention shape at the
        ends of the parameter range, as research/compute-range/compute_range.py does)
Writes  swe-marathon-v1-2.csv               candidate rows, points.csv's 49 columns
        swe-marathon-v1-2-held-back.csv     cells clearing the pass floor but not built
        dispositions.csv                    every v1.2 cell not built, with its reason
        row-arithmetic.csv                  per row: C, k, P, Nbar, r, O/P, FLOPs
        trial-arithmetic.csv                per passing trial behind a built or held row
Stdlib only.
"""
import argparse, csv, os, statistics as st, sys

PASS_RATE_FLOOR = 0.5
TRAINING_DELIVERABLE = {"parameter-golf", "post-train-ifeval-gpu"}
OUTPUT_SHARE_REFUTED = 1.0
OUTPUT_SHARE_THIN = 0.5
CHARS_PER_TOKEN = 4
CONTEXT_CAP = 200_000
RHO_MUSE_CODE_V11 = 0.9907   # v1.1 median steps / max(step), Muse Code, 91 trajectories
ANTIGRAVITY = "Antigravity CLI"

MODEL_ID = {
    "GPT-6.3 Astra": "gpt-6-3-astra", "GPT-6.2 Astra": "gpt-6-2-astra",
    "Claude Fable 5.2": "claude-fable-5-2", "Claude Opus 5.5": "claude-opus-5-5",
    "GPT-6.2 Sol": "gpt-6-2-sol", "Claude Sonnet 5.5": "claude-sonnet-5-5",
    "Gemini 4 Neon": "gemini-4-neon", "GPT-6 Astra": "gpt-6-astra",
    "GPT-6.1 Sol": "gpt-6-1-sol", "Gemini 4 Carbon": "gemini-4-carbon",
    "Gemini 4 Argon": "gemini-4-argon", "Gemini 4 Hydrogen": "gemini-4-hydrogen",
    "Claude Haiku 5.5": "claude-haiku-5-5", "Kimi K3.1 Pro": "kimi-k3-1-pro",
    "Muse Wonder": "muse-wonder",
    # The variant string is deepseek/deepseek-v4.1-flash; the runs are dated 2026-11-24 to
    # 2026-11-26, before the 1214 release, so the weights are the 1017 update.
    "DeepSeek V4.1 Flash": "deepseek-v4-1-flash-1017",
}
SHORT_MODEL = {
    "gpt-6-3-astra": "astra63", "gpt-6-2-astra": "astra62", "claude-fable-5-2": "fable52",
    "claude-opus-5-5": "opus55", "gpt-6-2-sol": "sol62", "claude-sonnet-5-5": "sonnet55",
    "gemini-4-neon": "gem4neon", "gpt-6-astra": "astra", "gpt-6-1-sol": "sol61",
    "gemini-4-carbon": "gem4carbon", "gemini-4-argon": "gem4argon",
    "gemini-4-hydrogen": "gem4hydrogen", "claude-haiku-5-5": "haiku55",
    "kimi-k3-1-pro": "kimik31pro", "muse-wonder": "musewonder",
    "deepseek-v4-1-flash-1017": "dsv41flash",
}
SHORT_TASK = {
    "kubernetes-rust-rewrite": "k8srust", "excel-clone": "excel", "ruby-rust-port": "rubyrust",
    "mastodon-clone": "mastodon", "trimul-cuda": "trimul", "find-network-alignments": "ppialign",
    "wasm-simd": "wasmsimd", "zstd-decoder": "zstd", "jax-pytorch-rewrite": "jaxtorch",
    "vliw-kernel-optimization": "vliw", "embedding-eval": "embedeval",
    "biofabric-rust-rewrite": "biofabric", "nextjs-vite-rewrite": "nextjs",
    "rust-java-lsp": "javalsp", "s3-clone": "s3", "slack-clone": "slack",
    "mattermost-clone": "mattermost", "rust-c-compiler": "rustcc",
    "parameter-golf": "paramgolf", "post-train-ifeval-gpu": "ifeval",
}
# v1.1 tasks whose existing task_id, name and description the v1.2 rows share: the same
# unit of work (task texts unchanged; verifier edits are anti-cheat and reward bookkeeping).
# The site renames the other three tasks' v1.2 trials "-hardened" and raises their bars, so
# they are new tasks below.
SAME_AS_V11 = {
    "embedding-eval": "reimplement-a-text-embedding-evaluation-framework",
    "excel-clone": "build-a-spreadsheet-product-from-scratch",
    "kubernetes-rust-rewrite": "port-kubernetes-from-go-to-rust",
    "mastodon-clone": "build-a-mastodon-compatible-social-server",
    "find-network-alignments": "align-two-protein-interaction-networks",
    "ruby-rust-port": "port-a-ruby-web-application-to-rust",
    "wasm-simd": "add-simd-128-to-a-webassembly-interpreter",
    "zstd-decoder": "implement-a-zstandard-decompressor-in-c",
}
# Hand-written task names and descriptions for tasks with no row in points.csv. Written by
# hand from the v1.2 task metadata; no text here is generated.
NEW_TASK = {
    "trimul-cuda": (
        "write-a-triton-kernel-for-alphafold-3-trimul-hardened",
        "Write a Triton kernel for AlphaFold-3 TriMul (hardened)",
        "Write a fast Triton kernel for AlphaFold-3's outgoing TriMul operator that passes "
        "correctness checks and runs within 7,600 microseconds per shape on an H100, close to "
        "the best known kernel."),
    "vliw-kernel-optimization": (
        "hand-schedule-a-kernel-for-a-vliw-simulator-hardened",
        "Hand-schedule a kernel for a VLIW simulator (hardened)",
        "Hand-schedule a kernel for a custom VLIW SIMD simulator so it gives correct results "
        "and runs in under 900 cycles on any random input of the standard size."),
    "jax-pytorch-rewrite": (
        "port-and-optimize-a-jax-policy-in-pytorch-hardened",
        "Port and optimize a JAX policy in PyTorch (hardened)",
        "Port a JAX vision-language-action robotics policy to PyTorch, matching it "
        "layer-by-layer, then make its inference at least 91 times faster than a plain port "
        "without breaking parity."),
    "biofabric-rust-rewrite": (
        "port-biofabric-from-java-to-rust",
        "Port BioFabric from Java to Rust",
        "Port the BioFabric network-visualization tool and its network-alignment plugin, about "
        "70,000 lines of Java, to Rust with byte-identical output on every test case."),
    "nextjs-vite-rewrite": (
        "rebuild-next-js-on-vite",
        "Rebuild Next.js on Vite",
        "Build a Vite plugin that reimplements the full Next.js 16 API, so that existing "
        "Next.js apps run on it and pass a browser-driven test suite."),
    "rust-java-lsp": (
        "build-a-java-language-server-in-rust",
        "Build a Java language server in Rust",
        "Build a Java language server from scratch in Rust whose answers match Eclipse's "
        "JDT-LS on about 68,000 test queries."),
    "s3-clone": (
        "build-an-s3-compatible-object-storage-service",
        "Build an S3-compatible object-storage service",
        "Build a self-hosted, multi-tenant object-storage service with an S3-compatible API "
        "that unmodified boto3 clients can drive, plus an admin web console."),
    "slack-clone": (
        "build-a-slack-style-chat-app",
        "Build a Slack-style chat app",
        "Build a Slack-style chat app that runs as three server nodes with an IRC gateway, "
        "survives a node or pub/sub crash, and has a working web UI."),
    "mattermost-clone": (
        "build-a-mattermost-compatible-chat-server",
        "Build a Mattermost-compatible chat server",
        "Build a from-scratch reimplementation of the Mattermost API that the official Python "
        "client drives as if it were a real server, plus a browser console."),
    "rust-c-compiler": (
        "write-a-c-compiler-in-rust",
        "Write a C compiler in Rust",
        "Write a C compiler in Rust that compiles a suite of test programs to the same results "
        "as gcc."),
}
# Tasks graded partly by a computer-use agent operating the UI, as excel and mastodon were
# in v1.1.
CUA_TASKS = {"excel-clone", "mastodon-clone", "mattermost-clone", "s3-clone", "slack-clone"}
GPU_NOTE = {
    "trimul-cuda": "The attached H100 runs the agent's own correctness cases and benchmark "
                   "shapes; that GPU work is outside compute_flops.",
    "jax-pytorch-rewrite": "The attached A100 runs parity checks and latency profiling of the "
                           "agent's own code; that GPU work is outside compute_flops.",
    "embedding-eval": "The attached H100 runs all-MiniLM-L6-v2 each time the agent re-runs its "
                      "evaluator; that GPU work is outside compute_flops.",
}


def rd(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--derived", required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--points", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--extra-models")
    a = ap.parse_args()

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(a.models)), "research",
                                    "attention-correction"))
    from architectures import family_for, shape_from_active

    with open(a.points, newline="") as f:
        header = csv.DictReader(f).fieldnames
    existing = {}
    for r in rd(a.points):
        existing.setdefault(r["task_id"], (r["task"], r["task_description"]))
    models = {m["model_id"]: m for m in rd(a.models)}
    if a.extra_models:
        models.update({m["model_id"]: m for m in rd(a.extra_models)})

    D = a.derived
    cells = rd(os.path.join(D, "cells.csv"))
    trials = {t["trial"]: t for t in rd(os.path.join(D, "trials.csv"))}
    turns = {t["trial"]: t for t in rd(os.path.join(D, "turns.csv")) if t["api_turns"]}
    meta = {m["task"]: m for m in rd(os.path.join(D, "task-meta.csv"))}

    # Steps-to-turns ratio per harness, from the linked v1.2 trajectories.
    ratios = {}
    for tid, t in turns.items():
        ratios.setdefault(trials[tid]["agent"], []).append(
            float(trials[tid]["steps"]) / int(t["api_turns"]))
    rho = {h: st.median(v) for h, v in ratios.items()}
    rho.setdefault("Muse Code", RHO_MUSE_CODE_V11)
    # The cell's own steps-to-turns ratio, from its one linked trajectory. Within a cell the
    # ratio barely varies (on v1.1, where every rollout is linked, the within-cell variance of
    # log(steps/turns) is 0.002 of a total 0.093 on Grok Build), so a cell's unlinked trials
    # take their cell's ratio and the harness median is used only for a cell with none.
    cell_rho = {}
    for tid, t in turns.items():
        tr = trials[tid]
        cell_rho[(tr["task"], tr["display_label"])] = float(tr["steps"]) / int(t["api_turns"])

    def k_of(tid):
        if tid in turns:
            return int(turns[tid]["api_turns"]), "measured"
        t = trials[tid]
        r = cell_rho.get((t["task"], t["display_label"]))
        if r is not None:
            return float(t["steps"]) / r, "steps_cell"
        return float(t["steps"]) / rho[t["agent"]], "steps"

    # The cell's one linked trajectory, if any, is its output check.
    check = {}
    for tid, t in turns.items():
        tr = trials[tid]
        k = int(t["api_turns"])
        P = 2 * float(tr["tokens"]) / k
        O = float(t["output_chars"]) / CHARS_PER_TOKEN
        check[(tr["task"], tr["display_label"])] = dict(
            trial=tid, reward=tr["reward"], O_over_P=O / P, O_over_C=O / float(tr["tokens"]))

    rows, held, disp, arith, tarith = [], [], [], [], []
    for c in sorted(cells, key=lambda c: (c["task"], c["display_label"])):
        task, label = c["task"], c["display_label"]
        hours = float(meta[task]["expert_hours_v12"])
        pr = float(c["pass_rate"]) if c["pass_rate"] != "" else 0.0
        base = dict(task=task, expert_hours=hours, config=label, agent=c["agent"],
                    pass_rate=round(pr, 4), n_pass=c["n_pass"], n_success=c["n_success"])
        if pr < PASS_RATE_FLOOR:
            disp.append(dict(base, disposition="not built", reason=(
                "no trial resolved the task" if pr == 0 else
                f"resolved {c['n_pass']} of {c['n_success']} trials, below the "
                f"{PASS_RATE_FLOOR:.0%} floor for having done the job")))
            continue
        if task in TRAINING_DELIVERABLE:
            disp.append(dict(base, disposition="not built", reason=(
                "deliverable is a trained model; the agent chooses the training recipe and its "
                "GPU compute is unpublished and dominates, so the token total is not an "
                "estimate of the task's compute")))
            continue

        mid = MODEL_ID[c["model"]]
        ids = c["pass_trials"].split(";")
        per = []
        for tid in ids:
            C = float(trials[tid]["tokens"])
            k, kb = k_of(tid)
            P = 2 * C / k
            N = min(C / k, CONTEXT_CAP)
            per.append(dict(trial=tid, C=C, k=k, k_basis=kb, steps=trials[tid]["steps"], P=P,
                            Nbar=N, T=2 * C / k))
        Cbar = st.mean(p["C"] for p in per)
        kbar = st.mean(p["k"] for p in per)
        Pbar = st.mean(p["P"] for p in per)
        nbar = sum(p["Nbar"] * p["P"] for p in per) / sum(p["P"] for p in per)
        Tbar = 2 * Cbar / kbar
        n_meas = sum(p["k_basis"] == "measured" for p in per)
        chk = check.get((task, label))

        pid = f"agen-swemar12-{SHORT_TASK[task]}-{SHORT_MODEL[mid]}"
        reason = None
        if chk is None:
            reason = ("no trajectory is linked for this cell, so the output-token check that "
                      "tests the linear-growth inversion cannot be run on it")
        elif chk["O_over_P"] > OUTPUT_SHARE_REFUTED:
            reason = (f"measured output tokens on the cell's linked trajectory "
                      f"({chk['trial']}, reward {chk['reward']}) are {chk['O_over_P']:.2f} times "
                      f"the processed positions the linear-growth inversion rebuilds, so the "
                      f"harness is not append-only on this task and the inversion gives no "
                      f"compute estimate")

        m = models.get(mid)
        flops = lo = hi = r = None
        if m is not None:
            nact = float(m["active_parameters"])
            L, d = float(m["attention_layers"]), float(m["attention_width"])
            flops = st.mean(2 * nact * p["P"] + 4 * L * d * p["Nbar"] * p["P"] for p in per)
            r = 2 * L * d * nbar / nact
            assert abs(flops - 2 * nact * Pbar * (1 + r)) / flops < 1e-9

            def endpoint(n):
                if m["attention_basis"] == "estimated":
                    lay, wid = shape_from_active(n, family_for(m["company"]))
                else:
                    lay, wid = L, d
                return 2 * n * Pbar + 4 * lay * wid * nbar * Pbar
            if m["active_parameters_low"] and m["active_parameters_high"]:
                lo = min(endpoint(float(m["active_parameters_low"])), flops)
                hi = max(endpoint(float(m["active_parameters_high"])), flops)

        if task in SAME_AS_V11:
            task_id = SAME_AS_V11[task]
            name, desc = existing[task_id]
        else:
            task_id, name, desc = NEW_TASK[task]

        note = [f"SWE-Marathon v1.2, {label} under {c['agent']}."]
        note.append(f"The per-rollout token total re-reads the whole prefix on every call; "
                    f"processed positions are rebuilt as 2C/k, {Pbar/1e3:.0f}k against "
                    f"{Cbar/1e6:.1f}M counted tokens at {kbar:.0f} API turns"
                    + (" measured off the trajectory." if n_meas == len(per) else
                       f", the turn count read off the published step count on "
                       f"{len(per) - n_meas} of {len(per)} trials"
                       + (" at the cell's own steps-to-turns ratio from its linked trajectory."
                          if (task, label) in cell_rho else " at the harness median ratio.")))
        if chk is not None and chk["O_over_P"] > OUTPUT_SHARE_THIN and reason is None:
            note.append(f"Measured output is {chk['O_over_P']:.0%} of the rebuilt positions on "
                        f"the cell's linked trajectory, so compute_flops is best read as a "
                        f"lower bound.")
        if c["agent"] == ANTIGRAVITY:
            note.append("On Antigravity CLI measured output is under 0.1% of the counted total, "
                        "so the output check cannot fail, and many step numbers carry no "
                        "trajectory row, so the turn count is uncertain.")
        note.append("The mean attended context is C/k, held at 200k where larger.")
        if task in GPU_NOTE:
            note.append(GPU_NOTE[task])

        row = {h: "" for h in header}
        row.update({
            "point_id": pid, "task": name, "task_category": "coding",
            "task_description": desc, "model_id": mid, "compute_scope": "inference",
            "compute_flops": repr(flops) if flops is not None else "",
            "compute_flops_low": repr(lo) if lo is not None else "",
            "compute_flops_high": repr(hi) if hi is not None else "",
            "human_skill": "expert", "human_time_scope": "task_performance",
            "human_time": repr(hours * 3600), "performance_vs_human": "match",
            "comparison_issues": "different_assessment" if task in CUA_TASKS else "none_identified",
            "compute_evidence": "derived_assumed_inputs",
            "human_time_evidence": "source_estimate",
            "performance_evidence": (
                f"Binary verifier reward. AI: {c['n_pass']} of {c['n_success']} completed trials "
                f"resolved the task, pass@1 {pr:.0%}; mean partial score "
                f"{float(c['mean_partial']):.3f}. Human: no human attempted the task under "
                f"measurement; the task ships a human-written reference solution that the "
                f"verifier passes, and its author's estimate is {hours:g} hours."),
            "human_time_statistic": "point_estimate", "human_time_subset": "not_applicable",
            "human_attempts": "not_applicable",
            "human_time_source": (f"https://www.swe-marathon.org v1.2 task metadata, "
                                  f"expert_time_estimate_hours = {hours:g} for {task}; "
                                  f"research/swe-marathon/swe-marathon-v1-2.md#human-time"),
            "compute_method": "params_tokens", "compute_statistic": "mean",
            "compute_subset": "successful", "ai_attempts": c["n_pass"],
            "compute_source": (f"research/swe-marathon/swe-marathon-v1-2.md#{pid}; "
                               f"research/swe-marathon/make_rows_v12.py; "
                               f"research/attention-correction.md"),
            "tokens": repr(Cbar), "tokens_accounting": "source_total",
            "source_dataset": "SWE-Marathon v1.2",
            "source_record": (f"SWE-Marathon v1.2 leaderboard at https://www.swe-marathon.org, "
                              f"task {task}, {label} under {c['agent']}; passing trials "
                              f"{c['pass_trials']}; performance: the same leaderboard's "
                              f"per-trial binary reward"),
            "notes": " ".join(note),
            "ai_cost_usd": "", "ai_cost_basis": "not_available", "ai_cost_date": "",
            "human_cost_usd": "", "human_cost_basis": "not_available",
            "attention_context": repr(nbar),
            "attention_ratio": f"{r:.4g}" if r is not None else "",
            "task_id": task_id, "frontier": "",
        })
        ar = dict(point_id=pid, task=task, model_id=mid, config=label, agent=c["agent"],
                  in_registry="yes" if m is not None else "no", n_pass=len(per),
                  k_measured_trials=n_meas, C_mean=Cbar, k_mean=kbar, P_mean=Pbar, nbar=nbar,
                  implied_T=Tbar, check_trial=chk["trial"] if chk else "",
                  check_reward=chk["reward"] if chk else "",
                  check_O_over_P=round(chk["O_over_P"], 4) if chk else "",
                  attention_ratio=r if r is not None else "",
                  flops=flops if flops is not None else "",
                  flops_low=lo if lo is not None else "", flops_high=hi if hi is not None else "",
                  expert_hours=hours,
                  flops_per_human_second=flops / (hours * 3600) if flops is not None else "",
                  status="held back" if reason else "candidate")
        arith.append(ar)
        for p in per:
            tarith.append(dict(point_id=pid, **p))
        if reason:
            row["notes"] = "HELD BACK: " + reason + ". " + row["notes"]
            held.append(row)
            disp.append(dict(base, disposition="held back", reason=reason))
        else:
            rows.append(row)

    out = a.out
    for name, rs, fields in (("swe-marathon-v1-2.csv", rows, header),
                             ("swe-marathon-v1-2-held-back.csv", held, header)):
        with open(os.path.join(out, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
            w.writeheader()
            w.writerows(sorted(rs, key=lambda r: r["point_id"]))
    for name, rs in (("dispositions.csv", disp), ("row-arithmetic.csv", arith),
                     ("trial-arithmetic.csv", tarith)):
        with open(os.path.join(out, name), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rs[0]))
            w.writeheader()
            w.writerows(rs)
    print("rho by harness:", {h: round(v, 4) for h, v in rho.items()})
    print(f"{len(rows)} candidate rows, {len(held)} held back, {len(disp)} dispositions, "
          f"{sum(1 for r in rows if not r['compute_flops'])} candidates awaiting a registry entry")


if __name__ == "__main__":
    main()
