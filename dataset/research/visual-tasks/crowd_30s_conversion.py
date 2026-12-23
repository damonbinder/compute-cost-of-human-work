"""Convert the 30-second human crowd counts of Annadi et al. (2020, arXiv 2009.06502, Table 1)
on UCF-QNRF images to an MAE on ShanghaiTech Part A.

Inputs transcribed from Table 1: ground-truth count and the per-image median normalized absolute
error across the 10 subjects (MedNAE-I, last column), for the 23 images whose ground-truth count lies
at or below ShanghaiTech Part A's maximum of 3,139 heads (UCF-QNRF paper Table 1).
ShanghaiTech Part A mean count 501 (UCF-QNRF paper Table 1, all 482 images).
"""
gt  = [65, 82, 100, 101, 122, 233, 291, 353, 405, 443, 703, 720, 858, 915, 936,
       1237, 1349, 1442, 1515, 1852, 1929, 2555, 3002]
med = [0.08, 0.23, 0.45, 0.41, 0.43, 0.36, 0.52, 0.42, 0.44, 0.27, 0.61, 0.44, 0.68, 0.58, 0.64,
       0.49, 0.54, 0.73, 0.41, 0.77, 0.74, 0.77, 0.48]
assert len(gt) == len(med) == 23
mean_nae = sum(med) / len(med)
w_nae = sum(m * g for m, g in zip(med, gt)) / sum(gt)
sha_mean = 501
print(f"images used: {len(gt)}")
print(f"mean of per-image median NAE: {mean_nae:.3f}  -> MAE on SHA-A = {mean_nae*sha_mean:.0f}")
print(f"count-weighted median NAE:    {w_nae:.3f}  -> MAE on SHA-A = {w_nae*sha_mean:.0f}")
# subject-level MedNAE over all 30 images (Table 1, MedNAE row): best and worst subject
best, worst = 0.36, 0.79
print(f"subject MedNAE range over all 30 images {best}-{worst} -> {best*sha_mean:.0f} to {worst*sha_mean:.0f}")
