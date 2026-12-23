#!/usr/bin/env python3
"""Operation count for EfficientNet-B7 as the DFDC winning solution runs it (live-streams note).

Counts multiply-accumulates with fvcore on timm's tf_efficientnet_b7_ns, the encoder named in the
solution's predict_folder.py, at the 380 x 380 crop the solution feeds, and at 600 x 600 as a check
against the 37B multiply-adds Tan and Le (2019) report for B7.

Dependencies: torch, timm, fvcore. No weights are downloaded (pretrained=False).
Usage: python live_streams_count_torch.py --out <counts.json>
"""
import argparse
import json

import timm
import torch
from fvcore.nn import FlopCountAnalysis


def macs(model, size):
    model.eval()
    with torch.no_grad():
        f = FlopCountAnalysis(model, torch.zeros(1, 3, size, size))
        f.unsupported_ops_warnings(False)
        f.uncalled_modules_warnings(False)
        return float(f.total())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    m = timm.create_model("tf_efficientnet_b7_ns", pretrained=False, num_classes=1)
    out = {"tf_efficientnet_b7_ns_380_macs": macs(m, 380),
           "tf_efficientnet_b7_ns_600_macs": macs(m, 600),
           "tf_efficientnet_b7_ns_params": sum(p.numel() for p in m.parameters())}
    json.dump(out, open(a.out, "w"), indent=1)
    print(out)


if __name__ == "__main__":
    main()
