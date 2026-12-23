#!/usr/bin/env python3
"""Input bits of the physical_tasks rows of points.csv (robot, driving, drone rows).

Standard library only. Run from anywhere:

    python3 -B dataset/research/task-input/physical_input.py

Every number is written below with its source beside it; the derivations are in
dataset/research/task-input/physical.md. Writes
agent-work/candidates/task-input/physical.csv and never touches the dataset CSVs.

Conventions (shared brief, 2026-11-25):
- Images: pixels x channels x 8 bits (uint8 before float conversion).
- Each new frame is counted once: a frame stack adds only its new frame.
- Low-dimensional state vectors: values x 32 bits (float32, the dtype the
  policy code feeds the network). The sources do not state a storage width.
- Text: 1 bit per character, counted once per unit of work.
- Values the system computes itself (its previous actions, recurrent state,
  clock phase, quantities derived from its own detector outputs) are excluded.
- input_bits = network_input_bits. sensor_bits is the camera stream at native
  resolution and rate for the same unit, only where the source states it.
"""
import csv
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / 'agent-work' / 'candidates' / 'task-input' / 'physical.csv'
NOTE = 'research/task-input/physical.md'
F32 = 32


def img(h, w, c=3, bits=8):
    return h * w * c * bits


rows = {}


def put(pid, input_type, net, sensor=None, chars=None, units='', src='',
        evidence='stated_format'):
    rows[pid] = dict(
        input_type=input_type,
        input_characters=chars if chars is not None else '',
        input_bits=net if net is not None else '',
        input_evidence=evidence if net is not None else '',
        network_input_bits=net if net is not None else '',
        sensor_bits=sensor if sensor is not None else '',
        units_included=units,
        source=f'{NOTE}; {src}')


# ---------------- ACT / ALOHA (research/new-sources/act.md) ----------------
# Zhao et al. 2023 Sec. IV: four Logitech C922x webcams streaming 480x640 RGB;
# control and data recording at 50 Hz; joint positions of two arms (14).
# Temporal ensembling queries every step: 800 calls (cup), 1000 (shoe).
ACT_CALL = 4 * img(480, 640) + 14 * F32
for pid, calls in [('act_cup_episode', 800), ('act_shoe_episode', 1000)]:
    put(pid, 'fixed', calls * ACT_CALL, sensor=calls * 4 * img(480, 640),
        units=f'{calls} policy calls x (4 RGB 480x640 frames + 14 joint positions)',
        src='research/new-sources/act.md; https://arxiv.org/pdf/2304.13705 Sec. IV')

# ---------------- Cassie (research/robotics-science/cassie.md) ----------------
# 40 Hz; state = 35 proprioceptive + 2 gait parameters + 1 speed command
# (+2 clock phase coordinates, excluded as self-generated). Mean successful run
# 25.9533 s.
CASSIE_T = (26.11 + 24.37 + 27.38) / 3
put('robo-100m-cassie', 'variable', 38 * F32 * 40 * CASSIE_T,
    units='40 Hz x 38 state values (35 proprioceptive, 2 gait, 1 speed command); phase clock excluded',
    src='research/robotics-science/cassie.md; https://arxiv.org/html/2508.03070v1')

# ---------------- Mobile ALOHA (research/robotics-science/mobile-aloha.md) -----
# Three 480x640 RGB cameras, 14 proprioceptive inputs; 1500 steps at 50 Hz;
# one call every 32 steps = 47 calls; 10 warm-up passes reuse the first
# observation and add nothing new.
put('robo-cabinet-aloha', 'fixed', 47 * (3 * img(480, 640) + 14 * F32),
    sensor=1500 * 3 * img(480, 640),
    units='47 policy calls x (3 RGB 480x640 frames + 14 joint values); warm-up passes reuse frame 1',
    src='research/robotics-science/mobile-aloha.md; https://arxiv.org/html/2401.02117v1')

# ---------------- Swift (research/robotics-science/swift.md) -------------------
# Gate detector: 384x384 grayscale at 30 Hz; 5.82 s per normalized lap.
put('robo-drone-swift', 'variable', img(384, 384, 1) * 30 * 5.82,
    units='30 Hz x 384x384 grayscale detector frames; 31-dim policy state excluded (see note)',
    src='research/robotics-science/swift.md; https://rpg.ifi.uzh.ch/docs/Nature23_Kaufmann.pdf')

# ---------------- Dex-Net 2.0: blank (depth image size/bit depth not stated) ----
put('robo-grasp-dexnet', 'fixed', None,
    units='blank: depth sensor resolution and bit depth not stated in the source',
    src='research/robotics-science/dexnet.md; https://arxiv.org/html/1703.09312v1')

# ---------------- ANYmal (research/robotics-science/anymal.md) -----------------
# Miki et al. 2022 Table S3: command 3, body orientation 3, body velocity 6,
# joint position 12, joint velocity 12, height samples 208 at 50 Hz over the
# 78-minute route. Histories (joint pos 36, joint vel 24) excluded centrally;
# joint-target history 24 and CPG phase 13 are self-generated.
ANY_T = 78 * 60
ANY_VALS = 3 + 3 + 6 + 12 + 12 + 208
put('robo-terrain-anymal', 'variable', ANY_VALS * F32 * 50 * ANY_T,
    units='50 Hz x 244 values (36 proprioceptive + 208 height samples) over 4680 s; histories excluded',
    src='research/robotics-science/anymal.md; https://arxiv.org/html/2201.08117v1 Table S3')

# ---------------- Blank: format not published ---------------------------------
put('robo-pick-rt2', 'variable', None,
    units='blank: deployed image resolution not stated (224 px is an assumption in the compute note)',
    src='research/robotics-science/rt2.md')
put('robo-package-helix', 'variable', None,
    units='blank: camera resolution, rate and token count undisclosed',
    src='research/robotics-science/helix.md')
put('robo-binpick', 'fixed', None,
    units='blank: deployed Sparrow sensing undisclosed; compute uses a proxy',
    src='research/robotics-science/sparrow.md')

# ---------------- PR2 towel (research/robotics-science/pr2-towel.md) -----------
# Algorithm input is a crop capped at 2 MP (cap, not a measured size): blank.
# Sensor: 1966 stereo pairs over 50 towels from two 3312x4416 (14 MP) color
# Canon G10 cameras (ICRA 2010 Sec. V).
put('robo-towel-pr2', 'variable', None,
    sensor=1966 / 50 * 2 * img(3312, 4416),
    units='input blank (crop size only capped at 2 MP); sensor = 39.32 stereo pairs of 14 MP RGB per towel',
    src='research/robotics-science/pr2-towel.md; https://people.eecs.berkeley.edu/~pabbeel/papers/Maitin-ShepardCusumano-TownerLeiAbbeel_ICRA2010.pdf Sec. V')

# ---------------- pi0 shirt (research/robotics-science/pi0-shirt.md) -----------
# 80 calls; three cameras at 224x224 (openpi IMAGE_RESOLUTION); 14-dim state.
put('robo-shirt-pi0', 'variable', 80 * (3 * img(224, 224) + 14 * F32),
    units='80 policy calls x (3 RGB 224x224 frames + 14 state values); prompt text unpublished, omitted',
    src='research/robotics-science/pi0-shirt.md; https://github.com/Physical-Intelligence/openpi/blob/main/src/openpi/models/model.py')

# ---------------- Table tennis (research/table-tennis/table-tennis.md) ---------
# Two cameras, raw Bayer crops 512x1024 single channel at 125 Hz (RSS 2023
# Sec. II.B); full sensor 1280x1024. 8 bits per raw sample assumed (unstated).
# LLC: robot joint position 8 values at 50 Hz. Ball state derives from the
# detector (excluded); mocap paddle pose size/rate unstated (omitted).
put('physical-table-tennis-dambrosio2024-minute', 'fixed',
    2 * img(512, 1024, 1) * 125 * 60 + 8 * F32 * 50 * 60,
    sensor=2 * img(1024, 1280, 1) * 125 * 60,
    units='2 cameras x 125 Hz x 512x1024 raw Bayer (8-bit assumed) + 8 joint positions at 50 Hz; mocap paddle pose omitted',
    src='research/table-tennis/table-tennis.md; https://roboticsproceedings.org/rss19/p006.pdf Sec. II.B; https://arxiv.org/html/2408.03906v1')

# ---------------- VIMA (research/vima/vima.md) ---------------------------------
# Two views 128x256 RGB per observation (VIMABench obs_img_size), 1.25 calls;
# prompt: 2 object images x 2 views at 128x256 (placeholder_img_size), text
# template without placeholders. Detector input resized to 667x1333 (Detectron2
# defaults, the compute note's central).
VIMA_TEXT = 'Put the {dragged_obj_1} into the {base_obj}.'.replace(
    '{dragged_obj_1}', '').replace('{base_obj}', '')
VIMA_PROMPT_IMG = 4 * img(128, 256)
put('phys-vima200m-visual-manipulation', 'variable',
    1.25 * 2 * img(667, 1333) + VIMA_PROMPT_IMG + len(VIMA_TEXT),
    sensor=1.25 * 2 * img(128, 256) + VIMA_PROMPT_IMG + len(VIMA_TEXT),
    chars=len(VIMA_TEXT),
    units='1.25 calls x 2 views resized to 667x1333 + 4 prompt images 128x256 + 19 text characters',
    src='research/vima/vima.md; https://github.com/vimalabs/VIMABench/blob/97e0af11e126fd477c9d81eeabfb6c739021c680/vima_bench/tasks/task_suite/base.py')

# ---------------- OpenVLA (research/openvla/openvla.md) ------------------------
# 42.5 calls (mean of the two clips), one 224x224 RGB image each; prompt sent
# every call, counted once.
OVLA_TEXT = 'In: What action should the robot take to put yellow corn on pink plate?\nOut:'
put('phys-openvla-corn-placement-demos', 'variable',
    42.5 * img(224, 224) + len(OVLA_TEXT), chars=len(OVLA_TEXT),
    units='42.5 calls x one RGB 224x224 frame + prompt text once',
    src='research/openvla/openvla.md; https://github.com/openvla/openvla/blob/c8f03f48af692657d3060c19588038c7220e9af9/experiments/robot/openvla_utils.py')

# ---------------- DAVE-2 (research/pilotnet-steering/pilotnet-steering.md) -----
# 66x200x3 (YUV) input at 30 frames/s for 60 s.
put('physical-dave2-steering-minute', 'fixed', img(66, 200) * 30 * 60,
    units='1800 frames x 66x200x3',
    src='research/pilotnet-steering/pilotnet-steering.md; https://arxiv.org/abs/1604.07316')

# ---------------- MonoRace (research/monorace.md) -----------------------------
# Camera 820x616 at 90 Hz, adaptively cropped/resized to 384x384 for GateNet
# (arXiv 2601.15222 l.739-742, 838-841). 3 channels is the compute note's
# central (not stated). Race 16.59 s. G&CNet state excluded (see note).
MR_T = 16.59
put('robo-drone-monorace', 'variable', img(384, 384, 3) * 90 * MR_T,
    sensor=img(616, 820, 3) * 90 * MR_T,
    units='90 Hz x 384x384x3 GateNet crops over 16.59 s; G&CNet state excluded',
    src='research/monorace.md; https://arxiv.org/abs/2601.15222')

# ---------------- SRT-H (research/srt-h.md) ------------------------------------
# HL: one new endoscope frame per second (5 frames 1 s apart, call every 3 s),
#     224x224 RGB; the centered crop of the same frame is not counted again.
# LL: endoscope-left + two wrist images, 224x224 RGB, 1.5 calls/s
#     (1 call/s for the 1/17 grasp share of the procedure).
# Sensor: endoscope left 960x540 + two wrist 640x480, all RGB at 30 FPS.
SRTH = [('robo-cholecystectomy-srth', 317.0, 317.0 * (16 / 17 * 1.5 + 1 / 17 * 1.0)),
        ('robo-clip-artery-first-srth', 18.10, 18.10 * 1.5),
        ('robo-clip-artery-third-srth', 25.00, 25.00 * 1.5),
        ('robo-cut-artery-srth', 19.00, 19.00 * 1.5)]
for pid, T, ll_calls in SRTH:
    put(pid, 'variable', T * img(224, 224) + ll_calls * 3 * img(224, 224),
        sensor=T * 30 * (img(540, 960) + 2 * img(480, 640)),
        units=f'{T:g} s: HL 1 endoscope frame/s + {ll_calls:.3f} LL calls x 3 frames, all 224x224 RGB',
        src='research/srt-h.md; https://arxiv.org/abs/2505.10251v2 Materials and Methods')

# ---------------- Physical Intelligence (research/physical-intelligence/) ------
# Three 448x448 cameras (pi0.6 model card), 2.5 chunks/s, seconds = 3600 /
# successes-per-hour (values from pi_chunk_flops.py). State dim and prompt not
# published: omitted.
PI = [('robo-shirt-flat-pi06', 49.0), ('robo-laundry-fold-pi06', 18.8),
      ('robo-table-bus-pi06', 43.8), ('robo-laundry-pickup-pi06', 101.1),
      ('robo-make-bed-pi06', 24.6), ('robo-laundry-fold-pistar06', 59.9),
      ('robo-laundry-diverse-pistar06', 8.31), ('robo-espresso-pistar06', 28.7),
      ('robo-box-assembly-pistar06', 13.22),
      ('robo-laundry-fold-pi07', 0.979 * 59.9), ('robo-laundry-diverse-pi07', 1.457 * 8.31),
      ('robo-espresso-pi07', 0.963 * 28.7), ('robo-box-build-pi07', 1.457 * 13.22)]
for pid, tph in PI:
    chunks = 3600 / tph * 2.5
    put(pid, 'variable', chunks * 3 * img(448, 448),
        units=f'{chunks:.1f} chunks x 3 RGB 448x448 frames; state and prompt unpublished, omitted',
        src='research/physical-intelligence/physical-intelligence.md; https://website.pi-asset.com/pi06star/PI06_model_card.pdf')

# ---------------- openpilot (research/openpilot/openpilot.md) ------------------
# 20 Hz, 1200 inferences/minute. Each inference adds one new YUV420 frame per
# camera: 6 x 128 x 256 uint8 (MODEL_FRAME_SIZE = 512*256*3/2 bytes,
# selfdrive/modeld/models/driving.h at v0.8); the 12-channel input is two
# frames. Small inputs (float32, ONNX input shapes): desire 8 per inference,
# traffic_convention 2 once, lateral_control_params 2 or action_t 2 per
# inference. Recurrent state, feature buffers and prev_desired_curv are the
# model's own outputs; nav_features (v0.9.4) excluded, see note.
# Sensor: road (and wide) camera frames to modeld, NV12 8-bit (1.5 bytes/px)
# at 20 fps: comma two 1164x874; comma three/3X 1928x1208 (common/
# transformations/camera.py). v0.11.1 and master also run on comma four
# (1344x760), so sensor_bits is blank there.
N = 1200
FRAME = 6 * 128 * 256 * 8
OP = [('physical-lanekeep-openpilot-v08-minute', 1, 0, 1164 * 874),
      ('physical-lanekeep-openpilot-v085-minute', 1, 0, 1164 * 874),
      ('physical-lanekeep-openpilot-v0816-minute', 2, 0, 1928 * 1208),
      ('physical-lanekeep-openpilot-v094-minute', 2, 0, 1928 * 1208),
      ('physical-lanekeep-openpilot-v097-minute', 2, 2, 1928 * 1208),
      ('physical-lanekeep-openpilot-v099-minute', 2, 2, 1928 * 1208),
      ('physical-lanekeep-openpilot-v0111-minute', 2, 0, None),
      ('physical-lanekeep-openpilot-v0111big-minute', 2, 0, None),
      ('physical-lanekeep-openpilot-chestnut-minute', 2, 2, None)]
for pid, cams, extra, px in OP:
    net = N * (cams * FRAME + (8 + extra) * F32) + 2 * F32
    sensor = N * cams * px * 12 if px else None
    put(pid, 'fixed', net, sensor=sensor,
        units=f'1200 inferences x {cams} new 6x128x256 YUV frame(s) + {8 + extra} control floats; traffic convention once',
        src='research/openpilot/openpilot.md; https://github.com/commaai/openpilot/blob/v0.8/selfdrive/modeld/models/driving.h')

# ---------------- BEHAVIOR (research/behavior/behavior.md) ---------------------
# Three 224x224 RGB cameras (report App. B), 23-D proprioception, 1.5 cycles
# per robot-second, episode = mean demonstration duration (the row's central).
BEH = [('robo-popcorn-behavior-rlc', 107.9), ('robo-hotdogs-behavior-rlc', 304.8),
       ('robo-bacon-behavior-rlc', 256.0), ('robo-radio-behavior-rlc', 71.7),
       ('robo-boxes-storage-behavior-rlc', 486.5)]
for pid, T in BEH:
    cycles = 1.5 * T
    put(pid, 'variable', cycles * (3 * img(224, 224) + 23 * F32),
        units=f'{cycles:.2f} cycles x (3 RGB 224x224 frames + 23 state values)',
        src='research/behavior/behavior.md; https://arxiv.org/abs/2512.06951 App. B')


# ---------------- write ----------------
with open(REPO / 'dataset' / 'points.csv', newline='') as f:
    scope = [r for r in csv.DictReader(f) if r['task_category'] == 'physical_tasks']
done = set()
for p in (REPO / 'agent-work' / 'candidates' / 'task-input').glob('*.csv'):
    if p.name == OUT.name:
        continue
    with open(p, newline='') as f:
        done |= {r['point_id'] for r in csv.DictReader(f)}
scope = [r for r in scope if r['point_id'] not in done]
missing = [r['point_id'] for r in scope if r['point_id'] not in rows]
extra = set(rows) - {r['point_id'] for r in scope}
assert not missing and not extra, (missing, extra)

COLS = ['point_id', 'task_id', 'input_type', 'input_characters', 'input_bits',
        'input_bits_low', 'input_bits_high', 'input_evidence', 'network_input_bits',
        'sensor_bits', 'units_included', 'source']
with open(OUT, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=COLS)
    w.writeheader()
    for r in scope:
        d = dict(point_id=r['point_id'], task_id=r['task_id'], input_bits_low='',
                 input_bits_high='', **rows[r['point_id']])
        for k in ('input_bits', 'network_input_bits', 'sensor_bits'):
            if d[k] != '':
                d[k] = f'{float(d[k]):.6g}'
        w.writerow(d)
        print(f"{d['point_id']:<48} {d['input_type']:<9} {d['input_bits'] or '-':>12} {d['sensor_bits'] or '-':>12}")
print(f'{len(scope)} rows -> {OUT}')
