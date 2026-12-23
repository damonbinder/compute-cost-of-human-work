#!/usr/bin/env python3
"""Parse the ARC Prize per-model results page into the public-demo cell index.

Copy of research/arc-agi-3/parse_results_page.py rewritten for the December 2026
pages. Those pages render only the first five environments of each ARC-AGI-3
table as HTML; the full 25-environment table sits in the page's embedded React
Server Components payload as the model group's `variants` list (one entry per
harness configuration, in column order) and `tasks.v3`, a list of
{"name": <environment>, "scores": [...], "replays": [...]} whose arrays follow
the `variants` order. Scores there are fractions; this writes them as percent,
as the original parser did. Variant ids beginning "provider-adapter-" are the
Provider Adapter harness.

Usage:
    python3 parse_results_page.py <results-page.html> <out.csv>

Output columns are those of the original parser.
Dependencies: Python 3.9+ standard library only.
"""
import csv
import json
import re
import sys


def decode_at(text, key):
    i = text.find(key)
    if i < 0:
        raise SystemExit(f'{key} not found')
    obj, _ = json.JSONDecoder().raw_decode(text, i + len(key))
    return obj, i


def main(src: str, dst: str) -> None:
    raw = open(src, encoding='utf-8', errors='replace').read()
    text = raw.replace('\\"', '"').replace('\\\\', '\\')
    gi = text.find('"featuredVariantId"')
    if gi < 0:
        raise SystemExit('model group payload not found')
    tasks, ti = decode_at(text[gi:], '"tasks":')
    variants, _ = decode_at(text[gi:], '"variants":')
    display = re.findall(r'"group":\{"id":"[^"]+","name":"([^"]+)"', text[:gi])
    model = display[-1] if display else ''
    rows = []
    for env in tasks.get('v3', []):
        for k, (score, replay) in enumerate(zip(env['scores'], env['replays'])):
            if replay is None or score is None:
                continue
            vid = variants[k]['id']
            adapter = vid.startswith('provider-adapter-')
            rows.append({
                'harness': 'provider_adapter' if adapter else 'standard',
                'environment': env['name'],
                'effort': vid[len('provider-adapter-'):] if adapter else vid,
                'model_display': model,
                'rhae_pct': round(100 * float(score), 4),
                'session_guid': replay.rsplit('/', 1)[-1],
            })
    if not rows:
        raise SystemExit('no cells parsed')
    with open(dst, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f'{len(rows)} cells -> {dst}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
