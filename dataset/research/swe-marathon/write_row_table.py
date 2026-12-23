"""Append the per-row anchors and arithmetic table to the research note.

Reads row-arithmetic.csv (from make_rows_v12.py) and rewrites everything below the line
'The table below repeats the arithmetic' in the note with one anchor per candidate
point_id and a table of its arithmetic, longest task first.

Usage   python3 write_row_table.py <row-arithmetic.csv> <note.md>
Stdlib only.
"""
import csv, sys

MARK = "The table below repeats the arithmetic for each row, longest task first.\n"


def main(arith, note):
    rows = [r for r in csv.DictReader(open(arith, newline="")) if r["status"] == "candidate"]
    rows.sort(key=lambda r: (-float(r["expert_hours"]), r["task"], r["point_id"]))
    s = open(note).read()
    s = s[:s.index(MARK) + len(MARK)]
    out = ["\n"]
    out += [f'<a id="{r["point_id"]}"></a>\n' for r in sorted(rows, key=lambda r: r["point_id"])]
    out.append("\n| point_id | Task | Expert h | Model | C (M) | k | P (k) | Nbar (k) | r | "
               "Check O/P | FLOPs | FLOPs per human-second |\n")
    out.append("|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
    f = lambda x, fmt: (fmt % float(x)) if x not in ("", None) else "—"
    for r in rows:
        out.append(
            f"| `{r['point_id']}` | {r['task']} | {float(r['expert_hours']):g} | {r['model_id']} | "
            f"{float(r['C_mean'])/1e6:.1f} | {float(r['k_mean']):.0f} | "
            f"{float(r['P_mean'])/1e3:.0f} | {float(r['nbar'])/1e3:.0f} | "
            f"{f(r['attention_ratio'], '%.2f')} | {f(r['check_O_over_P'], '%.2f')} | "
            f"{f(r['flops'], '%.2e')} | {f(r['flops_per_human_second'], '%.2e')} |\n")
    open(note, "w").write(s + "".join(out))
    print(f"{len(rows)} rows written")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
