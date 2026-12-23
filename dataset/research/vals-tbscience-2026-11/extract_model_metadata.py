#!/usr/bin/env python3
"""Transcribe Vals AI's model metadata (label, company, release date, open
weights flag and list price per million tokens) for the models these rows use.

Reads the site's model table, /_astro/constants.Cbeji6oy.js, saved locally, by
regular expression; the file is data and is never executed. Writes
vals-model-metadata.csv into --out.

cache_read is the listed read price; where the table lists none, it is input x
read_discount, the multiple the table states.

Usage: extract_model_metadata.py --constants constants.js --out DIR
Dependencies: Python 3.9+ standard library.
"""
import argparse
import csv
import os
import re

MODELS = """alibaba/qwen3.8-max anthropic/claude-fable-5 anthropic/claude-fable-5-1
anthropic/claude-fable-5-2 anthropic/claude-opus-4-8 anthropic/claude-opus-5
anthropic/claude-opus-5-5 anthropic/claude-sonnet-5 anthropic/claude-sonnet-5-5
deepseek/deepseek-v4-flash-0731 deepseek/deepseek-v4-pro-0813 fireworks/ember-1
google/cobalt-c-high-1p00 google/gemini-3.1-pro-preview google/gemini-3.5-flash
google/gemini-3.6-flash google/gemini-3.7-flash google/gemini-3.8-flash
google/gemini-4-argon grok/grok-4.6 grok/grok-4.7 kimi/kimi-k3
meta/muse_spark_1_3 meta/muse-wonder meta/muse-wonder-full openai/gpt-5.6-luna
openai/gpt-5.6-sol openai/gpt-5.6-terra openai/gpt-6-astra openai/gpt-6-luna
openai/gpt-6-sol openai/gpt-6.1-sol openai/gpt-6.2-astra openai/gpt-6.2-sol
reflection/Beam-1.0 stepfun/step-5-preview xiaomi/mimo-v2.6-flash
xiaomi/mimo-v2.6-pro zai/glm-5.3-flash""".split()


def grab(rec, pat):
    m = re.search(pat, rec)
    return m.group(1) if m else ""


def num(x):
    return "" if x in ("", "null", None) else float(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--constants", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    s = open(a.constants, encoding="utf-8").read()
    rows = []
    for k in MODELS:
        i = s.find('"%s":{' % k)
        if i < 0:
            raise SystemExit("model not in table: " + k)
        j = s.find("type:`model`}", i)
        rec = s[i:j]
        c = re.search(r"costs_per_million_token:\{input:([^,]*),output:([^,]*),"
                      r"cache:\{read:([^,]*),write:([^,]*),read_discount:([^,]*),"
                      r"write_markup:([^,}]*)", rec)
        p_in = p_out = p_read = ""
        if c:
            p_in, p_out = num(c.group(1)), num(c.group(2))
            p_read = num(c.group(3))
            if p_read == "" and p_in != "":
                p_read = p_in * float(c.group(5))
        rows.append(dict(vals_model=k, label=grab(rec, r"label:`([^`]*)`"),
                         company=grab(rec, r"company:`([^`]*)`"),
                         release_date=grab(rec, r"release_date:`([^`]*)`"),
                         open_weights=grab(rec, r"open_source:(!0|!1)") == "!0",
                         vals_slug=grab(rec, r"slug:`([^`]*)`"),
                         list_input=p_in, list_cache_read=p_read, list_output=p_out))
    with open(os.path.join(a.out, "vals-model-metadata.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\r\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "models")


if __name__ == "__main__":
    main()
