"""Second-annotator agreement on single white-cell images (Munich AML Morphology
Dataset, Matek et al. 2019, TCIA), mapped to the BloodMNIST label set and
reweighted to BloodMNIST's test-set class mix.

Usage: python -I blood_agreement.py <annotations.dat> <bloodmnist.npz>
"""
import sys
from collections import Counter, defaultdict

import numpy as np

ann_path, npz_path = sys.argv[1], sys.argv[2]

# Munich class -> BloodMNIST class (None = no BloodMNIST counterpart)
MAP = {
    "NGS": "neutrophil", "NGB": "neutrophil",
    "EOS": "eosinophil", "BAS": "basophil",
    "LYT": "lymphocyte", "LYA": "lymphocyte",
    "MON": "monocyte",
    "MMZ": "ig", "MYB": "ig", "PMO": "ig", "PMB": "ig",
    "EBO": "erythroblast",
    "MYO": None, "MOB": None, "KSC": None, "UNC": None,
}

rows = []
for line in open(ann_path):
    parts = line.split()
    if len(parts) != 4:
        continue
    _, a1, a2, a3 = parts
    rows.append((a1, a2, a3))

re1 = [(a1, a2) for a1, a2, _ in rows if a2 != "nan"]
re2 = [(a2, a3) for _, a2, a3 in rows if a2 != "nan" and a3 != "nan"]
print(f"images: {len(rows)}; with a second annotator: {len(re1)}; with a repeat by that annotator: {len(re2)}")

def report(pairs, title):
    print(f"\n== {title} ==")
    # raw agreement on the original 15-class (+UNC) labels
    agree = sum(a == b for a, b in pairs)
    print(f"raw 15-class agreement: {agree}/{len(pairs)} = {agree/len(pairs):.4f}")
    # restrict to images whose key label maps to a BloodMNIST class
    per = defaultdict(lambda: [0, 0, 0])  # key class -> [n, agree_strict, n_answer_mappable]
    for a, b in pairs:
        k = MAP.get(a)
        if k is None:
            continue
        m = MAP.get(b)
        per[k][0] += 1
        per[k][1] += int(m == k)
        per[k][2] += int(m is not None)
    tot = sum(v[0] for v in per.values())
    ok = sum(v[1] for v in per.values())
    print(f"key in a BloodMNIST class: n={tot}, second label maps to same class: {ok/tot:.4f}")
    for k, (n, a, nm) in sorted(per.items()):
        print(f"  {k:13s} n={n:5d} agree={a/n:.3f}  (answer in a BloodMNIST class: {nm/n:.3f}; agree among those: {a/max(nm,1):.3f})")
    return per

per1 = report(re1, "first annotator (key) vs second, independent annotator")
per2 = report(re2, "second annotator vs same annotator 11 months later")

# BloodMNIST class mix
z = np.load(npz_path)
names = ["basophil", "eosinophil", "erythroblast", "ig", "lymphocyte", "monocyte", "neutrophil", "platelet"]
test = Counter(int(x) for x in z["test_labels"].ravel())
allc = Counter(int(x) for x in np.concatenate([z[f"{s}_labels"].ravel() for s in ["train", "val", "test"]]))
print("\nBloodMNIST test counts:", {names[i]: test[i] for i in range(8)}, "total", sum(test.values()))
print("BloodMNIST all counts:", {names[i]: allc[i] for i in range(8)}, "total", sum(allc.values()))

def reweight(per, strict=True):
    w = {names[i]: test[i] for i in range(8) if names[i] != "platelet"}
    W = sum(w.values())
    acc = 0.0
    for k, wk in w.items():
        n, a, nm = per[k]
        acc += wk / W * (a / n if strict else a / max(nm, 1))
    return acc, W

for per, t in [(per1, "inter-rater"), (per2, "intra-rater")]:
    s, W = reweight(per, True)
    l, _ = reweight(per, False)
    print(f"\n{t}: reweighted to BloodMNIST test mix over the 7 classes without platelets (n weight {W}):")
    print(f"   strict (blast/smudge/unclassifiable answers count wrong): {s:.4f}")
    print(f"   lenient (only answers inside the BloodMNIST label set):    {l:.4f}")
    # platelets assumed correct would add: (W*acc + n_plt)/(W+n_plt) -- reported as an upper bound
    nplt = test[names.index("platelet")]
    print(f"   if platelets ({nplt}) were all right: strict {(s*W+nplt)/(W+nplt):.4f}, lenient {(l*W+nplt)/(W+nplt):.4f}")
