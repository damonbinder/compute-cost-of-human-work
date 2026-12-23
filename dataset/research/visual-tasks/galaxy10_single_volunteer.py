"""Expected top-1 accuracy of one Galaxy Zoo volunteer against the Galaxy10 DECaLS key.

Each Galaxy Zoo volunteer answers a decision tree; the published vote counts at each
node are counts of volunteers who reached that node. The fraction of volunteers who
followed a whole path is therefore the product of the conditional vote fractions
along it (exact for the morphology path, no independence assumption). The merging
question is asked at the end of every path, so its joint distribution with the path
is not published; it is handled two ways (see below).

A volunteer's answer path is mapped to a Galaxy10 class as follows:
  2 round smooth        smooth, round
  3 in-between smooth   smooth, in-between
  4 cigar smooth        smooth, cigar-shaped
  8 edge-on, no bulge   featured, edge-on yes, bulge none
  9 edge-on, bulge      featured, edge-on yes, bulge rounded or boxy
  5 barred spiral       featured, edge-on no, bar (yes | strong | weak)
                        [strict variant: also spiral arms yes]
  6 unbarred tight      featured, edge-on no, bar no, spiral yes, winding tight
  7 unbarred loose      featured, edge-on no, bar no, spiral yes, winding loose
  1 merging             merging question answered "merger" (DR5) / "merger" or "both" (DR1/2)
  0 disturbed           merging question answered "major disturbance" (DR5) /
                        "tidal debris" (DR1/2)
For classes 2-9 the volunteer must also not flag a merger or disturbance. Two variants:
  'morph only'   : ignore the merging question for classes 2-9 (upper bound)
  'independent'  : multiply by the galaxy's fraction of 'none'/'neither' merging answers,
                   treating that answer as independent of the morphology path (lower-ish)
For classes 6 and 7, volunteers answering 'medium' winding have no Galaxy10 class:
  strict counts them wrong; lenient counts them right (bounds).

Usage: python -I galaxy10_single_volunteer.py <galaxy10_labels.csv> <gzd_1_and_2.parquet> <gzd_5.parquet>
"""
import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

lab_path, p12, p5 = sys.argv[1:4]
g10 = pd.read_csv(lab_path)


def unit(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.c_[np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)]


def frac(df, q, a):
    tot = df[f"{q}_total-votes"].to_numpy(float)
    cols = a if isinstance(a, list) else [a]
    num = sum(df[f"{q}_{c}"].to_numpy(float) for c in cols)
    with np.errstate(invalid="ignore", divide="ignore"):
        f = num / tot
    return np.where(tot > 0, f, 0.0)


def probs(df, dr5):
    """Return dict of per-galaxy probabilities that a random volunteer gives each class."""
    sm = frac(df, "smooth-or-featured", "smooth")
    fe = frac(df, "smooth-or-featured", "featured-or-disk")
    rnd = frac(df, "how-rounded", "round" if dr5 else "completely")
    inb = frac(df, "how-rounded", "in-between")
    cig = frac(df, "how-rounded", "cigar-shaped")
    eon = frac(df, "disk-edge-on", "yes")
    eoff = frac(df, "disk-edge-on", "no")
    bnone = frac(df, "edge-on-bulge", "none")
    bsome = frac(df, "edge-on-bulge", ["rounded", "boxy"])
    bar = frac(df, "bar", ["strong", "weak"] if dr5 else "yes")
    nobar = frac(df, "bar", "no")
    spi = frac(df, "has-spiral-arms", "yes")
    tight = frac(df, "spiral-winding", "tight")
    loose = frac(df, "spiral-winding", "loose")
    med = frac(df, "spiral-winding", "medium")
    if dr5:
        merger = frac(df, "merging", "merger")
        disturbed = frac(df, "merging", "major-disturbance")
        none = frac(df, "merging", "none")
    else:
        merger = frac(df, "merging", ["merger", "both"])
        disturbed = frac(df, "merging", "tidal-debris")
        none = frac(df, "merging", "neither")
    # NB: in DR1/2 the bar question precedes has-spiral-arms as in DR5 (both after edge-on no)
    morph = {
        2: sm * rnd, 3: sm * inb, 4: sm * cig,
        8: fe * eon * bnone, 9: fe * eon * bsome,
        5: fe * eoff * bar,
        "5strict": fe * eoff * bar * spi,
        6: fe * eoff * nobar * spi * tight,
        "6len": fe * eoff * nobar * spi * (tight + med),
        7: fe * eoff * nobar * spi * loose,
        "7len": fe * eoff * nobar * spi * (loose + med),
    }
    return morph, merger, disturbed, none


cats = []
for path, dr5 in [(p5, True), (p12, False)]:
    df = pd.read_parquet(path)
    df = df[df["smooth-or-featured_total-votes"] > 0].reset_index(drop=True)
    tree = cKDTree(unit(df.ra.values, df.dec.values))
    d, i = tree.query(unit(g10.ra.values, g10.dec.values))
    sep_arcsec = np.degrees(2 * np.arcsin(d / 2)) * 3600
    ok = sep_arcsec < 1.0
    cats.append((df, dr5, i, ok, df["smooth-or-featured_total-votes"].to_numpy()))
    print(f"{path.split('/')[-1]}: {ok.sum()} of {len(g10)} Galaxy10 galaxies matched within 1 arcsec")

# choose, per Galaxy10 galaxy, the catalogue with more first-question votes
n5 = np.where(cats[0][3], cats[0][4][cats[0][2]], -1)
n12 = np.where(cats[1][3], cats[1][4][cats[1][2]], -1)
use5 = n5 >= n12
matched = (n5 > 0) | (n12 > 0)
print(f"matched in either: {matched.sum()}; using DR5 for {np.sum(use5 & matched)}, DR1/2 for {np.sum(~use5 & matched)}")

res = {k: np.full(len(g10), np.nan) for k in ["morph_strict", "morph_len", "ind_strict", "ind_len"]}
votes = np.full(len(g10), np.nan)
for (df, dr5, idx, ok, nv), sel in [(cats[0], use5 & matched), (cats[1], ~use5 & matched)]:
    sub = df.iloc[idx[sel]].reset_index(drop=True)
    morph, merger, disturbed, none = probs(sub, dr5)
    y = g10.ans.values[sel]
    votes[sel] = nv[idx[sel]]
    for variant in ["strict", "len"]:
        pm = np.zeros(len(sub))
        for c in range(10):
            m = y == c
            if c == 0:
                v = disturbed
            elif c == 1:
                v = merger
            elif c == 5:
                v = morph["5strict"] if variant == "strict" else morph[5]
            elif c in (6, 7):
                v = morph[c] if variant == "strict" else morph[f"{c}len"]
            else:
                v = morph[c]
            pm[m] = v[m]
        mergeclass = (y == 0) | (y == 1)
        res[f"morph_{variant}"][sel] = pm
        res[f"ind_{variant}"][sel] = np.where(mergeclass, pm, pm * none)

names = ["disturbed", "merging", "round smooth", "in-between smooth", "cigar smooth", "barred spiral",
         "unbarred tight", "unbarred loose", "edge-on no bulge", "edge-on bulge"]
m = matched
print(f"\nmedian first-question votes per matched galaxy: {np.nanmedian(votes[m]):.0f}")
print("\nExpected accuracy of one random volunteer (mean over matched Galaxy10 galaxies):")
for k in res:
    print(f"  {k:12s} {np.nanmean(res[k][m]):.4f}")
print("\nper class (morph_len | ind_strict):")
for c in range(10):
    mc = m & (g10.ans.values == c)
    print(f"  {c} {names[c]:18s} n={mc.sum():5d}  {np.nanmean(res['morph_len'][mc]):.3f} | {np.nanmean(res['ind_strict'][mc]):.3f}")

# reweight to the full Galaxy10 class mix in case matching is uneven by class
w = np.bincount(g10.ans.values, minlength=10) / len(g10)
for k in res:
    pc = np.array([np.nanmean(res[k][m & (g10.ans.values == c)]) for c in range(10)])
    print(f"  {k:12s} reweighted to the Galaxy10 class mix: {np.sum(w * pc):.4f}")
