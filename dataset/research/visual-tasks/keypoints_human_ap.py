"""Human keypoint AP on COCO from the published human OKS distribution.

Reads the green curve (actual human OKS on the dually annotated COCO images)
from the figure on https://cocodataset.org/#keypoints-eval, digitizes it,
and scores a second annotator as a detector with equal confidence on every
person, using COCO's AP (101-point interpolated precision, OKS .50:.05:.95).

Usage: python -I keypoints_human_ap.py <path to keypoints-oks-person.png>
"""
import sys
import numpy as np
from PIL import Image

img = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
H, W, _ = img.shape
r, g, b = img[..., 0], img[..., 1], img[..., 2]
green = (g > 180) & (r < 150) & (b < 150)

# Axis calibration read off the figure: x=0 at column 303, x=1 at column 2111;
# y=0 at row 1155, y=0.08 at row 311.
X0, X1 = 303, 2111
Y0, Y8 = 1155, 311

def px_to_x(c):
    return (c - X0) / (X1 - X0)

def px_to_y(rw):
    return (Y0 - rw) / (Y0 - Y8) * 0.08

xs, ys = [], []
for c in range(X0, X1 + 1):
    rows = np.where(green[:, c])[0]
    if len(rows) == 0:
        continue
    xs.append(px_to_x(c))
    ys.append(max(px_to_y(rows.mean()), 0.0))
xs, ys = np.array(xs), np.array(ys)

# The curve is a histogram on bins of width 0.01 (about 100 points on [0, 1]).
bins = np.arange(0, 1.0001, 0.01)
centers = (bins[:-1] + bins[1:]) / 2
dens = np.interp(centers, xs, ys)
dens = dens / dens.sum()
print(f"digitized mass before normalisation check: sum of read heights = {np.interp(centers, xs, ys).sum():.3f} (should be near 1)")

def F(t):
    """Fraction of person pairs with OKS >= t."""
    return dens[centers >= t].sum()

print("check against the page: F(0.50) =", round(F(0.5), 3), "(page: 95%)")
cdf = np.cumsum(dens)
print("check: median OKS =", round(centers[np.searchsorted(cdf, 0.5)], 3), "(page: ~.91)")

thr = np.linspace(0.5, 0.95, 10)
rng = np.random.default_rng(0)

def coco_ap(match, n_gt):
    """COCO 101-point interpolated AP for detections already in score order."""
    tp = np.cumsum(match)
    fp = np.cumsum(~match)
    rc = tp / n_gt
    pr = tp / (tp + fp)
    for i in range(len(pr) - 2, -1, -1):
        pr[i] = max(pr[i], pr[i + 1])
    rec_pts = np.linspace(0, 1, 101)
    inds = np.searchsorted(rc, rec_pts, side="left")
    q = np.array([pr[i] if i < len(pr) else 0.0 for i in inds])
    return q.mean()

# COCO val2017 has 6,352 non-crowd person instances with keypoints (counted from person_keypoints_val2017.json); N only sets the sampling noise.
N = 6352
aps = []
for rep in range(20):
    oks = rng.choice(centers, size=N, p=dens) + rng.uniform(-0.005, 0.005, size=N)
    order = rng.permutation(N)  # equal confidence: order among ties is arbitrary
    ap_t = [coco_ap(oks[order] >= t, N) for t in thr]
    aps.append(np.mean(ap_t))
print("F(t) at the ten thresholds:", [round(F(t), 3) for t in thr])
print("mean of F(t)^2:", round(np.mean([F(t) ** 2 for t in thr]), 4))
print(f"simulated human AP (equal confidence, N={N}, 20 draws): {np.mean(aps)*100:.1f} (sd {np.std(aps)*100:.2f})")
print(f"human AR (mean of F(t)): {np.mean([F(t) for t in thr])*100:.1f}")
