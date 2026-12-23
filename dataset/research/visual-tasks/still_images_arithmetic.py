"""Arithmetic behind the compute, input and human-time figures in still-images.md.

Usage: python3 still_images_arithmetic.py --out NEW_OUTPUT.txt
Writes the printed table to --out (which must not exist) as well as to the screen.
Standard library only. Every input is a number quoted in still-images.md with its source;
this script only multiplies them out, so the note's figures can be checked in one run.
FLOP = 2 x multiply-accumulate (MAC) throughout.
"""
import argparse, math, os, sys

ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
OUT_PATH = ap.parse_args().out
if os.path.exists(OUT_PATH):
    sys.exit(f"refusing to overwrite {OUT_PATH}")
LINES = []

def show(name, value, fmt="{:,.6g}"):
    line = f"{name:58s} " + fmt.format(value)
    print(line); LINES.append(line)
    return value

_print = print
def print(*a, **k):
    _print(*a, **k); LINES.append(" ".join(str(x) for x in a))

print("== Compute (FLOP per unit of work)")
# Exact MAC counts from count_still_images.py (fvcore), recorded here:
MAC = {
    "tf_efficientnet_b2_ns_260": 1_021_308_768,
    "inception_v3_192x256": 2_770_125_440,
    "resnet152_224": 11_556_885_504,
    "vit_tiny_224": 1_258_221_120,
    "medmnist_resnet18_28": 457_671_168,
    "metaformer0_384": 14_801_187_968,
    "uniad_256": 3_565_440_352,
}
for k, v in MAC.items():
    show(f"counted, {k}", 2 * v)
show("MedMNIST ResNet-18, convolution and linear MAC only (hand count)", 2 * 456_702_976)
show("InvAD-lite, 9.3 G MAC published (ADer Table 1)", 2 * 9.3e9)
# MNIST, muNAS: 28.6 K MAC (paper Table 2)
show("MNIST, muNAS int8", 2 * 28_600)
# LFW, ShuffleFaceNet 0.5x: 66.9M FLOPs per 112x112 image (paper Table 2, 2 x MAC), two images per pair
show("LFW pair, ShuffleFaceNet 0.5x CosFace", 2 * 66.9e6)
# Tesseract eng fast: instrumented counters
tess = show("Tesseract eng fast, instrumented",
            2 * 670_874_112 + 7_131_753 + 51_354_752 + 4_819_200 + 417_915 + 139_305)
# GMIC top-5 ensemble: 122B MAC per four-view exam (Table 1), 10 test-time augmentations, 5 models
show("GMIC-ResNet-18 top-5 ensemble, 10 TTA, per exam", 5 * 10 * 122e9 * 2)
show("  (same without the 10 augmentations)", 5 * 122e9 * 2)

# COCO val2017 letterbox geometry (from instances_val2017.json image sizes, long side 640)
content_px = 293_277.312    # mean resized content pixels per image
padded_px = 300_654.592     # mean pixels after padding each side up to a multiple of 32
rect = padded_px / 640**2
show("COCO rect/square pixel ratio", rect)
show("COCO detection, YOLO26s (NMS head), 20.93 GFLOP at 640x640 x ratio", 20.9332224e9 * rect)
show("COCO instance seg, YOLO26m-seg, 121.74 GFLOP x ratio", 121.7441792e9 * rect)

# COCO keypoints, RTMDet-nano (0.31 G MAC at 320x320, RTMPose Table 12) + RTMPose-s (0.68 G MAC per 256x192 crop)
persons_per_image = 11_004 / 5_000   # person instances in person_keypoints_val2017.json / images
show("person instances per val2017 image", persons_per_image)
show("COCO keypoints, RTMDet-nano + RTMPose-s", 2 * (0.31e9 + persons_per_image * 0.68e9))

# ShanghaiTech A, ASFNet-S: 2.185 GFLOP at 768x1024 (Table 1, 2 x MAC), scaled to mean 589x868
show("ShanghaiTech A, ASFNet-S at 589x868", 2.185e9 * (589 * 868) / (768 * 1024))

print("\n== Llama-3.2-11B-Vision-Instruct on one FairLocator query (config.json)")
d, ff, L_self, L_cross, kv = 4096, 14336, 32, 8, 1024
vocab_in, vocab_out = 128_264, 128_256
layer = 2 * d * d + 2 * d * kv + 3 * d * ff          # q, o, k, v and SwiGLU MLP weights per layer
text_total = (L_self + L_cross) * layer + vocab_in * d + vocab_out * d
show("text-side parameters (formula)", text_total)
cross_kv = L_cross * 2 * d * kv                       # cross-attention k, v act on image tokens
text_active = text_total - vocab_in * d - cross_kv    # per text position: no embedding lookup, no cross k/v
show("active parameters per text position", text_active)
vd, vff, vL, vtok, tiles = 1280, 5120, 40, 1601, 4
v_layer = 4 * vd * vd + 2 * vd * vff
vis_w = 2 * vL * v_layer * vtok * tiles
vis_att = 4 * vL * vd * vtok * vtok * tiles           # bidirectional, every position attends to 1601
show("vision tower weights, 4 tile slots", vis_w)
show("vision tower attention, 4 tile slots", vis_att)
img_tok = vtok * tiles
proj = 2 * 7680 * d * img_tok
crosskv = 2 * cross_kv * img_tok
show("projector 7680->4096 over image tokens", proj)
show("cross-attention k,v over image tokens", crosskv)
p_in, p_out = 390, 400
pos = p_in + p_out
ctx = (p_in * (p_in / 2) + p_out * (p_in + p_out / 2)) / pos
show("mean attended text context", ctx)
txt_w = 2 * text_active * pos
self_att = 4 * L_self * d * ctx * pos
cross_att = 4 * L_cross * d * img_tok * pos
show("text weights", txt_w)
show("text self-attention", self_att)
show("text cross-attention to image tokens", cross_att)
llama = vis_w + vis_att + proj + crosskv + txt_w + self_att + cross_att
show("Llama total per call", llama)
# GPT-4o-2024-08-06 extraction helper: 543 in + 40 out at 1e11 FLOP per token, 41 x 8064 attention
h_in, h_out = 543, 40
h_ctx = (h_in * (h_in / 2) + h_out * (h_in + h_out / 2)) / (h_in + h_out)
helper = 1e11 * (h_in + h_out) + 4 * 41 * 8064 * h_ctx * (h_in + h_out)
show("GPT-4o helper per call", helper)
retry = sum(0.05 ** k for k in range(5))
show("expected pairs with 5% invalid-output retries", retry)
total = (llama + helper) * retry
show("FairLocator Llama row total", total)
show("  helper share", helper * retry / total)
show("attention_ratio, 2*L*w*ctx/active", 2 * L_self * d * ctx / text_active)
show("tokens, (390+400+543+40) x retries", (p_in + p_out + h_in + h_out) * retry)

print("\n== Input bits")
show("ImageNet B2 260x260x3x8", 260 * 260 * 3 * 8)
show("LFW pair 2x112x112x3x8", 2 * 112 * 112 * 3 * 8)
show("FairLocator: 668x560x3x8 image + 2,321 prompt characters", 668 * 560 * 3 * 8 + 2_321)
show("MClass-D 256x192x3x8", 256 * 192 * 3 * 8)
show("NYU exam 4x2944x1920x12", 4 * 2944 * 1920 * 12)
show("COCO detection / segmentation content pixels x24", content_px * 24)
show("COCO keypoints: 320-side content + 2.2 crops of 256x192, x24",
     (content_px / 4 + persons_per_image * 256 * 192) * 24)
show("ShanghaiTech A 589x868x3x8", 589 * 868 * 3 * 8)
show("MVTec AD / VisA 256x256x3x8", 256 * 256 * 3 * 8)
show("CUB 384x384x3x8", 384 * 384 * 3 * 8)
show("BloodMNIST 28x28x3x8", 28 * 28 * 3 * 8)
show("224x224x3x8 (Serengeti, Galaxy10)", 224 * 224 * 3 * 8)

print("\n== Human time (seconds)")
cat_label = 20_000 * 3600 / (328_000 * 8)
spot = 10_000 * 3600 / (328_000 * 8)
inst = 36_781 / 5_000
show("COCO category labeling per worker pass", cat_label)
show("COCO instance spotting per worker pass", spot)
show("COCO val2017 instances per image", inst)
show("detection central, 25.5 s per box", cat_label + spot + inst * 25.5)
show("detection low, 7.0 s per box (extreme clicking)", cat_label + spot + inst * 7.0)
show("detection high, 34.5 s per box (draw + verify)", cat_label + spot + inst * 34.5)
seg = 22 * 3600 / 1000
show("seconds per outline (22 worker-hours / 1,000)", seg)
show("instance segmentation", cat_label + spot + inst * seg)
kp_people = 6_352 / 5_000
show("keypointed people per val2017 image", kp_people)
show("keypoints central, 44.1 s x 17/15 per person", kp_people * 44.1 * 17 / 15)
show("keypoints low, 34.4 s x 17/15 (no occluded points)", kp_people * 34.4 * 17 / 15)
show("keypoints high, 230 s per person (Click-Pose)", kp_people * 230)
derm_low_int = (6.61 + 6.19) / 2
show("dermoscopy, mixed readers 56.1% junior / 43.9% board-certified",
     0.561 * derm_low_int + 0.439 * 3.17)
show("mammography central, 167 - 11", 167 - 11)
show("mammography low, 167 x 171/240 - 11", 167 * 171 / 240 - 11)
show("mammography high, 167 x 300/240 - 11", 167 * 300 / 240 - 11)
show("BloodMNIST central, 4.2 min / 100 cells", 4.2 * 60 / 100)
show("BloodMNIST low, 3.3 min / 100 cells", 3.3 * 60 / 100)

with open(OUT_PATH, "w") as f:
    f.write("\n".join(LINES) + "\n")
