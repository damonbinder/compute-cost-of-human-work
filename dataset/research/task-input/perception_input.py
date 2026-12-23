#!/usr/bin/env python3
"""Input size, in bits, of the perception rows of points.csv.

Run from anywhere:

    python3 -B dataset/research/task-input/perception_input.py

Dependencies: Python 3 standard library only. It reads three public source
files in memory at pinned revisions (fm-vision-evals, OmniDocBench, FairLocator;
URLs below) and the per-page OmniDocBench dimensions that
research/omnidocbench/recompute.py wrote to agent-work/derived/omnidocbench/.
Nothing is saved except the candidates CSV. It never writes to the dataset CSVs.

Conversions (shared brief, rules 1-4):
  text: 1 bit per character of the exact text sent;
  images: pixels x channels x bits per channel;
  audio: samples x bits per sample;
  each thing counted once (ten crops of one image, a retried call, ten ensemble
  members reading one image all count the input once).
The derivations and the cases left for a decision are in perception.md.
"""
import ast
import csv
import json
import statistics
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
POINTS = REPO / 'dataset' / 'points.csv'
OUT = REPO / 'agent-work' / 'candidates' / 'task-input' / 'perception.csv'
ODB_DERIVED = REPO / 'agent-work' / 'derived' / 'omnidocbench' / 'calculations.json'
NOTE = 'research/task-input/perception.md'

FMV = ('https://raw.githubusercontent.com/EPFL-VILAB/fm-vision-evals/'
       'a63f9f817972e2123f2c74e0b71a246a783ae987/taskit/')
ODB_SCRIPT = ('https://raw.githubusercontent.com/opendatalab/OmniDocBench/'
              '337cc26965893db3ef53ddc119a6d6bb5bde096f/tools/model_infer/gpt_4o_inf.py')
FAIRLOC = ('https://raw.githubusercontent.com/limenlp/FairLocator/'
           'f9722e9a3315882933b4414a3567256777c48168/Query.py')


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8')


def module_string(src, name, func=None):
    """Value of a string constant `name` at module level or inside `func`."""
    tree = ast.parse(src)
    body = tree.body
    if func:
        body = next(n for n in tree.body
                    if isinstance(n, ast.FunctionDef) and n.name == func).body
    for n in body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == name:
            return ast.literal_eval(n.value)
    raise KeyError(name)


def image_bits(w, h, channels=3, depth=8):
    return w * h * channels * depth


rows = {}  # point_id -> dict of output fields


def put(pid, **kw):
    rows[pid] = kw


# ---------------------------------------------------------------------------
# ImageNet CNNs. One colour 8-bit image per classification.
# ResNet ten-crop (He et al. 2015 sec. 3.4, "standard 10-crop testing" of
# Krizhevsky et al. 2012): image rescaled and centre-cropped to 256x256, then
# four corner and one centre 224x224 crop plus their mirrors. The ten crops
# together cover the 256x256 image once.
RESNET_TENCROP = image_bits(256, 256)
for pid in ('resnet50_imagenet_10crop', 'resnet152_imagenet_10crop'):
    put(pid, type='fixed', bits=RESNET_TENCROP, ev='stated_format',
        net=RESNET_TENCROP, units='one 256x256 RGB 8-bit image (union of ten 224x224 crops)',
        anchor='imagenet-cnns')
# EfficientNet-B7: single 600x600 crop (Tan & Le 2019, Table 2; note imagenet-cnn.md).
put('perc-imagenet-parity-effnet', type='fixed', bits=image_bits(600, 600), ev='stated_format',
    net=image_bits(600, 600), units='one 600x600 RGB 8-bit crop', anchor='imagenet-cnns')
# MobileNetV3-Large: 224x224 (release README checkpoint table).
put('perc-imagenet-parity-mnv3', type='fixed', bits=image_bits(224, 224), ev='stated_format',
    net=image_bits(224, 224), units='one 224x224 RGB 8-bit crop', anchor='imagenet-cnns')

# ---------------------------------------------------------------------------
# GPT-4o on ImageNet (fm-vision-evals). Per batch of 100 images: one system
# prompt carrying the 1,000-label list; per image one user text plus one
# 224x224 PNG (crop_img: short side 224, centre crop 224). The paper picks the
# best of five prompt variants per model without saying which, so the text is
# bounded over the five. The structured-output JSON schema (one property per
# image) is added to the high end only.
cls_src = fetch(FMV + 'tasks/classify.py')
const_src = fetch(FMV + 'utils/data_constants.py')
labels = module_string(const_src, 'IMAGENET_LABELS')
assert len(labels) == 1000 and len(str(labels)) == 13480
ns = {}
fn = next(n for n in ast.parse(cls_src).body
          if isinstance(n, ast.FunctionDef) and n.name == 'system_prompts_cls')
exec(compile(ast.Module(body=[fn], type_ignores=[]), 'classify.py', 'exec'), ns)
BATCH = 100
sys_lens = {k: len(ns['system_prompts_cls'](k, labels, BATCH)) for k in range(1, 6)}
user_mean = statistics.mean(
    len(f"Please identify the class of the image provided. The class has to belong to one of "
        f"the classes specified in the system prompt. Output the answer in a JSON, with key '{i+1}'.")
    for i in range(BATCH))
schema = {'name': 'schema', 'strict': True, 'schema': {
    'type': 'object',
    'properties': {str(k + 1): {'type': 'string', 'description': f'class for image {k}.'}
                   for k in range(BATCH)},
    'required': [str(k + 1) for k in range(BATCH)],
    'additionalProperties': False}}
schema_len = len(json.dumps(schema))
img = image_bits(224, 224)
text_lo = min(sys_lens.values()) / BATCH + user_mean
text_hi = (max(sys_lens.values()) + schema_len) / BATCH + user_mean
IMAGENET_GPT4O = dict(sys_lens=sys_lens, user_mean=user_mean, schema_len=schema_len,
                      text_lo=text_lo, text_hi=text_hi)
put('perc-imagenet-gpt4o', type='fixed', bits=None, lo=img + text_lo, hi=img + text_hi,
    ev='bounded', units='one 224x224 RGB 8-bit PNG; per-image user text; 1/100 of the '
    'system prompt (variant unknown); high end adds 1/100 of the JSON schema',
    anchor='gpt-4o-on-imagenet')

# ---------------------------------------------------------------------------
# Whisper. load_audio (whisper v20230314 audio.py) decodes to 16 kHz mono
# 16-bit PCM (s16le) before float conversion. The encoder input is an 80-bin
# log-mel at 100 frames/s, float32: 80 x 100 x 32 = 256,000 bit/s, the same
# rate as 16,000 x 16. The decoder prompt is special tokens only (no text).
SR, DEPTH = 16000, 16
w30 = 30 * SR * DEPTH
for pid in ('whisper_tiny_en_clean30s', 'whisper_large_v2_clean30s'):
    put(pid, type='fixed', bits=w30, ev='stated_format', net=w30, sensor=w30,
        units='30 s of 16 kHz 16-bit mono audio', anchor='whisper')
w5 = 5 * SR * DEPTH  # the encoder also receives 25 s of zero padding, not counted
put('perc-asr-parity-whisper', type='fixed', bits=w5, ev='stated_format', net=w5, sensor=w5,
    units='5 s of 16 kHz 16-bit mono audio (25 s of zero padding not counted)', anchor='whisper')

# GPT-4o native audio: neither the instruction text nor the audio format is
# published (arXiv 2502.09940 v1 states neither). Blank.
put('perc-asr-gpt4o', type='fixed', bits=None, ev='', units='', anchor='gpt-4o-native-audio')

# ---------------------------------------------------------------------------
# LipNet: 75 frames (3 s at 25 fps) of 100x50 RGB mouth crops (paper sec. 4.1).
lip = 75 * image_bits(100, 50)
put('perc-lipread-lipnet', type='fixed', bits=lip, ev='stated_format', net=lip,
    units='75 frames of 100x50 RGB 8-bit mouth crops', anchor='lipnet')

# ---------------------------------------------------------------------------
# MNIST-type digits: 28x28 8-bit greyscale.
mn = image_bits(28, 28, channels=1)
put('perc-mnist-lenet5', type='fixed', bits=mn, ev='stated_format', net=mn, sensor=mn,
    units='one 28x28 8-bit greyscale digit (the 32x32 frame padding not counted)',
    anchor='mnist-digits')
put('ora-mnist-c-recognition', type='fixed', bits=mn, ev='stated_format', net=mn, sensor=mn,
    units='one 28x28 8-bit greyscale MNIST-C image, read once across five glimpses',
    anchor='mnist-digits')

# ---------------------------------------------------------------------------
# CheXNet: 224x224 network input, ImageNet normalisation (3 channels); the
# ChestX-ray14 release is 1024x1024 8-bit greyscale (Wang et al. 2017 sec. 3).
cx_net = image_bits(224, 224)
cx_sensor = image_bits(1024, 1024, channels=1)
put('perc-cxr-chexnet', type='fixed', bits=cx_net, ev='stated_format', net=cx_net,
    sensor=cx_sensor, units='one 224x224 radiograph at 3 x 8 bit (greyscale replicated)',
    anchor='chexnet')

# Face verification: two images per decision. LFW thumbnails are 250x250 RGB JPEG.
lfw = 2 * image_bits(250, 250)
fn1 = 2 * image_bits(220, 220)  # FaceNet NN1 Table 1, conv1 input 220x220x3
put('perc-faceverif-facenet', type='fixed', bits=fn1, ev='stated_format', net=fn1, sensor=lfw,
    units='two 220x220 RGB 8-bit centre crops of LFW thumbnails', anchor='face-verification')
af = 2 * image_bits(112, 112)  # ArcFace sec. 3.1, aligned 112x112 crops
put('perc-faceverif-arcface', type='fixed', bits=af, ev='stated_format', net=af, sensor=lfw,
    units='two 112x112 RGB 8-bit aligned face crops', anchor='face-verification')

# Inception v3 medical readers: 299x299 RGB. Retina: ten-network ensemble reads one image.
iv3 = image_bits(299, 299)
put('perc-skin-inceptionv3', type='fixed', bits=iv3, ev='stated_format', net=iv3,
    units='one 299x299 RGB 8-bit dermoscopic image', anchor='medical-imaging')
put('perc-retina-dr-inceptionv3', type='fixed', bits=iv3, ev='stated_format', net=iv3,
    units='one 299x299 RGB 8-bit fundus image, read by ten networks, counted once',
    anchor='medical-imaging')
# Mammography: pixel geometry is stated (supplement) but not bit depth. Blank.
put('perc-mammo-deepmind', type='fixed', bits=None, ev='', units='', anchor='mammography')

# ---------------------------------------------------------------------------
# BirdNET: one minute resampled to 48 kHz (analyzer audio.py), 58 overlapping
# 3 s windows read the minute once. The WAV bit depth is not stated. Blank.
put('perc-birdsong-birdnet', type='fixed', bits=None, ev='', units='', anchor='birdnet')

# ECAPA-TDNN: two utterances at the VoxCeleb1 corpus mean 8.2 s (Nagrani et al.
# 2017 Table 1), stored as 16 kHz 16-bit (ibid. sec. 3). 80 MFCCs at 100
# frames/s in float32 is the same bit rate.
ec = round(2 * 8.2 * SR * DEPTH)
put('perc-speakerid-ecapa', type='fixed', bits=ec, ev='transferred', net=ec, sensor=ec,
    units='two 8.2 s clips of 16 kHz 16-bit audio', anchor='ecapa-tdnn')

# ---------------------------------------------------------------------------
# Tesseract: phototest.tif is 640x480 1-bit bilevel (read from the file header
# at the pinned commit; see note). The LSTM reads text-line images normalised
# to height 36 at 8-bit greyscale. Counters of the instrumented run
# (agent-work/derived/ocr/complete-audit.log): the first layer (Ct3,3,16, run
# as a fully connected layer of 16 outputs at every input pixel) made
# 2,173,248 output positions, so 2,173,248 / 16 = 135,828 input pixels; and
# 135,828 / 36 = 3,773 columns. The softmax made 139,305 = 1,255 x 111 outputs,
# consistent with 3,773 columns pooled by 3 per line.
CT_POSITIONS, CT_OUT, HEIGHT = 2173248, 16, 36
ocr_pixels = CT_POSITIONS // CT_OUT
assert ocr_pixels * CT_OUT == CT_POSITIONS and ocr_pixels % HEIGHT == 0
ocr_net = ocr_pixels * 8
ocr_sensor = 640 * 480 * 1
put('perc-ocr-tesseract', type='fixed', bits=ocr_net, ev='exact', net=ocr_net, sensor=ocr_sensor,
    units='135,828 pixels of height-36 8-bit greyscale line images', anchor='tesseract')

# ---------------------------------------------------------------------------
# OmniDocBench, GPT-4o: one call per page = the page JPEG + the PROMPT literal.
# Network side: GPT-4o high detail fits the page in 2048x2048, then scales the
# short side to 768 (never enlarging); the 512 overview is a downscale of the
# same image and is not counted again.
odb_prompt = module_string(fetch(ODB_SCRIPT), 'PROMPT')
pages = json.load(open(ODB_DERIVED))['pages']
assert len(pages) == 290


def high_detail(w, h):
    s = min(1.0, 2048 / max(w, h))
    w, h = w * s, h * s
    s = min(1.0, 768 / min(w, h))
    return int(w * s), int(h * s)


net_pix, sen_pix = [], []
for p in pages:
    hd = high_detail(p['width'], p['height'])
    assert abs(hd[0] - p['high_detail_dimensions'][0]) <= 1 and abs(hd[1] - p['high_detail_dimensions'][1]) <= 1
    net_pix.append(p['high_detail_dimensions'][0] * p['high_detail_dimensions'][1])
    sen_pix.append(p['width'] * p['height'])
odb_net = statistics.mean(net_pix) * 24 + len(odb_prompt)
odb_sensor = statistics.mean(sen_pix) * 24 + len(odb_prompt)
OMNIDOC = dict(prompt_chars=len(odb_prompt), mean_net_pixels=statistics.mean(net_pix),
               mean_page_pixels=statistics.mean(sen_pix))
put('perc-ocr-gpt4o-omnidocbench-en', type='fixed', bits=odb_net, chars=len(odb_prompt),
    ev='counted_from_task_files', net=odb_net, sensor=odb_sensor,
    units='mean over 290 English pages: page image at GPT-4o high-detail size, RGB 8-bit; '
    'prompt text', anchor='omnidocbench')

# ---------------------------------------------------------------------------
# FairLocator, GPT-4o: primary call = Prefix + one Street View JPEG; helper call
# = `magic` instructions + the primary's own response (self-generated, not
# counted). Retries resend the same inputs (counted once). Image size: the four
# Street View images embedded in the paper are 640x537 (fairlocator.md);
# 640x537 fits GPT-4o high detail without rescaling.
q = fetch(FAIRLOC)
prefix = module_string(q, 'Prefix')
magic = module_string(q, 'magic', func='GPT4oExtract')
fl_img = image_bits(640, 537)
fl_chars = len(prefix) + len(magic)
FAIRLOC_D = dict(prefix=len(prefix), magic=len(magic))
put('perc-geolocation-fairlocator-gpt4o', type='fixed', bits=fl_img + fl_chars, chars=fl_chars,
    ev='transferred', net=fl_img + fl_chars, sensor=fl_img + fl_chars,
    units='one 640x537 RGB 8-bit street-view image; primary prompt; helper instructions',
    anchor='fairlocator')

# ---------------------------------------------------------------------------
# Texts counted on image rows with no prompt: input_characters is blank there.
def fmt(x):
    if x is None:
        return ''
    x = round(x)
    return str(x)


with open(POINTS, newline='') as f:
    pts = {r['point_id']: r for r in csv.DictReader(f)}
missing = [p for p in rows if p not in pts]
assert not missing, missing

cols = ['point_id', 'task_id', 'input_type', 'input_characters', 'input_bits', 'input_bits_low',
        'input_bits_high', 'input_evidence', 'network_input_bits', 'sensor_bits',
        'units_included', 'source']
OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, 'w', newline='') as f:
    w = csv.writer(f, lineterminator='\r\n')
    w.writerow(cols)
    for pid, r in rows.items():
        w.writerow([pid, pts[pid]['task_id'], r['type'], fmt(r.get('chars')), fmt(r['bits']),
                    fmt(r.get('lo')), fmt(r.get('hi')), r['ev'], fmt(r.get('net')),
                    fmt(r.get('sensor')), r['units'], f"{NOTE}#{r['anchor']}"])

print('ImageNet GPT-4o text:', json.dumps(IMAGENET_GPT4O))
print('OmniDocBench:', json.dumps(OMNIDOC))
print('FairLocator chars:', json.dumps(FAIRLOC_D))
for pid, r in rows.items():
    print(f"{pid:40s} bits={fmt(r['bits']):>12s} lo={fmt(r.get('lo')):>10s} hi={fmt(r.get('hi')):>10s} "
          f"net={fmt(r.get('net')):>12s} sensor={fmt(r.get('sensor')):>12s}")
print('wrote', OUT, len(rows), 'rows')
