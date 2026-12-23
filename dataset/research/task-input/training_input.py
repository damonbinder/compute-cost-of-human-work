"""Input bits for the skill-acquisition (training) rows.

Writes agent-work/candidates/task-input/training.csv. Every number in that CSV
comes from the constants below, each with its source beside it. Derivations and
the per-row discussion are in dataset/research/task-input/training.md.

Counts made from public files read in memory or streamed (nothing kept):
  --recount-babyberta  AO-CHILDES corpus at the BabyBERTa pinned commit
  --recount-kexercises JetBrains/KExercises parquet (HF datasets-server)
  --recount-gptbert    ltg/babylm-2024-baby-cosmo-fine-{100m,10m} parquet
  --recount-gulordava  colorlessgreenRNNs English train/valid/test + vocab
  --recount-babylm2023 BabyLM 2023 babylm_100M raw (note context only)
Without the flags the script uses the recorded results of those counts.

Conventions (shared brief rules): text 1 bit per character; images
pixels x channels x 8 bits (uint8 before float conversion); frame stacks add
one new frame per agent step; repeated epochs count once.
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
POINTS = ROOT / "dataset" / "points.csv"
OUT = ROOT / "agent-work" / "candidates" / "task-input" / "training.csv"

# ---------------------------------------------------------------- recounts
BABYBERTA_URL = ("https://raw.githubusercontent.com/phueb/BabyBERTa/"
                 "050688b914afd998d44e5101dbecf9e2d0ff7acc/data/corpora/aochildes.txt")
KEX_URL = ("https://huggingface.co/datasets/JetBrains/KExercises/resolve/"
           "refs%2Fconvert%2Fparquet/default/train/0000.parquet")


def recount_babyberta():
    import urllib.request
    b = urllib.request.urlopen(urllib.request.Request(
        BABYBERTA_URL, headers={"User-Agent": "research-script"})).read()
    lines = b.decode("utf-8").split("\n")
    if lines[-1] == "":
        lines = lines[:-1]
    # babyberta/io.py: discard sentence.count(' ') < min_sentence_length-1 (=2)
    el = [s for s in lines if s and s.count(" ") >= 2]
    f = BB_BATCHES * BB_BATCH / BB_EXPANDED
    chars = sum(len(s) for s in el)
    # expected characters of sentences read at least once; k copies per
    # sentence = min(C(n,2),10), n >= word count, so this is a lower bound
    exp = sum(len(s) * (1 - (1 - f) ** min(math.comb(len(s.split()), 2), 10))
              for s in el)
    return len(lines), len(el), chars, exp


def recount_kexercises():
    import io
    import urllib.request
    import pyarrow.parquet as pq
    b = urllib.request.urlopen(urllib.request.Request(
        KEX_URL, headers={"User-Agent": "research-script"})).read()
    t = pq.read_table(io.BytesIO(b)).to_pydict()
    return (len(t["problem"]), sum(len(x) for x in t["problem"]),
            sum(len(x) for x in t["solution"]))


HF_PARQUET = "https://huggingface.co/datasets/{}/resolve/refs%2Fconvert%2Fparquet/default/train/{}.parquet"
GPTBERT_CORPORA = {  # released training corpora named in the GPT-BERT paper's footnote
    "100m": ("ltg/babylm-2024-baby-cosmo-fine-100m", ["0000", "0001"]),
    "10m": ("ltg/babylm-2024-baby-cosmo-fine-10m", ["0000"]),
}
GUL_BASE = "https://dl.fbaipublicfiles.com/colorless-green-rnns/training-data/English/"
BABYLM2023_ZIP = "https://github.com/babylm/babylm.github.io/raw/main/babylm_data.zip"


def _get(url):
    import urllib.request
    return urllib.request.urlopen(urllib.request.Request(
        url, headers={"User-Agent": "research-script"})).read()


def recount_gptbert(which):
    """pretraining/dataset.py and corpus_tokenization/tokenize_corpus.py: each
    document is text.strip(), tokenized whole and split into segments covering
    all of it, so every stripped character is read."""
    import io
    import pyarrow.parquet as pq
    repo, shards = GPTBERT_CORPORA[which]
    docs = chars = 0
    for s in shards:
        col = pq.read_table(io.BytesIO(_get(HF_PARQUET.format(repo, s))), columns=["text"]).column("text")
        for x in col.to_pylist():
            docs += 1
            chars += len(x.strip())
    return docs, chars


def recount_gulordava():
    """src/language_models/dictionary_corpus.py: line.split(); words outside
    vocab.txt become <unk>. Counts characters of in-vocabulary words joined by
    single spaces per line, excluding <eos> and <unk>; also all words."""
    import urllib.request
    vocab = set(_get(GUL_BASE + "vocab.txt").decode("utf-8").split())
    out = {}
    for split in ("train", "valid", "test"):
        inv = allw = 0
        req = urllib.request.Request(GUL_BASE + split + ".txt", headers={"User-Agent": "research-script"})
        with urllib.request.urlopen(req) as fh:
            for raw in fh:
                words = [w for w in raw.decode("utf-8").split() if w not in ("<eos>", "<unk>")]
                if words:
                    allw += sum(map(len, words)) + len(words) - 1
                kept = [w for w in words if w in vocab]
                if kept:
                    inv += sum(map(len, kept)) + len(kept) - 1
        out[split] = (inv, allw)
        print("gulordava", split, out[split], flush=True)
    return out


def recount_babylm2023():
    """Raw characters of the BabyLM 2023 babylm_100M/*.train files (context only;
    ELC-BERT trained on its own preprocessed version)."""
    import io
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(_get(BABYLM2023_ZIP)))
    tot = 0
    for n in z.namelist():
        if "babylm_100M/" in n and n.endswith(".train"):
            tot += sum(len(l.rstrip("\n")) for l in z.read(n).decode("utf-8").split("\n"))
    return tot


# BabyBERTa training schedule (research/babyberta/babyberta.md)
BB_BATCHES = 260_000          # updates to the reported checkpoint
BB_BATCH = 16                 # batch size
BB_EXPANDED = 6_378_072       # expanded (sentence, mask-pattern) examples
# recorded result of recount_babyberta() on 2026-11-25
BB_RAW, BB_ELIGIBLE, BB_CHARS, BB_EXP_READ = 893_989, 723_524, 19_551_451, 19_493_993.98
# recorded result of recount_kexercises() on 2026-11-25
KEX_ROWS, KEX_PROBLEM_CHARS, KEX_SOLUTION_CHARS = 15_000, 6_143_636, 5_356_073

# recorded results of recount_gptbert() on 2026-11-25: (documents, characters)
GPTB_100M_DOCS, GPTB_100M_CHARS = 216_260, 590_981_593
GPTB_10M_DOCS, GPTB_10M_CHARS = 21_933, 59_198_538
if "--recount-gptbert" in sys.argv:
    GPTB_100M_DOCS, GPTB_100M_CHARS = recount_gptbert("100m")
    GPTB_10M_DOCS, GPTB_10M_CHARS = recount_gptbert("10m")

# recorded results of recount_gulordava() on 2026-11-25: characters of
# in-vocabulary words (the released files already carry <unk> for OOV words)
GUL_TRAIN, GUL_VALID, GUL_TEST = 410_234_950, 51_323_573, 51_207_878
if "--recount-gulordava" in sys.argv:
    g = recount_gulordava()
    GUL_TRAIN, GUL_VALID, GUL_TEST = g["train"][0], g["valid"][0], g["test"][0]
# recorded result of recount_babylm2023() on 2026-11-25 (note context, not a row value)
BABYLM2023_RAW_CHARS = 526_240_909
if "--recount-babylm2023" in sys.argv:
    BABYLM2023_RAW_CHARS = recount_babylm2023()

if "--recount-babyberta" in sys.argv:
    BB_RAW, BB_ELIGIBLE, BB_CHARS, BB_EXP_READ = recount_babyberta()
if "--recount-kexercises" in sys.argv:
    KEX_ROWS, KEX_PROBLEM_CHARS, KEX_SOLUTION_CHARS = recount_kexercises()

# ---------------------------------------------------------------- formats
ATARI_PALETTE_FRAME = 210 * 160 * 7   # Mnih 2015 Methods: 210x160, 128-colour palette
FRAME_84_GRAY = 84 * 84 * 8           # 84x84 luminance/grayscale, uint8
FRAME_96_RGB = 96 * 96 * 3 * 8        # 96x96 RGB uint8 (EfficientZero code; MuZero App. F)
FRAME_64_RGB = 64 * 64 * 3 * 8        # DreamerV3 repo configs.yaml atari100k: 64x64, gray False
FRAME_REPEAT = 4                      # action repeat on all Atari rows

rows = {}


def put(pid, **kw):
    rows[pid] = kw


def atari(pid, agent_steps, frame_bits, src, units):
    put(pid, input_type="fixed", input_bits=agent_steps * frame_bits,
        network_input_bits=agent_steps * frame_bits,
        sensor_bits=agent_steps * FRAME_REPEAT * ATARI_PALETTE_FRAME,
        input_evidence="stated_format", units_included=units, source=src)


# DQN: Mnih 2015, 50M agent observations (200M emulator frames), 84x84 Y channel
atari("game-atari-dqn", 50_000_000, FRAME_84_GRAY,
      "https://www.nature.com/articles/nature14236 Methods; research/games-memory/atari-learning.md#dqn-compute",
      "training frames: one new 84x84 luminance frame per agent step; evaluation and validation episodes excluded; rewards negligible")
# EfficientZero: 100k decisions, 96x96 RGB, stack of 4 (retained code config/atari)
atari("game-atari-train-efficientzero", 100_000, FRAME_96_RGB,
      "https://arxiv.org/abs/2111.00210; https://github.com/YeWR/EfficientZero config/atari/__init__.py; research/games-memory/atari-learning.md#efficientzero-compute",
      "training frames: one new 96x96 RGB frame per agent step; evaluation episodes excluded")
# EfficientZero V2: same Atari 100k budget, image pipeline follows EfficientZero
atari("game-atari-train-efficientzerov2", 100_000, FRAME_96_RGB,
      "https://arxiv.org/abs/2403.00564 Appendix (architecture follows EfficientZero); https://github.com/YeWR/EfficientZero config/atari/__init__.py",
      "training frames: one new 96x96 RGB frame per agent step; evaluation episodes excluded")
rows["game-atari-train-efficientzerov2"]["input_evidence"] = "transferred"
# BBF: Dopamine Atari preprocessing, 84x84 grayscale, 100k steps (400k frames)
atari("game-atari-train-bbf", 100_000, FRAME_84_GRAY,
      "https://arxiv.org/abs/2305.19452 (100k steps, 400k frames; Dopamine); research/game-learning/game-learning.md#bbf-compute",
      "training frames: one new 84x84 grayscale frame per agent step; evaluation episodes excluded")
# DreamerV3: Atari100k 400k env frames at repeat 4; 64x64 RGB, no frame stack
atari("game-atari-train-dreamerv3", 100_000, FRAME_64_RGB,
      "https://arxiv.org/abs/2301.04104 Table (Atari100K 400K env steps, repeat 4); https://github.com/danijar/dreamerv3/blob/main/dreamerv3/configs.yaml",
      "training frames: one 64x64 RGB frame per agent step; evaluation episodes excluded")
rows["game-atari-train-dreamerv3"]["input_evidence"] = "transferred"
# MuZero: 20 billion environment frames, repeat 4, 96x96 RGB history of 32
atari("game-atari-train-muzero", 20_000_000_000 // FRAME_REPEAT, FRAME_96_RGB,
      "https://arxiv.org/abs/1911.08265 Appendices F and G (20 billion frames, 96x96 RGB history)",
      "training frames: one new 96x96 RGB frame per agent step; evaluation episodes excluded; past actions self-generated, not counted")

# Space Fortress: 45M steps, 84x84 grayscale, 30 fps, no action repeat
SF_STEPS = 45_000_000  # arXiv 1809.02206 (all agents trained 45M steps)
put("game-spacefortress-train-ppogru-autoturn", input_type="fixed",
    input_bits=SF_STEPS * FRAME_84_GRAY, network_input_bits=SF_STEPS * FRAME_84_GRAY,
    input_evidence="stated_format",
    units_included="training frames: one new 84x84 grayscale frame per step; evaluation games excluded",
    source="https://arxiv.org/abs/1809.02206 Sections 3.2-3.4")

# AlphaGo Zero 40-day run (rule 5: every position observed)
AGZ_GAMES = 29_000_000          # Silver 2017
AGZ_MOVES = 254.555             # research/alphago-training: 0.9*243.95 + 0.1*350
AGZ_EVAL_POS = 3100 * 400 * 243.95   # checkpoint evaluator games x moves
AGZ_POS_BITS = 2 * 19 * 19      # new frame per position: own and opponent stone planes
agz_pos = AGZ_GAMES * AGZ_MOVES + AGZ_EVAL_POS
agz_pos_lo = (AGZ_GAMES + 3100 * 400) * 200   # 200-350 move alternatives in the note
agz_pos_hi = (AGZ_GAMES + 3100 * 400) * 350
put("game-go-alphagozero-40day-training", input_type="variable",
    input_bits=agz_pos * AGZ_POS_BITS, input_bits_low=agz_pos_lo * AGZ_POS_BITS,
    input_bits_high=agz_pos_hi * AGZ_POS_BITS, network_input_bits=agz_pos * AGZ_POS_BITS,
    input_evidence="stated_format",
    units_included="every real game position of self-play and evaluator games, 722 new bits each; MCTS tree positions excluded; all self-generated (rule 5 case)",
    source="https://www.nature.com/articles/nature24270 Methods; research/alphago-training/alphago-training.md")

# Searchless Chess 270M: ChessBench 10M games, ~530M states, 15.3B action-values, 2.67 epochs
CB_STATES, CB_AV, FEN_LEN, ACTIONS, BINS = 530e6, 15.3e9, 77, 1968, 128
UCI_CHARS = 4  # UCI move string length for non-promotion moves
cb_fen = CB_STATES * FEN_LEN
cb_act = CB_AV * UCI_CHARS
cb_lab = CB_AV * math.log2(BINS)
put("game-chess-train-searchless270m", input_type="fixed", input_characters=cb_fen + cb_act,
    input_bits=cb_fen + cb_act + cb_lab, network_input_bits=cb_fen + cb_act + cb_lab,
    input_evidence="stated_format",
    units_included="one pass: each distinct board's 77-character FEN once, each action as a 4-character UCI string, each 128-bin value label at 7 bits",
    source="https://arxiv.org/html/2402.04494v2 Sections 2.1, 2.2, A.1; Table A1")

# Maia (three bins): 400k steps x batch 1024 sampled positions, lc0 112-plane 8x8 input
MAIA_SAMPLES = 400_000 * 1024
MAIA_SAMPLE_BITS = 112 * 64     # alternative, current board only: 13 * 64; released weights: first conv 112x64x3x3 (maia-shapes.json)
for pid in ("game-chess-train-maia1100", "game-chess-train-maia1500", "game-chess-train-maia1900"):
    put(pid, input_type="fixed", input_bits=MAIA_SAMPLES * MAIA_SAMPLE_BITS,
        network_input_bits=MAIA_SAMPLES * MAIA_SAMPLE_BITS, input_evidence="stated_format",
        units_included="sampled training positions x 112 binary 8x8 planes (current board plus history); move and result labels negligible",
        source="https://arxiv.org/abs/2006.01855 Supplement 7.1 and Table 3; research/games-memory/chess.md#maia-compute (112-plane input from released weights)")

# Medical imaging
CXR_TRAIN, CXR_VAL = 89_696, 22_424   # CheXNet v1 Section 3.1, 80/20 of 112,120
CXR_BITS = 224 * 224 * 8              # grayscale radiograph, one distinct channel
put("med-cxr-train-chexnet", input_type="fixed",
    input_bits=(CXR_TRAIN + CXR_VAL) * CXR_BITS, network_input_bits=(CXR_TRAIN + CXR_VAL) * CXR_BITS,
    input_evidence="stated_format",
    units_included="training and validation images once at 224x224, one grayscale channel (replicated to three in the network); augmentation adds nothing; labels negligible",
    source="https://arxiv.org/abs/1711.05225v1 Sections 2 and 3.1")
GUL_N = 128_175                        # Gulshan 2016 development set; 587x587 alternative in the note
put("med-retina-train-gulshan", input_type="fixed",
    input_bits=GUL_N * 299 * 299 * 3 * 8, network_input_bits=GUL_N * 299 * 299 * 3 * 8,
    input_evidence="stated_format",
    units_included="development-set images once at 299x299 RGB, as the compute row; ten ensemble members read the same images once",
    source="https://jamanetwork.com/journals/jama/fullarticle/2588763 Methods; research/medical-learning/medical-learning.md")
EST_N = 127_463                        # Esteva 2017 training split
put("med-skin-train-esteva", input_type="fixed",
    input_bits=EST_N * 299 * 299 * 3 * 8, network_input_bits=EST_N * 299 * 299 * 3 * 8,
    input_evidence="stated_format",
    units_included="training images once, resized to 299x299 RGB; 720-fold augmentation adds nothing",
    source="https://cs.stanford.edu/people/esteva/home/assets/nature_skincancer.pdf Methods")

# Kotlin Kexer: full KExercises dataset (15,000 examples), 4 epochs
put("agen-codexfer-kotlin7b", input_type="fixed",
    input_characters=KEX_PROBLEM_CHARS + KEX_SOLUTION_CHARS,
    input_bits=KEX_PROBLEM_CHARS + KEX_SOLUTION_CHARS,
    input_evidence="counted_from_task_files",
    units_included="one pass over the 15,000 problem+solution texts; GPT-3.5-generated data (helper case listed)",
    source="https://huggingface.co/datasets/JetBrains/KExercises; https://huggingface.co/JetBrains/CodeLlama-7B-Kexer")

# BabyBERTa: AO-CHILDES eligible sentences; 65% of expanded examples read
put("lang-lacq-zorro-babyberta", input_type="fixed", input_characters=BB_CHARS,
    input_bits=BB_CHARS, input_bits_low=round(BB_EXP_READ), input_bits_high=BB_CHARS,
    input_evidence="counted_from_task_files",
    units_included="characters of the 723,524 eligible AO-CHILDES sentences; low is the expected characters of sentences read at least once by step 260k",
    source=BABYBERTA_URL + "; babyberta/io.py at the same commit")

# GPT-BERT: the released BabyCosmoFine corpora are the training sets (paper footnote)
for pid, ch, docs, name in (("lang-lacq-blimp-gptbert100m", GPTB_100M_CHARS, GPTB_100M_DOCS, "100m"),
                            ("lang-lacq-blimp-gptbert10m", GPTB_10M_CHARS, GPTB_10M_DOCS, "10m")):
    put(pid, input_type="fixed", input_characters=ch, input_bits=ch,
        input_evidence="counted_from_task_files",
        units_included=f"one pass over the {docs:,} stripped documents of the released corpus; repeated passes and the duplicated causal/masked copy count once",
        source=f"https://huggingface.co/datasets/ltg/babylm-2024-baby-cosmo-fine-{name}; https://arxiv.org/abs/2410.24159; https://github.com/ltgoslo/gpt-bert pretraining/dataset.py")

# Gulordava LSTM: released English train.txt, read 40 times; valid.txt read every epoch
put("lang-lacq-blimp-lstm", input_type="fixed", input_characters=GUL_TRAIN + GUL_VALID,
    input_bits=GUL_TRAIN + GUL_VALID, input_evidence="counted_from_task_files",
    units_included="training and validation text once, words joined by single spaces, <eos>/<unk> excluded; test set read once at the end is excluded",
    source="https://github.com/facebookresearch/colorlessgreenRNNs/tree/master/data; " + GUL_BASE + "train.txt")

# Code Llama: Table 1 disk sizes and epochs (500B tokens); LCFT data source unstated
CL_CODE_GB, CL_CODE_EP = 859, 2.03
CL_NLC_GB, CL_NLC_EP = 78, 1.39
CL_NL_GB, CL_NL_EP = 3500, 0.01
cl_bytes = (CL_CODE_GB * min(1, CL_CODE_EP) + CL_NLC_GB * min(1, CL_NLC_EP)
            + CL_NL_GB * min(1, CL_NL_EP)) * 1e9
for pid in ("agen-codexfer-codellama7b", "agen-codexfer-codellama34b"):
    put(pid, input_type="fixed", input_characters=cl_bytes, input_bits=cl_bytes,
        input_evidence="stated_format",
        units_included="distinct bytes read: code 859 GB and code-related text 78 GB in full, 1% of 3.5 TB natural language; bytes taken as characters; long-context data assumed inside these sets",
        source="https://arxiv.org/html/2308.12950v3 Table 1")

# Codex: 159 GB of Python, 100B training tokens; epochs not stated
CODEX_BYTES, CODEX_TOKENS = 159e9, 100e9
for pid in ("agen-codexfer-codex300m", "agen-codexfer-codex2p5b", "agen-codexfer-codex12b"):
    put(pid, input_type="fixed", input_bits_low=min(CODEX_BYTES, CODEX_TOKENS * 1),
        input_bits_high=CODEX_BYTES, input_evidence="bounded",
        units_included="distinct Python bytes read: at most the 159 GB dataset, at least 100B tokens x 1 byte per token",
        source="https://arxiv.org/abs/2107.03374 Sections 3.1-3.2")

# ---------------------------------------------------------------- blanks
BLANK = {
    "lang-xfer-eu-latxa70b": ("not countable: released HiTZ/latxa-corpus-v1.1 is a curated version (data removed Feb 2026), lacks Egunkaria, Booktegi and the 500k Pile documents, and is 3.4 GB compressed; source gives 4.17B tokens / 1.22B words", "https://arxiv.org/html/2403.20266v1 Section 3"),
    "lang-xfer-eu-latxa13b": ("not countable: released HiTZ/latxa-corpus-v1.1 is a curated version (data removed Feb 2026), lacks Egunkaria, Booktegi and the 500k Pile documents, and is 3.4 GB compressed; source gives 4.17B tokens / 1.22B words", "https://arxiv.org/html/2403.20266v1 Section 3"),
    "lang-lacq-blimp-elcbert100m": ("corpus public (BabyLM 2023 strict, 700 MB) but trained on the study's own preprocessed version (ftfy and Moses normalization, deduplication, filtering), which was not replicated", "https://arxiv.org/abs/2311.02265"),
    "agen-codexfer-mplt-ocaml1b": ("gated: nuprl/MultiPL-T requires accepting terms; 6.25M tokens per epoch; helper inputs unpublished", "https://arxiv.org/html/2308.09895v6"),
    "agen-codexfer-mplt-ocaml15b": ("gated: nuprl/MultiPL-T requires accepting terms; 6.16M tokens per epoch; helper inputs unpublished", "https://arxiv.org/html/2308.09895v6"),
    "agen-codexfer-mplt-racket15b": ("gated: nuprl/MultiPL-T requires accepting terms; 4.78M tokens per epoch; helper inputs unpublished", "https://arxiv.org/html/2308.09895v6"),
    "lang-xfer-ja-swallow7b": ("not released: the 100B-token sample of the Swallow Corpus (312.1B characters) is not published", "https://arxiv.org/abs/2404.17790 Section 3.2, Appendix A"),
    "lang-xfer-ja-swallow70b": ("not released: the 100B-token sample of the Swallow Corpus (312.1B characters) is not published", "https://arxiv.org/abs/2404.17790 Section 3.2, Appendix A"),
    "lang-xfer-et-llammas-base": ("gated and loosely described: CulturaX requires accepting terms; the sampled subset is not released; up to 5B tokens", "https://arxiv.org/abs/2404.04042"),
    "lang-xfer-ar-acegpt7b-base": ("loosely described: Arabic Text 2022 plus refined CC100/OSCAR/Wikipedia and an English SlimPajama sample, no released snapshot; 30B tokens", "https://arxiv.org/abs/2309.12053 Section 2.2.1"),
    "lang-xfer-ar-acegpt13b-base": ("loosely described: Arabic Text 2022 plus refined CC100/OSCAR/Wikipedia and an English SlimPajama sample, no released snapshot; 10B tokens", "https://arxiv.org/abs/2309.12053 Section 2.2.1"),
    "lang-xfer-pt-sabia7b": ("not public: filtered Portuguese subset of ClueWeb22, a licensed corpus; 7.3B LLaMA tokens per pass", "https://arxiv.org/abs/2304.07880v4 Sections 3.1-3.2"),
    "lang-xfer-pt-sabia65b": ("not public: filtered Portuguese subset of ClueWeb22, a licensed corpus; 7.3B LLaMA tokens per pass", "https://arxiv.org/abs/2304.07880v4 Sections 3.1-3.2"),
    "game-dubey-original-icma3c": ("agent input format for this game unpublished; 4M action inputs", "https://arxiv.org/abs/1802.10217"),
    "game-dubey-retextured-icma3c": ("agent input format for this game unpublished; 4M action inputs", "https://arxiv.org/abs/1802.10217"),
    "game-dota2-train-openaifive": ("15,734 values per hero per timestep stated, but total timesteps and value bit widths unpublished", "https://cdn.openai.com/dota-2.pdf Section 1, Appendix E"),
    "game-sc2-train-alphastar": ("variable-size entity observations; per-step bits and step count not published", "https://doi.org/10.1038/s41586-019-1724-z"),
    "game-mahjong-train-suphx": ("SL logs 44M samples; RL decisions per game unpublished; network input mixes observations with internally computed look-ahead features", "https://arxiv.org/abs/2003.13590 Sections 2.2, 3"),
    "game-diplomacy-train-cicero": ("not released: webDiplomacy dialogue data (12.9M messages) is not public; RL budget unpublished", "https://www.science.org/doi/10.1126/science.ade9097 Supplement"),
    "med-mammo-train-mckinney": ("training-set image count and bit depth not in retained sources", "https://www.nature.com/articles/s41586-019-1799-6; supplement"),
    "med-ecg-train-hannun": ("91,232 records x 6,000 samples (200 Hz, 30 s) but sample bit depth unstated", "https://www.nature.com/articles/s41591-018-0268-3"),
}
for pid, (why, src) in BLANK.items():
    put(pid, input_type="variable" if pid in ("game-dubey-original-icma3c", "game-dubey-retextured-icma3c", "game-mahjong-train-suphx") else "fixed",
        units_included="BLANK: " + why, source=src)

# ---------------------------------------------------------------- write
COLS = ["point_id", "task_id", "input_type", "input_characters", "input_bits",
        "input_bits_low", "input_bits_high", "input_evidence", "network_input_bits",
        "sensor_bits", "units_included", "source"]


def fmt(v):
    if v is None or v == "":
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, int):
        return str(v)
    return f"{v:.6g}" if abs(v) >= 1e7 else f"{round(v)}"


def main():
    pts = list(csv.DictReader(open(POINTS, newline="")))
    done = set()
    for f in OUT.parent.glob("*.csv"):
        if f.name == OUT.name:
            continue
        done |= {r["point_id"] for r in csv.DictReader(open(f, newline=""))}
    scope = [r for r in pts if r["task_category"] == "skill_acquisition" and r["point_id"] not in done]
    missing = [r["point_id"] for r in scope if r["point_id"] not in rows]
    extra = [p for p in rows if p not in {r["point_id"] for r in scope}]
    if missing or extra:
        raise SystemExit(f"scope mismatch: missing {missing}, extra {extra}")
    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        for r in scope:
            d = rows[r["point_id"]]
            w.writerow([r["point_id"], r["task_id"]] + [fmt(d.get(c)) for c in COLS[2:]])
    print(f"wrote {len(scope)} rows to {OUT}")
    for r in scope:
        d = rows[r["point_id"]]
        print(r["point_id"], fmt(d.get("input_bits")), fmt(d.get("input_bits_low")), fmt(d.get("input_bits_high")))


if __name__ == "__main__":
    main()
