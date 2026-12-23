"""Read only the small arrays (ans, ra, dec) of Galaxy10_DECals.h5 from Zenodo by HTTP range
requests, without downloading the 2.5 GB image array. Writes a CSV.
Usage: python -I galaxy10_fetch_labels.py <out.csv>"""
import sys, fsspec, h5py, numpy as np
url = "https://zenodo.org/records/10845026/files/Galaxy10_DECals.h5"
with fsspec.open(url, "rb", block_size=2**20) as f:
    h = h5py.File(f, "r")
    print({k: (h[k].shape, h[k].dtype) for k in h.keys()})
    ans, ra, dec = h["ans"][:], h["ra"][:], h["dec"][:]
np.savetxt(sys.argv[1], np.c_[ans, ra, dec], delimiter=",", header="ans,ra,dec", comments="", fmt=["%d", "%.7f", "%.7f"])
print(len(ans), np.bincount(ans.astype(int)))
