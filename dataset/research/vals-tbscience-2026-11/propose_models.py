#!/usr/bin/env python3
"""Proposed model-registry rows for the models the 2026-11 Vals boards bring in.

Method, per research/model-priors/pricing-crosscheck.md#within-lab-ratios-at-one-date:
a closed model with no disclosure takes its size from a same-lab anchor already
in dataset/models.csv, scaled by the ratio of the two models' blended list
prices on one price sheet (7:2:1 cache-read : input : output, the Artificial
Analysis blend the cross-check uses). The face-value ratio is the central; the
square-root and 1.5-power readings and the anchor's own range carried at face
value give the range. The anchor is the same tier of the same lab where one
exists (Opus on Opus, Sol on Sol), otherwise the lab's current Pro-tier record.
Both prices come from one sheet, Vals AI's model table
(vals-model-metadata.csv), so they share a date.

Open-weight models whose lab states the active count take it as reported.
The attention shape is always the estimated rule of
research/attention-correction.md#model-architectures, through
research/attention-correction/architectures.py.

Usage: propose_models.py --models dataset/models.csv --meta vals-model-metadata.csv --out FILE
Dependencies: Python 3.9+ standard library.
"""
import argparse
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "attention-correction"))
from architectures import family_for, shape_from_active  # noqa: E402

FIELDS = ["model_id", "model", "company", "model_release_date",
          "model_release_source", "flops_per_token", "flops_per_token_method",
          "active_parameters", "active_parameters_basis", "active_parameters_low",
          "active_parameters_high", "encoder_parameters", "encoder_parameters_basis",
          "decoder_parameters", "decoder_parameters_basis", "parameter_source",
          "notes", "attention_layers", "attention_width", "attention_basis"]

VALS = "https://www.vals.ai/models/%s (Vals AI model table, release_date)"
NOTE = "research/vals-tbscience-2026-11/vals-tbscience-2026-11.md#model-records"
ARCH = "research/attention-correction.md#model-architectures"

# model_id, Vals key, display name, company (registry spelling), anchor model_id, anchor Vals key
PRICE_RATIO = [
    ("claude-opus-5-5", "anthropic/claude-opus-5-5", "Claude Opus 5.5", "Anthropic", "claude-opus-5", "anthropic/claude-opus-5"),
    ("claude-sonnet-5-5", "anthropic/claude-sonnet-5-5", "Claude Sonnet 5.5", "Anthropic", "claude-sonnet-5", "anthropic/claude-sonnet-5"),
    ("claude-fable-5-2", "anthropic/claude-fable-5-2", "Claude Fable 5.2", "Anthropic", "claude-fable-5-1", "anthropic/claude-fable-5-1"),
    ("gpt-6-sol", "openai/gpt-6-sol", "GPT-6 Sol", "OpenAI", "gpt-5-6-sol", "openai/gpt-5.6-sol"),
    ("gpt-6-1-sol", "openai/gpt-6.1-sol", "GPT-6.1 Sol", "OpenAI", "gpt-5-6-sol", "openai/gpt-5.6-sol"),
    ("gpt-6-2-sol", "openai/gpt-6.2-sol", "GPT-6.2 Sol", "OpenAI", "gpt-5-6-sol", "openai/gpt-5.6-sol"),
    ("gpt-6-luna", "openai/gpt-6-luna", "GPT-6 Luna", "OpenAI", "gpt-5-6-luna", "openai/gpt-5.6-luna"),
    ("gpt-6-2-astra", "openai/gpt-6.2-astra", "GPT-6.2 Astra", "OpenAI", "gpt-6-astra", "openai/gpt-6-astra"),
    ("gemini-4-argon", "google/gemini-4-argon", "Gemini 4 Argon", "Google DeepMind", "gemini-3.1-pro-preview", "google/gemini-3.1-pro-preview"),
    ("gemini-4-neon", "google/cobalt-c-high-1p00", "Gemini 4 Neon", "Google DeepMind", "gemini-3.1-pro-preview", "google/gemini-3.1-pro-preview"),
    ("gemini-3-6-flash", "google/gemini-3.6-flash", "Gemini 3.6 Flash", "Google DeepMind", "gemini-3-8-flash", "google/gemini-3.8-flash"),
    ("grok-4-7", "grok/grok-4.7", "Grok 4.7", "xAI", "grok-4-6", "grok/grok-4.6"),
    ("muse-wonder", "meta/muse-wonder", "Muse Wonder", "Meta", "muse-spark-1-3", "meta/muse_spark_1_3"),
    ("muse-wonder-full", "meta/muse-wonder-full", "Muse Wonder Full", "Meta", "muse-spark-1-3", "meta/muse_spark_1_3"),
]

# Open-weight models with a lab-stated active count. (model_id, Vals key, name,
# company, active, total, source, release date override and its source)
REPORTED = [
    ("step-5-preview", "stepfun/step-5-preview", "Step 5 Preview", "StepFun", 27e9, "600B",
     "https://github.com/stepfun-ai/Step-5-Preview (README: 600B total, 27B active)",
     "2026-09-20", "https://www.marktechpost.com/2026/09/20/stepfun-launches-step-5-preview/ (API launch 2026-09-20)"),
    ("mimo-v2-6-pro", "xiaomi/mimo-v2.6-pro", "MiMo V2.6 Pro", "Xiaomi", 42e9, "1.02T",
     "https://www.deeplearning.ai/the-batch/an-unexpected-open-weights-leader (1.02T total, 42B active)", None, None),
    ("mimo-v2-6-flash", "xiaomi/mimo-v2.6-flash", "MiMo V2.6 Flash", "Xiaomi", 15e9, "309B",
     "https://www.deeplearning.ai/the-batch/an-unexpected-open-weights-leader (309B total, 15B active)", None, None),
    ("beam-1-0", "reflection/Beam-1.0", "Beam 1.0", "Reflection", 23e9, "501B",
     "https://www.vktr.com/ai-platforms/reflection-ai-unveils-beam-a-501b-open-weight-model/ (501B total, 23B active)", None, None),
]


def blend(m):
    return 0.7 * float(m["list_cache_read"]) + 0.2 * float(m["list_input"]) + 0.1 * float(m["list_output"])


def shape(active, company):
    return shape_from_active(active, family_for(company))


def row(mid, name, company, date, date_src, active, basis, lo, hi, psrc, notes):
    L, W = shape(active, company)
    return dict(model_id=mid, model=name, company=company, model_release_date=date,
                model_release_source=date_src, flops_per_token=repr(2 * active),
                flops_per_token_method="two_active_parameters",
                active_parameters=repr(active), active_parameters_basis=basis,
                active_parameters_low=repr(lo) if lo else "",
                active_parameters_high=repr(hi) if hi else "",
                encoder_parameters="not_applicable", encoder_parameters_basis="not_applicable",
                decoder_parameters="not_applicable", decoder_parameters_basis="not_applicable",
                parameter_source=psrc, notes=notes, attention_layers=str(L),
                attention_width=str(W), attention_basis="estimated")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True)
    ap.add_argument("--meta", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    reg = {r["model_id"]: r for r in csv.DictReader(open(a.models, newline=""))}
    meta = {r["vals_model"]: r for r in csv.DictReader(open(a.meta, newline=""))}
    out, log = [], []
    for mid, key, name, company, anc, akey in PRICE_RATIO:
        A = float(reg[anc]["active_parameters"])
        Alo, Ahi = float(reg[anc]["active_parameters_low"]), float(reg[anc]["active_parameters_high"])
        r = blend(meta[key]) / blend(meta[akey])
        face, sq, p15 = A * r, A * r ** 0.5, A * r ** 1.5
        central = float("%.2g" % face)
        lo = float("%.2g" % min(Alo * r, sq, p15))
        hi = float("%.2g" % max(Ahi * r, sq, p15))
        m = meta[key]
        notes = ("PROPOSED. %.3gB active is a within-lab price-ratio transfer from %s (%.0fB): "
                 "blended list price %.4g against %.4g USD per million on Vals AI's model table, "
                 "ratio %.3f; square-root and 1.5-power readings %.3gB and %.3gB. Range carries "
                 "the anchor's %.0f-%.0fB at face value. No architecture disclosed. Grade C."
                 % (central / 1e9, anc, A / 1e9, blend(m), blend(meta[akey]), r, sq / 1e9,
                    p15 / 1e9, Alo / 1e9, Ahi / 1e9))
        if mid == "gemini-4-neon":
            notes += (" Vals runs it under the key google/cobalt-c-high-1p00, which its model "
                      "table maps to the gemini-4-neon slug.")
        if mid == "muse-wonder-full":
            notes += (" Vals lists Wonder and Wonder Full as separate models at identical prices; "
                      "whether they share weights is not stated, so they keep separate records.")
        if mid in ("gemini-4-argon", "gemini-4-neon"):
            notes += (" The anchor is the current Pro-tier record because the Gemini 4 tier names "
                      "map to no earlier tier.")
        out.append(row(mid, name, company, m["release_date"], VALS % m["vals_slug"], central,
                       "estimated", lo, hi,
                       "research/model-priors/pricing-crosscheck.md; %s; %s" % (NOTE, ARCH), notes))
        log.append((mid, anc, r, face, sq, p15, central, lo, hi))
    for mid, key, name, company, act, tot, src, d, dsrc in REPORTED:
        m = meta[key]
        out.append(row(mid, name, company, d or m["release_date"], dsrc or VALS % m["vals_slug"],
                       act, "reported", None, None, "%s; %s" % (src, ARCH),
                       "PROPOSED. %.0fB active of %s total, open weights, stated by the lab; "
                       "the attention shape is not read from a configuration and takes the "
                       "estimated rule." % (act / 1e9, tot)))
    # DeepSeek V4 Flash 0731: the priors report's table records DeepSeek-V4-Flash
    # at 284B total over 13B active, Epoch confidence Likely; that is the central.
    pro, fl = meta["deepseek/deepseek-v4-pro-0813"], meta["deepseek/deepseek-v4-flash-0731"]
    r = blend(fl) / blend(pro)
    A = float(reg["deepseek-v4-pro-0813"]["active_parameters"])
    lo, hi = min(13e9, A * r ** 1.5), max(13e9, A * r ** 0.5)
    out.append(row("deepseek-v4-flash-0731", "DeepSeek V4 Flash 0731", "DeepSeek",
                   fl["release_date"], VALS % fl["vals_slug"], 13e9, "estimated",
                   float("%.2g" % lo), float("%.2g" % hi),
                   "research/model-priors/google-xai-others.md; %s; %s" % (NOTE, ARCH),
                   "PROPOSED. 13B active of 284B total is the priors report's DeepSeek-V4-Flash "
                   "entry, Epoch confidence Likely, so estimated; the 0731 revision is not "
                   "separately recorded. Range from the price ratio to the reported 49B "
                   "deepseek-v4-pro-0813, %.3f on the blended list price: %.3gB at 1.5 power, "
                   "%.3gB at square root." % (r, A * r ** 1.5 / 1e9, A * r ** 0.5 / 1e9)))
    log.append(("deepseek-v4-flash-0731", "deepseek-v4-pro-0813", r, A * r, A * r ** 0.5, A * r ** 1.5, 13e9, lo, hi))
    em = meta["fireworks/ember-1"]
    out.append(dict({k: "" for k in FIELDS}, model_id="fireworks-ember-1", model="Ember-1",
                    company="Fireworks", model_release_date=em["release_date"],
                    model_release_source=VALS % em["vals_slug"],
                    flops_per_token_method="two_active_parameters",
                    encoder_parameters="not_applicable", encoder_parameters_basis="not_applicable",
                    decoder_parameters="not_applicable", decoder_parameters_basis="not_applicable",
                    parameter_source=NOTE,
                    notes="PROPOSED, NO PRIOR. Fireworks discloses nothing and has no earlier model "
                          "in the registry to anchor a price ratio, so the dataset's method cannot "
                          "be applied; its rows carry no compute until that is settled."))
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\r\n")
        w.writeheader()
        w.writerows(out)
    for x in log:
        print("%-24s anchor %-24s ratio %.3f face %.3g sqrt %.3g p1.5 %.3g -> %.3g [%.3g, %.3g]" % x)


if __name__ == "__main__":
    main()
