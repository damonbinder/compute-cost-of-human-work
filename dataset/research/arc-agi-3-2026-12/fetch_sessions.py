#!/usr/bin/env python3
"""Fetch ARC Prize session metadata for a list of replay session GUIDs, resumably.

Copy of research/arc-agi-3/fetch_sessions.py changed only to keep each
`/api/sessions/<guid>` payload in <cache-dir>/<guid>.json as it arrives, so an
interrupted fetch resumes, with at most two requests in flight. The flattened
per-run CSV has the original's columns.

Usage:
    python3 fetch_sessions.py <cells.csv> <cache-dir> <out-runs.csv>

Dependencies: Python 3.9+ standard library only. Network access to arcprize.org.
"""
import concurrent.futures as cf
import csv
import json
import sys
import time
import urllib.request
from pathlib import Path

API = 'https://arcprize.org/api/sessions/{}'
UA = 'Mozilla/5.0 (compatible; research-archive)'


def fetch(guid, cache, tries=5):
    p = cache / f'{guid}.json'
    if p.exists():
        return json.loads(p.read_text())
    for attempt in range(tries):
        try:
            req = urllib.request.Request(API.format(guid), headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            p.write_text(json.dumps(data))
            return data
        except Exception:  # noqa: BLE001 - retry any transport error
            if attempt == tries - 1:
                raise
            time.sleep(3 * (attempt + 1))


def main(cells_csv, cache_dir, out_csv):
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    cells = list(csv.DictReader(open(cells_csv, newline='', encoding='utf-8')))
    guids = list(dict.fromkeys(r['session_guid'] for r in cells))
    payloads = {}
    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        for i, (g, d) in enumerate(zip(guids, ex.map(lambda g: fetch(g, cache), guids)), 1):
            payloads[g] = d
            if i % 25 == 0:
                print(f'{i}/{len(guids)}', file=sys.stderr, flush=True)
    index = {row['session_guid']: row for row in cells}
    out = []
    for guid, payload in payloads.items():
        cell = index[guid]
        for env in payload.get('environments', []):
            for run in env.get('runs', []):
                out.append({
                    'session_guid': guid, 'harness': cell['harness'], 'effort': cell['effort'],
                    'environment': cell['environment'], 'page_rhae_pct': cell['rhae_pct'],
                    'config': payload.get('config'), 'model': payload.get('model'),
                    'game_id': run.get('id'), 'api_score': run.get('score'),
                    'levels_completed': run.get('levels_completed'),
                    'level_count': env.get('level_count'), 'actions': run.get('actions'),
                    'resets': run.get('resets'), 'state': run.get('state'),
                    'level_scores': json.dumps(run.get('level_scores')),
                    'level_actions': json.dumps(run.get('level_actions')),
                    'level_baseline_actions': json.dumps(run.get('level_baseline_actions')),
                    'open_at': payload.get('open_at'), 'last_update': payload.get('last_update'),
                })
    with open(out_csv, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print(f'{len(payloads)} sessions, {len(out)} runs -> {out_csv}')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
