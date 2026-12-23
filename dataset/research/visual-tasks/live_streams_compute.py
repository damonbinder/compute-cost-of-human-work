#!/usr/bin/env python3
"""Compute, input and human-time arithmetic for the live-streams note (live-streams.md, beside this script).

Every architecture number below is quoted in the note with its source. Multiply-accumulates (MAC) are counted
from layer shapes; FLOP = 2 x MAC. Biases, activations, normalisation and pooling are left out.

Dependencies: Python 3.8+ standard library. Reads one JSON of fvcore counts written by
live_streams_count_torch.py (EfficientNet-B7 at 380 px), passed explicitly.
Usage: python3 live_streams_compute.py --torch-counts <counts.json> --out <results.json>
Both paths are required; the script writes only --out.
"""
import argparse
import json
import math


def conv(h, w, cin, cout, k, kt=1):
    """MAC of a convolution producing an h x w output map (kt = temporal kernel for a 3D conv, per frame)."""
    return h * w * cout * cin * k * k * kt


def lstm(n_in, n_h):
    return 4 * n_h * (n_in + n_h)


def out_size(n, k, s, p=0):
    return (n + 2 * p - k) // s + 1


R = {}

# ------------------------------------------------------------------ Atari: distilled DQN, Rusu et al. (2016)
# Table A1, Dist-KL-net3: input 4x84x84, conv 16 (8x8/4), 16 (4x4/2), 16 (3x3/1), FC 64, 18 outputs.
def dqn_like(c1, c2, c3, fc, nact, cin=4):
    a = out_size(84, 8, 4)          # 20
    b = out_size(a, 4, 2)           # 9
    c = out_size(b, 3, 1)           # 7
    m = conv(a, a, cin, c1, 8) + conv(b, b, c1, c2, 4) + conv(c, c, c2, c3, 3) + c * c * c3 * fc + fc * nact
    p = (cin * 64 + 1) * c1 + (c1 * 16 + 1) * c2 + (c2 * 9 + 1) * c3 + (c * c * c3 + 1) * fc + (fc + 1) * nact
    return m, p


m3, p3 = dqn_like(16, 16, 16, 64, 18)
assert p3 == 61954, p3  # matches Table A1
DECISIONS_PER_MIN = 60 * 60 // 4  # ALE at 60 Hz, one decision every 4 frames = 900
R["distilled_dqn"] = dict(mac_per_pass=m3, params=p3, flop_per_minute=2 * m3 * DECISIONS_PER_MIN,
                          input_bits_per_minute=DECISIONS_PER_MIN * 84 * 84 * 8,
                          sensor_bits_per_minute=3600 * 210 * 160 * 7)

# ------------------------------------------------------------------ R2D2 (Kapturowski et al. 2019), per NGU App. F.4 / Agent57
# Torso: DQN convs on one 84x84 greyscale frame (no stacking), FC 512, LSTM 512 on 512 + one-hot previous action (18)
# + extrinsic reward, dueling heads 512 -> 512 -> 1 and 512 -> 512 -> 18.
torso = dqn_like(32, 64, 64, 512, 0, cin=1)[0]
r2d2 = torso + lstm(512 + 18 + 1, 512) + 2 * 512 * 512 + 512 * 1 + 512 * 18
R["r2d2"] = dict(mac_per_step=r2d2, torso=torso, flop_per_minute=2 * r2d2 * DECISIONS_PER_MIN,
                 input_bits_per_minute=DECISIONS_PER_MIN * 84 * 84 * 8, sensor_bits_per_minute=3600 * 210 * 160 * 7)

# ------------------------------------------------------------------ Grid cell agent (Banino et al. 2018)
# Two CNNs (vision module, actor-critic), each conv 16, 32, 64, 128 of 5x5 stride 2 padding 2 on 3x84x84, FC 256.
def banino_cnn(s=84):
    m, cin = 0, 3
    for c in (16, 32, 64, 128):
        s = out_size(s, 5, 2, 2)
        m += conv(s, s, cin, c, 5)
        cin = c
    return m + s * s * cin * 256


cnn = banino_cnn()
readout = 256 * (256 + 12)               # vision embedding -> 256 place + 12 head-direction predictions
grid = lstm(4 + 256 + 12, 128) + 128 * 512
policy = lstm(256 + 1 + 6 + 512 + 512, 256) + 256 * 7
banino = 2 * cnn + readout + grid + policy
STEPS15 = 15 * 60                         # 60 environment steps/s, action repeat 4
R["grid_agent"] = dict(mac_per_step=banino, cnn_each=cnn, flop_per_minute=2 * banino * STEPS15,
                       input_bits_per_minute=STEPS15 * 84 * 84 * 3 * 8)

# ------------------------------------------------------------------ Arnold (Lample and Chaplot 2017)
# 440x225 screen resized to 108x60 RGB; act every k+1 = 5 frames of 35 => 7 steps/s; --remember 1 at evaluation.
h1, w1 = out_size(60, 8, 4), out_size(108, 8, 4)   # 14 x 26
h2, w2 = out_size(h1, 4, 2), out_size(w1, 4, 2)    # 6 x 12
convs = lambda cin: conv(h1, w1, cin, 32, 8) + conv(h2, w2, 32, 64, 4)
flat_a = h2 * w2 * 64                               # 4608
n_act = 8  # Q outputs over action combinations; immaterial (512 x n)
action_net = convs(3) + lstm(flat_a, 512) + flat_a * 512 + 512 + 512 * n_act
nav_net = convs(12) + flat_a * 512 + 512 * 3
STEPS7 = 7 * 60
R["arnold"] = dict(mac_per_step=action_net + nav_net, action_net=action_net, nav_net=nav_net,
                   flop_per_minute=2 * (action_net + nav_net) * STEPS7,
                   input_bits_per_minute=STEPS7 * 108 * 60 * 3 * 8, sensor_bits_per_minute=35 * 60 * 440 * 225 * 3 * 8)

# ------------------------------------------------------------------ FTW (Jaderberg et al. 2019)
# Vision: conv 32 8x8/4, 64 4x4/2, two residual 3x3 convs of 64 (stride 1, same padding), FC 256, on 3x84x84.
a = out_size(84, 8, 4); b = out_size(a, 4, 2)
vis = conv(a, a, 3, 32, 8) + conv(b, b, 32, 64, 4) + 2 * conv(b, b, 64, 64, 3) + b * b * 64 * 256
# Recurrent core and heads (not fully published): two variational units, each LSTM 256 on an assumed 600-wide input
# plus two 256x256 layers; DNC read over 450 slots of 32; six policy heads 512 -> 256 -> up to 5; baseline 512 -> 256 -> 1.
vu = lstm(600, 256) + 2 * 256 * 256
dnc = 2 * 450 * 32
heads = 6 * (512 * 256 + 256 * 5) + 512 * 256 + 256
ftw = vis + 2 * vu + dnc + heads
R["ftw"] = dict(mac_per_step=ftw, vision=vis, recurrent_and_heads=ftw - vis, flop_per_minute=2 * ftw * STEPS15,
                input_bits_per_minute=STEPS15 * 84 * 84 * 3 * 8)

# ------------------------------------------------------------------ Lipreading clips
# Sentence sample for characters per word: WAS paper Tables 6 and 7 (ground-truth sentences).
SAMPLE = ["MANY MORE PEOPLE WHO WERE INVOLVED IN THE ATTACKS", "CLOSE TO THE EUROPEAN COMMISSION'S MAIN BUILDING",
          "WEST WALES AND THE SOUTH WEST AS WELL AS WESTERN SCOTLAND",
          "WE KNOW THERE WILL BE HUNDREDS OF JOURNALISTS HERE AS WELL",
          "ACCORDING TO PROVISIONAL FIGURES FROM THE ELECTORAL COMMISSION", "THAT'S THE LOWEST FIGURE FOR EIGHT YEARS",
          "MANCHESTER FOOTBALL CORRESPONDENT FOR THE DAILY MIRROR", "LAYING THE GROUNDS FOR A POSSIBLE SECOND REFERENDUM",
          "ACCORDING TO THE LATEST FIGURES FROM THE OFFICE FOR NATIONAL STATISTICS",
          "IT COMES AFTER A DAMNING REPORT BY THE HEALTH WATCHDOG", "IT WILL BE THE CONSUMERS", "CHILDREN IN EDINBURGH",
          "JUSTICE AND EVERYTHING ELSE"]
words = sum(len(s.split()) for s in SAMPLE)
chars = sum(len(s) + 1 for s in SAMPLE)          # one space or end-of-entry per sentence boundary
CPW = chars / words                               # characters per word including its following space
WPM = 51.56                                       # Dhakal et al. (2018), five-character standard words
type_s = lambda n_words: n_words * CPW / 5 / WPM * 60

# LRS (BBC) test: 11,783 utterances (Chung et al. Table 2); 77k words and 7.5 h (Afouras et al. 2018 Table 1).
lrs_dur, lrs_words = 7.5 * 3600 / 11783, 77000 / 11783
# LRS3 test: 1,452 utterances, 11k words, 1 h (Afouras et al. 2018 Table 1).
lrs3_dur, lrs3_words = 3600 / 1452, 11000 / 1452
# LSVSR: 2,934,899 utterances in 3,886 h (Shillingford et al. Table of datasets); test 37 min, 63,000 frames, 7,100 words.
lsvsr_dur = 3886 * 3600 / 2934899
lsvsr_fps = 63000 / (37 * 60)
lsvsr_words = lsvsr_dur * 7100 / (37 * 60)

# WAS (Chung et al. 2017): ConvNet per frame at the printed sizes of supplementary Table 9 (5 grey frames in).
was_cnn = (conv(109, 109, 5, 96, 3) + conv(27, 27, 96, 256, 3) + conv(13, 13, 256, 512, 3) +
           2 * conv(13, 13, 512, 512, 3) + 6 * 6 * 512 * 512)
was_enc = lstm(512, 256) + 2 * lstm(256, 256)
was_frames = lrs_dur * 25
was_chars = lrs_words * CPW                       # output characters incl. spaces, plus [eos] below
# Spell: 3-layer LSTM 512; layer 1 input = previous character (45) + video and audio context (256 each); attention
# over T encoder outputs (additive, width 256 assumed); output MLP on (512 + 256 + 256) -> 45. Beam width 4.
spell_step = (lstm(45 + 256 + 256, 512) + 2 * lstm(512, 512) + 512 * 256 + was_frames * (256 + 256)
              + (512 + 256 + 256) * 45)
was_dec = 4 * (was_chars + 1) * spell_step + was_frames * 256 * 256   # + one-off projection of encoder outputs
was_enc_total = was_frames * (was_cnn + was_enc)
R["was"] = dict(cnn_mac_per_frame=was_cnn, encoder_lstm_mac_per_frame=was_enc, frames=was_frames,
                decoder_mac=was_dec, mac_per_clip=was_enc_total + was_dec, flop_per_clip=2 * (was_enc_total + was_dec),
                input_bits=was_frames * 120 * 120 * 8)

# V2P (Shillingford et al. 2018), Table 5, per frame (3D convs, unit temporal stride, no spatial padding).
v2p_conv = (conv(63, 63, 3, 64, 3, 3) + conv(29, 29, 64, 128, 3, 3) + conv(12, 12, 128, 256, 3, 3) +
            conv(4, 4, 256, 512, 3, 3) + conv(2, 2, 512, 512, 3, 3))
v2p_rnn = 2 * lstm(512, 768) + 2 * 2 * lstm(1536, 768) + 1536 * 768 + 768 * 42
v2p_frames = lsvsr_dur * lsvsr_fps
R["v2p"] = dict(conv_mac_per_frame=v2p_conv, rnn_mac_per_frame=v2p_rnn, frames=v2p_frames,
                flop_per_clip=2 * v2p_frames * (v2p_conv + v2p_rnn), input_bits=v2p_frames * 128 * 128 * 3 * 8)

# Auto-AVSR visual-only (Ma et al. 2023): 3D stem conv (5x7x7, 64) + 2D ResNet-18 trunk on 88x88 crops;
# Conformer 12 layers d 768 (170.9M parameters); Transformer decoder 6 layers (64.5M), beam 40 (Ma et al. 2022);
# SentencePiece 5,000 units. The released config LRS3_V_WER19.1.ini (Visual_Speech_Recognition_for_Multiple_Languages)
# sets beam_size=40, ctc_weight=0.1, lm_weight=0.3 with a Transformer LM; its checkpoint is 191 MB in the model zoo,
# against 891 MB for the 250.4M-parameter VSR model. LM size: 191 MiB / 4 bytes (float32) = 50.1M parameters; the
# zoo ratio gives 191 / 891 x 250.4M = 53.7M as a check. The LM scores every hypothesis at every step.
LM_PARAMS = 191 * 2 ** 20 / 4
LM_PARAMS_RATIO = 191 / 891 * 250.4e6
stem = conv(44, 44, 1, 64, 7, 5)
trunk = (4 * conv(22, 22, 64, 64, 3) + conv(11, 11, 64, 128, 3) + 3 * conv(11, 11, 128, 128, 3) + 11 * 11 * 64 * 128 +
         conv(6, 6, 128, 256, 3) + 3 * conv(6, 6, 256, 256, 3) + 6 * 6 * 128 * 256 +
         conv(3, 3, 256, 512, 3) + 3 * conv(3, 3, 512, 512, 3) + 3 * 3 * 256 * 512)
frames3 = lrs3_dur * 25
conformer = 170.9e6 + 12 * 2 * frames3 * 768      # one MAC per weight per frame + attention over the clip
dec_per_tok = 64.5e6 - 6 * 2 * 768 * 768 - 5000 * 768   # cross-attention K/V run once per clip; embedding is a lookup
tokens = lrs3_words + 1                           # floor: one subword per word, plus end of sentence
avsr_dec = 40 * tokens * dec_per_tok + frames3 * 6 * 2 * 768 * 768
avsr_enc = frames3 * (stem + trunk + conformer)
avsr_lm = 40 * tokens * LM_PARAMS                 # one MAC per weight per hypothesis per step
R["auto_avsr"] = dict(frontend_mac_per_frame=stem + trunk, frames=frames3, tokens=tokens,
                      encoder_mac=avsr_enc, decoder_mac=avsr_dec, lm_params=LM_PARAMS, lm_params_ratio=LM_PARAMS_RATIO,
                      lm_mac=avsr_lm, lm_mac_at_ratio_size=40 * tokens * LM_PARAMS_RATIO,
                      flop_per_clip=2 * (avsr_enc + avsr_dec + avsr_lm),
                      flop_per_clip_without_lm=2 * (avsr_enc + avsr_dec), input_bits=frames3 * 88 * 88 * 8)

# ------------------------------------------------------------------ DFDC winning solution (Seferbekov)
# 32 frames per video; MTCNN on each frame at half size (960x540 for 1080p); 7 x EfficientNet-B7 on one 380x380 face
# crop per frame (one face assumed).
def pnet_pyramid(h, w, min_face=20, factor=0.709):
    m, scale = 0, 12.0 / min_face
    while min(h, w) * scale >= 12:
        hs, ws = int(h * scale + 1), int(w * scale + 1)
        a1, b1 = hs - 2, ws - 2
        a2, b2 = math.ceil(a1 / 2) - 2, math.ceil(b1 / 2) - 2
        a3, b3 = a2 - 2, b2 - 2
        m += conv(a1, b1, 3, 10, 3) + conv(a2, b2, 10, 16, 3) + conv(a3, b3, 16, 32, 3) + a3 * b3 * 32 * 6
        scale *= factor
    return m


def dfdc(torch_counts):
    b7 = torch_counts["tf_efficientnet_b7_ns_380_macs"]
    pnet = pnet_pyramid(540, 960)
    mac = 32 * (7 * b7 + pnet)
    return dict(b7_380_mac=b7, b7_600_mac=torch_counts["tf_efficientnet_b7_ns_600_macs"], pnet_mac_per_frame=pnet,
                mac_per_video=mac, flop_per_video=2 * mac,
                input_bits=32 * (960 * 540 * 3 + 380 * 380 * 3) * 8,
                sensor_bits=300 * 1920 * 1080 * 3 * 8)


# ------------------------------------------------------------------ Human time for the clip tasks
def lipread(dur, n_words, view_cap, typing):
    low = 2 * dur + typing
    high = view_cap
    return dict(clip_s=dur, words=n_words, typing_s=typing, low=low, high=high, central=math.sqrt(low * high))


H = {}
H["chars_per_word"] = CPW
H["sample_words"] = words
# LRS: 10x the video duration in total, replays unlimited within it (Chung et al. Sec. 5.2).
H["lrs"] = lipread(lrs_dur, lrs_words, 10 * lrs_dur, type_s(lrs_words))
# LSVSR: up to 10 viewings at half or normal speed, no stated time limit (Shillingford et al. Sec. 5).
H["lsvsr"] = lipread(lsvsr_dur, lsvsr_words, 10 * 2 * lsvsr_dur + type_s(lsvsr_words), type_s(lsvsr_words))
# LRS3: the human figure is LSVSR's, so its protocol is applied to an LRS3 clip.
H["lrs3"] = lipread(lrs3_dur, lrs3_words, 10 * 2 * lrs3_dur + type_s(lrs3_words), type_s(lrs3_words))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--torch-counts", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    R["dfdc"] = dfdc(json.load(open(a.torch_counts)))
    out = dict(compute=R, human=H)
    json.dump(out, open(a.out, "w"), indent=1)
    for k, v in R.items():
        print(k, {kk: (f"{vv:.4g}" if isinstance(vv, float) else vv) for kk, vv in v.items()})
    for k, v in H.items():
        print(k, v if not isinstance(v, dict) else {kk: round(vv, 3) for kk, vv in v.items()})


if __name__ == "__main__":
    main()
