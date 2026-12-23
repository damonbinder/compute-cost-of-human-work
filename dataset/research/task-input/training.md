# Input bits for the training rows

*Created 2026-11-25 15:15.*

These are the 46 `skill_acquisition` rows not covered by the other task-input notes. For a training row the input is what the system read during the training the row covers: the training set once (repeated epochs count once), or the environment observations an RL agent received. The starting model's earlier training is outside the row. Every number below is produced by [training_input.py](training_input.py).

Twenty-five rows have a value and twenty-one are blank. Where a training corpus is public, ungated and under about 2 GB, its characters are counted directly, with the filtering the training code applies. The blank text rows are corpora that are gated, unreleased, too large or not fully released, only loosely described, or (ELC-BERT) public but preprocessed by the study in a way not replicated here. No characters-per-token ratio is used anywhere.

## Text corpora with a character or byte count

**Code Llama 7B and 34B.** [Rozière et al. (2023)](https://arxiv.org/html/2308.12950v3), Table 1, gives the 500B-token mix by disk size and epochs. The mix is code at 859 GB and 2.03 epochs, code-related natural language at 78 GB and 1.39 epochs, and general natural language at 3.5 TB and 0.01 epochs. The first two sets are read in full, and 1% of the third, so the distinct data read is 859 + 78 + 35 = 972 GB, or 9.72e11 bytes. Bytes are taken as characters. That slightly overstates characters for non-ASCII text, and the source gives bytes only. The long-context stage (6B tokens for 7B, 11B for 34B) names no separate dataset and is assumed to draw from these sets. Both sizes trained on the same mix, so both rows get the same figure. The hand example's 5.06e11 is a token count, including the repeated epochs and the long-context stage. It is not the size of the data.

**Codex 300M, 2.5B, and 12B.** [Chen et al. (2021)](https://arxiv.org/abs/2107.03374), Section 3.1, gives a final dataset of 159 GB of Python. Training ran for 100B tokens, and the paper states no epoch count. The distinct text read is at most the 159 GB dataset. It is also at least 100B tokens × 1 byte, because a byte-level BPE token covers at least one byte. These rows are `bounded` at 1.0e11 to 1.59e11, with no central. Fixing a central value needs the dataset's tokens-per-byte, which the paper does not give.

**Kotlin Kexer (CodeLlama-7B).** The [model card](https://huggingface.co/JetBrains/CodeLlama-7B-Kexer) says the run used the 15K examples of [KExercises](https://huggingface.co/datasets/JetBrains/KExercises) for 4 epochs. The dataset's parquet, read in memory, has 15,000 rows, 6,143,636 characters of `problem` and 5,356,073 of `solution`, so **11,499,709 characters** in total (`counted_from_task_files`). The card's ~3.5M tokens corresponds to 3.3 characters per token, but that ratio is not used. GPT-3.5 generated this data.

**BabyBERTa.** The corpus is `aochildes.txt` at the [pinned commit](https://github.com/phueb/BabyBERTa/tree/050688b914afd998d44e5101dbecf9e2d0ff7acc) (21,457,727 bytes, 893,989 lines). `io.py` keeps lines with at least two spaces, which leaves 723,524 sentences and reproduces the compute note's count. Those sentences hold **19,551,451 characters**. Training stops at 260,000 batches of 16, which is 65.2% of the 6,378,072 expanded (sentence, mask-pattern) examples. Each sentence has at least min(C(words,2),10) ≥ 3 copies, so with a random shuffle the expected characters read at least once are at least 19,493,994. That figure is the low and the full eligible corpus is the central. The spread comes from the unrecorded shuffle.

**GPT-BERT base and small.** The paper's footnote names the released training corpora, [ltg/babylm-2024-baby-cosmo-fine-100m](https://huggingface.co/datasets/ltg/babylm-2024-baby-cosmo-fine-100m) and [-10m](https://huggingface.co/datasets/ltg/babylm-2024-baby-cosmo-fine-10m). Each is a 1:1:1 mix of BabyLM 2024, FineWeb-Edu and Cosmopedia. The [training code](https://github.com/ltgoslo/gpt-bert) strips each document, tokenizes it whole and cuts it into segments that cover the whole document. Over 15,625 steps every segment is read many times, and each is counted once. The 100M corpus has 216,260 documents and **590,981,593 characters**. The 10M corpus has 21,933 documents and **59,198,538 characters**. The parquet conversions are read in memory. The duplicated copy that GPT-BERT uses for its causal and masked objectives is the same text, so it adds nothing.

**Gulordava LSTM.** The [released English corpus](https://github.com/facebookresearch/colorlessgreenRNNs/tree/master/data) is `train.txt` (445 MB), `valid.txt` and `test.txt`, plus `vocab.txt`. `dictionary_corpus.py` splits each line on whitespace and maps out-of-vocabulary words to `<unk>`. The released files already carry `<unk>`, so every remaining word is in the vocabulary. The count is the words of each line joined by single spaces, excluding `<eos>` and `<unk>`. That gives 410,234,950 characters for train and 51,323,573 for validation. Validation is read every epoch and selects the model, so it is included, as with CheXNet: **461,558,523 characters**. Including the test set, read once at the end, would give 512,766,401.

## Text corpora not counted (blank)

| Row | Why blank | What the source gives |
|---|---|---|
| ELC-BERT base | Public but not replicated. The training text is the study's own preprocessed version of BabyLM 2023 strict: [preprocess/](https://github.com/ltgoslo/elc-bert/tree/36735c9fac5def145635d80ec82d8b560b5cf865/preprocess) applies ftfy and Moses punctuation normalization, per-source filtering and deduplication, and truncates sentences longer than 126 tokens. Reproducing it needs the study's pipeline. The raw `babylm_100M/*.train` files hold 526,240,909 characters, for context only. | 100M words |
| Latxa 13B, 70B | The released corpus is not the training set. [HiTZ/latxa-corpus-v1.1](https://huggingface.co/datasets/HiTZ/latxa-corpus-v1.1) is ungated, but since February 2026 it is a curated version with data removed. It omits Egunkaria, Booktegi and the 500k Pile documents, and at 3.4 GB compressed it is over the size limit. | 4.17B Llama 2 tokens (1.22B words) Basque + 0.9B Pile tokens, about 2 epochs ([Etxaniz et al. (2024)](https://arxiv.org/html/2403.20266v1) §3) |
| Swallow 7B, 70B | Not released. The 100B-token sample of the Swallow Corpus is not published. | 100B tokens, 90% Japanese, from a 312.1B-character corpus ([Fujii et al. (2024)](https://arxiv.org/abs/2404.17790)) |
| Llammas-base | Gated and loosely described. CulturaX requires accepting terms, and the sampled subset is not released. | up to 5B tokens, 75% Estonian by documents ([Kuulmets et al. (2024)](https://arxiv.org/abs/2404.04042)) |
| AceGPT 7B, 13B | Loosely described, with no released snapshot. The data is Arabic Text 2022 plus refined CC100, OSCAR and Wikipedia, and an English SlimPajama sample. | 30B tokens (19.2B Arabic, 10.8B English); 10B tokens (6B, 4B) ([Huang et al. (2023)](https://arxiv.org/abs/2309.12053) §2.2.1) |
| Sabiá 7B, 65B | Not public. The data is a filtered Portuguese subset of ClueWeb22, which is a licensed corpus. | 7.3B LLaMA tokens per pass, 10.4B trained ([Pires et al. (2023)](https://arxiv.org/abs/2304.07880v4)) |
| MultiPL-T OCaml 1B, OCaml 15B, Racket 15B | Gated. nuprl/MultiPL-T requires accepting terms. | 6.25M, 6.16M, and 4.78M tokens per epoch ([Cassano et al. (2024)](https://arxiv.org/html/2308.09895v6)) |
| Cicero | Not released. The webDiplomacy dialogue data is not public, and the RL budget is unpublished. | 12,901,662 messages from 40,408 games ([Bakhtin et al. (2022)](https://www.science.org/doi/10.1126/science.ade9097)) |

## Reinforcement learning on Atari and Space Fortress

All rows count the frames the agent received during training. A frame stack adds one new frame per agent step, and all frames are uint8. `sensor_bits` counts every emulator frame (agent steps × 4 for action repeat) at 210×160 with the 128-colour palette, so 7 bits per pixel, as [Mnih et al. (2015)](https://www.nature.com/articles/nature14236) states the console output. Read as the RGB arrays that Gym returns instead, the sensor figures are 24/7 ≈ 3.43 times larger. Rewards are a scalar per step and negligible. Evaluation episodes are not counted. Their size exists only as an assumed allowance in the compute notes, and adding it would raise DQN by about half (27M validation observations) and the others by less.

| Row | Agent steps | Network frame | Network input bits | Sensor bits |
|---|---:|---|---:|---:|
| DQN | 50,000,000 | 84×84 luminance | 2.8224e12 | 4.704e13 |
| EfficientZero | 100,000 | 96×96 RGB (code config, `gray_scale` false) | 2.21184e10 | 9.408e10 |
| EfficientZero V2 | 100,000 | 96×96 RGB, transferred from EfficientZero, which its appendix says it follows | 2.21184e10 | 9.408e10 |
| BBF | 100,000 | 84×84 grayscale (Dopamine) | 5.6448e9 | 9.408e10 |
| DreamerV3 | 100,000 | 64×64 RGB, no stack ([current repo config](https://github.com/danijar/dreamerv3/blob/main/dreamerv3/configs.yaml) `atari100k`; the paper does not state it, so `transferred`) | 9.8304e9 | 9.408e10 |
| MuZero | 5,000,000,000 (20B frames / 4) | 96×96 RGB ([Schrittwieser et al. (2020)](https://arxiv.org/abs/1911.08265) App. F) | 1.10592e15 | 4.704e15 |
| Space Fortress PPO-GRU | 45,000,000, no action repeat | 84×84 grayscale ([Agarwal et al. (2018)](https://arxiv.org/abs/1809.02206) §3.2) | 2.54016e12 | — |

DQN's 50M is the paper's count of training "frames", which the compute note reads as agent observations, with 200M emulator frames. The current DreamerV3 config differs from the paper's run in train ratio and step count, so its image size is a transfer. The Dubey platform-game rows are blank because the paper publishes no input format for its agent. The compute row's 42×42×4 is borrowed from ICM's configuration for other games. At that format, 4M steps × 42×42×8 bits would give 5.6e10, but that figure is not asserted.

## Board and card games

**AlphaGo Zero, 40-day run.** The figure counts every real game position and excludes positions inside the search tree, which are self-generated. Each position adds two new 19×19 binary planes (own and opponent stones), which is 722 bits. Self-play contributes 29M games × 254.555 moves, using the compute note's game-length reconstruction. Checkpoint evaluation contributes 3,100 × 400 × 243.95 positions. Together that is 7.685e9 positions and **5.548e12 bits**. The low and high, 4.37e12 and 7.64e12, use the note's 200-move and 350-move alternatives. Every position results from the system's own moves.

**Searchless Chess 270M.** [Ruoss et al. (2024)](https://arxiv.org/html/2402.04494v2) train on about 530M distinct board states from 10M games, carrying 15.3B action-values, for 2.67 epochs. Counted once, the input has three parts:

- Each state's FEN padded to 77 characters: 4.081e10 bits.
- Each action as a 4-character UCI string: 6.12e10 bits.
- Each value label as one of 128 bins, at 7 bits: 1.071e11 bits.

The total is **2.091e11 bits**, with 1.020e11 of it text characters. Treating each action as a categorical index among 1,968 instead (10.94 bits) would give 3.15e11.

**Maia 1100, 1500, and 1900.** Each bin trains for 400,000 steps at batch 1,024, which is 4.096e8 sampled positions from 12M games. The input is lc0's 112 binary 8×8 planes per position (the released weights' first convolution is 112×64×3×3), so 7,168 bits per sample and **2.936e12** per run. Positions are sampled at a rate of 1/32 as the games stream past. Two samples from the same game seldom fall within the history window, so a sample's history planes are mostly not read anywhere else, and the full 112 planes are counted. Counting only the 13 current-board planes would give 3.41e11. Move and result labels add about 13 bits per sample, which is negligible.

**Blank.** For OpenAI Five, the paper states 1,200 categorical and 14,534 continuous values per hero per timestep. It does not state the total timesteps or the stored width of each value. A conditional figure from the blog's 45,000 years, at 7.5 steps per second for ten heroes, would be about 1.1e14 hero-observations of 15,734 values each, which is not asserted. AlphaStar's observations are variable-length entity lists, with no published per-step size and only a derived step count. For Suphx, the supervised logs hold 44M samples and the network input is D×34 binary channels. Those channels mix observed tiles with look-ahead features the system computes itself, and the RL decisions per game are estimates.

## Medical imaging

| Row | Images | Network input | Bits |
|---|---:|---|---:|
| CheXNet (v1) | 89,696 train + 22,424 validation | 224×224, one grayscale channel | 4.5006e10 |
| Gulshan | 128,175 | 299×299 RGB | 2.7502e11 |
| Esteva | 127,463 | 299×299 RGB (Methods: "resize each image to 299 × 299") | 2.7349e11 |

Augmentation, Esteva's 720-fold included, re-presents the same image and adds nothing. CheXNet's grayscale image is copied into three channels and counted once. Its validation images reached the network every epoch, so they are included. Training images alone give 3.6006e10. Gulshan's ten ensemble members read the same images, which are counted once. The inference note flags that Gulshan's input may have been 587×587, which would give 1.0600e12. None of the three papers states the original file resolutions, so `sensor_bits` is blank.

**Blank.** For McKinney, the supplement gives network crops (4096×3328 for the breast model) but neither the training-set image count nor the bit depth, and the Nature page sits behind a login redirect. For Hannun, the data are 91,232 records × 6,000 samples (200 Hz for 30 seconds), which is 5.47e8 samples, but the sample bit depth is not stated.

## Per-row table

| Row | Type | Characters | Bits | Low | High | Evidence |
|---|---|---:|---:|---:|---:|---|
| game-atari-dqn | fixed | | 2.8224e12 | | | stated_format |
| game-atari-train-efficientzero | fixed | | 2.21184e10 | | | stated_format |
| game-atari-train-efficientzerov2 | fixed | | 2.21184e10 | | | transferred |
| game-atari-train-bbf | fixed | | 5.6448e9 | | | stated_format |
| game-atari-train-dreamerv3 | fixed | | 9.8304e9 | | | transferred |
| game-atari-train-muzero | fixed | | 1.10592e15 | | | stated_format |
| game-spacefortress-train-ppogru-autoturn | fixed | | 2.54016e12 | | | stated_format |
| game-go-alphagozero-40day-training | variable | | 5.548e12 | 4.367e12 | 7.642e12 | stated_format |
| game-chess-train-searchless270m | fixed | 1.0201e11 | 2.0911e11 | | | stated_format |
| game-chess-train-maia1100, 1500, 1900 | fixed | | 2.936e12 | | | stated_format |
| med-cxr-train-chexnet | fixed | | 4.5006e10 | | | stated_format |
| med-retina-train-gulshan | fixed | | 2.7502e11 | | | stated_format |
| med-skin-train-esteva | fixed | | 2.7349e11 | | | stated_format |
| agen-codexfer-codellama7b, 34b | fixed | 9.72e11 | 9.72e11 | | | stated_format |
| agen-codexfer-codex300m, 2p5b, 12b | fixed | | | 1.0e11 | 1.59e11 | bounded |
| agen-codexfer-kotlin7b | fixed | 11,499,709 | 11,499,709 | | | counted_from_task_files |
| lang-lacq-zorro-babyberta | fixed | 19,551,451 | 19,551,451 | 19,493,994 | 19,551,451 | counted_from_task_files |
| lang-lacq-blimp-gptbert100m | fixed | 590,981,593 | 590,981,593 | | | counted_from_task_files |
| lang-lacq-blimp-gptbert10m | fixed | 59,198,538 | 59,198,538 | | | counted_from_task_files |
| lang-lacq-blimp-lstm | fixed | 461,558,523 | 461,558,523 | | | counted_from_task_files |
| 21 rows above listed as blank | | | | | | |
