# Task input size: games rows

*Created 2026-11-25 15:20.*

This note covers the 54 `games` rows of `points.csv` other than ARC-AGI-3 (see `arc-agi-3.md`). `games_input.py` produces every number below. Text counts at one bit per character, images at pixels × channels × 8, a binary board plane at one bit per point. Each thing counts once, and positions a search generates and the model's own outputs fed back are excluded.

Filled: 26 rows, 11 with a central value and 15 bounded only (AlphaZero, 13 BALROG runs, Portal). Blank: 28 rows, each for a reason given in its section.

## DQN Atari

[Mnih et al. (2015)](https://deepmind-media.storage.googleapis.com/dqn/DQNNaturePaper.pdf), Methods. The emulator produces 210×160 frames with a 128-colour palette at 60 Hz. The agent acts on every fourth frame. Preprocessing takes the luminance of the max of two consecutive frames, rescales it to 84×84, and stacks the last four. A stack adds only one new frame per decision.

- Network input over one minute: 60 × 60 / 4 = 900 decisions × 84 × 84 × 8 = **50,803,200 bits**.
- Sensor over one minute: 3,600 frames × 210 × 160 × 7 bits (log₂ 128) = **846,720,000 bits**. At 24-bit RGB it would be 2.90 × 10⁹.

Random actions under ε = 0.05 skip the forward pass, but their frames still enter later stacks, so all 900 frames reach the network. The same figure applies to Pong and Breakout.

## AlphaGo Zero

[Silver et al. (2017)](https://www.nature.com/articles/nature24270), Methods, Neural network architecture. The input is 17 binary 19×19 planes: 8 history steps × 2 colours, plus a constant side-to-move plane. That gives 19 × 19 × 17 = **6,137 bits** for one move, on all three rows. Under 1,600-simulation search the leaves are self-generated and do not count. The root position alone, as a ternary board, would carry 361 × log₂ 3 ≈ 572 bits.

## AlphaZero

[Silver et al. (2017), arXiv:1712.01815](https://arxiv.org/abs/1712.01815), Table S1. The input is 119 planes of 8×8. Of these, 8 × 14 = 112 are history planes (12 piece + 2 repetition), 1 is colour and 4 are castling, all binary, for 117 × 64 = 7,488 bits. The other two planes are integers broadcast over the board: the total move count and the no-progress count. The paper does not give their bit depth, so the row is bounded:

- low: both at 7 bits, the minimum the 0–100 no-progress count needs: 7,488 + 2 × 64 × 7 = **8,384 bits**;
- high: both at 32-bit integers: 7,488 + 2 × 64 × 32 = **11,584 bits**.

The 4.8 × 10⁶ search positions per decision are self-generated. A FEN of the root is roughly 50–60 characters.

## Maia-1500

Maia uses lc0's classic 112-plane input. In lc0 v0.26.0 `src/neural/encoder.cc` the planes are 8 × 13 binary history planes, 4 castling planes, a side-to-move plane, a rule-50 plane holding the integer ply count, a zero plane and an all-ones plane. lc0 stores each plane as a 64-bit mask plus one float value. At one bit per square for the 111 binary planes and 7 bits per square for the rule-50 count (0–100), the input is 111 × 64 + 64 × 7 = **7,552 bits**. lc0's native in-memory form, 112 × (64 + 32), would be 10,752 bits.

## PIGEON

The [author code](https://github.com/LukasHaas/PIGEON/tree/561f7edf4f61d61d2862f2947a8f8b68892bfcfc), `models/super_guessr.py`, reshapes each panorama into four 3×336×336 CLIP inputs. That gives 4 × 336 × 336 × 3 × 8 = **10,838,016 bits** per guess. The bot captures four browser screenshots (`captureVisibleTab`, window resized to 921×1000). The viewport and device pixel ratio are not recorded, so `sensor_bits` is blank. The window size gives an upper bound of 4 × 921 × 1000 × 24 = 8.8 × 10⁷ bits.

## Searchless Chess 270M

The network sees each position as a fixed 77-character FEN encoding: side 1, board 64, castling 4, en passant 2, halfmove 3, fullmove 3. It then scores every legal action against that encoding. The position counts once per solver decision, whatever the number of legal actions. The opponent's replies reach the network inside the next position.

There are 2.3251 solver moves per puzzle over the 10,000 puzzles, from the benchmark's `puzzles.csv`. An attempt stops at the first wrong move. With the per-decision accuracy of 0.979859 calibrated in `searchless-chess.md#compute`, the expected decisions per attempt are 2.2839. The input is therefore 77 × 2.2839 = **175.86 bits** (`counted_from_task_files`). The standard FEN of the given puzzle position averages 52.7 characters.

## Stockfish 13

The engine reads UCI text. The native log of the local runs holds every command sent. Each attempt counts the following:

- `ucinewgame` and `isready`;
- the first `position fen <start> moves <whole game>` command in full;
- for each later decision, only the opponent's reply appended to that command, since the solver's own previous move, also appended, is self-generated;
- each `go nodes N`;
- a newline per command.

The mean over 1,000 attempts is **438.77 bits** at 2,500 nodes and **444.53 bits** at 32,000 nodes (`exact`). Counting every re-sent command in full would give 869.0 and 949.6. The once-per-process setup (`uci`, seven `setoption` lines, `isready`) is shared by 1,000 attempts. It adds well under one character per attempt and is excluded. The NNUE evaluates only search positions, which are self-generated, so `network_input_bits` is blank. A HalfKP encoding of each root would be 2 × 41,024 binary features. A decision's FEN averages 50.6 characters.

## GPT-3.5 Turbo Instruct

The 180 clean games of the [chess_gpt_eval log](https://github.com/adamkarvonen/chess_gpt_eval/blob/9c704987b2b45c363a22a2fedb6bbee8fd31c441/logs/games.csv) are rebuilt as in `gpt35-chess/workload_review.py`. The prompt for each of the 4,823 window moves is the PGN header plus the move list up to that move. Retries resend the identical prompt and count once. The mean prompt is **648.36 characters** (`exact`). Leaving out the model's own earlier moves, which are its outputs fed back, gives 561.14.

## BALROG Crafter

The [episode CSVs](https://github.com/balrog-ai/experiments/tree/32574bb7d41256e2726899586ca1468a91cfc49f/submissions) log one row per step. Each row holds the long-term observation text ("You see … You face …", with any invalid-action notice prepended) that the environment returned after that step's action (`balrog/evaluator.py`). The prompt builder (`balrog/prompt_builder/history.py`, BALROG b7afe79) re-sends a 16-observation window each call. Every observation counts once. Per episode:

- **Fixed, counted once:** the instruction prompt (1,732 characters, 1,733 before harness 4dfee35), the agent's suffix (naive 145, robust-CoT 238), the message labels (37), and for the vision runs "Image observation provided." (28).
- **Counted from the CSV:** every logged observation except the last, which follows the final action and is never sent.
- **Bounded from the format** (`balrog/environments/crafter/env.py`):
  - the status-and-inventory text sent with every call, which is not logged: 92 characters at least and 253 at most;
  - the reset observation, which is not logged: 0 to 636 characters.
- **Vision runs:** one 256×256×3 8-bit frame per call, 1,572,864 bits each.

The pre-release harness behind the 2024-11-03 Claude 3.5 Sonnet vision run logs its columns in another order, and its code is not public. Its bounds therefore take the last row as unsent at the low end and sent at the high end. `game-balrog-crafter-deepseekr1` is blank: that submission publishes episode JSONs but no CSVs.

The status/inventory bound is the whole width of the range. A tighter figure would need the inventory at every step, which the logs do not record.

## Portal

The sanitized session export (`cozyblaze/portal-agent` at 31311b8f, scanned in `portal-astra.md`) gives two text figures: 184 characters of user messages and 581,837 characters of tool-result text. It also gives 3,262 screenshots, 2,571 at 1280×720 and 691 reduced by the controller to 640×360.

- Images as sent: 2,571 × 1280 × 720 × 24 + 691 × 640 × 360 × 24 = **60,687,360,000 bits**, recorded as `network_input_bits`.
- Images at the 1280×720 backbuffer: **72,150,220,800 bits**, recorded as `sensor_bits`.
- `input_bits_low` = images as sent + 582,021 text characters = **60,687,942,021 bits**.

The export strips the host prompts and tool definitions and omits 19,535 of 26,460 records. The text is therefore a lower bound, and no upper bound is given. The text is under 0.001% of the total.

## Gran Turismo

These are numeric state vectors with no published storage format. Fuchs et al. give 32 values at 60 Hz, which is 115,200 values a minute. The two GT Sophy rows rest on reconstructed input counts (568 for the time trial, about 640 for racing) at 10 Hz. At 32-bit floats these would be 3.7 × 10⁶, 1.2 × 10⁷ and 2.1 × 10⁷ bits, but no source states the bit depth. All three rows are blank.

## AlphaStar

Each observation mixes up to 512 entities of about 1,856 one-hot and scalar features, 128×128 minimap layers, and scalars. The features are listed in `detailed-architecture.txt` in the paper's [supplementary archive](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41586-019-1724-z/MediaObjects/41586_2019_1724_MOESM2_ESM.zip). No per-feature bit depth is available, so the row is blank. The agent also chooses its own observation timing, so `input_type` is `variable`.

## FAIR negotiation

The input is 6 context integers plus the human partner's utterances. The paper gives only turn and word-count summaries (5.3 or 7.2 turns, 7.6 words a turn). No human-evaluation transcripts are published, so both rows are blank.

## Pokemon Crystal

The source gives only a 1.88 × 10⁹ token total and 24,178 turns. No prompts or screenshots survive (the replay service returns 404). Blank.

## Factorio

The only evidence is the operator's X posts with cost and turn figures. There is no transcript. Blank.

## Kaggle Game Arena

The prompt template is published (`game_arena` `NO_LEGAL_ACTIONS`): FEN, move list and a fixed instruction. The version-1 games behind all nine rows are not, so the per-move FEN and move list cannot be rebuilt. The version-2 replay archive behind `game-arena.md` now returns 404 at `kaggle.com/api/v1/datasets/download/kaggle/chess-text-gameplay`, so no transfer is possible either. Blank.

## TextQuests

Only token totals are published (Table 5). The feelies and InvisiClues are public, but the game observations depend on the run. Blank.

## Kerbal Space Program

Vals publishes scores and cost, with no transcripts. Blank.

## Per-row table

| point_id | input_type | input_bits | low | high | evidence |
|---|---|---:|---:|---:|---|
| dqn_pong_minute, dqn_breakout_minute | fixed | 50803200 | — | — | stated_format |
| game-go-alphagozero-1600, -40block-policy, -40block-1600 | fixed | 6137 | — | — | stated_format |
| game-chess-alphazero | fixed | — | 8384 | 11584 | bounded |
| game-chess-move-maia | fixed | 7552 | — | — | stated_format |
| perc-geoguessr-pigeon | fixed | 10838016 | — | — | stated_format |
| game-searchless270m-lichess-puzzle | variable | 175.86 | — | — | counted_from_task_files |
| game-stockfish13-puzzle-nodes2500 | variable | 438.77 | — | — | exact |
| game-stockfish13-puzzle-nodes32000 | variable | 444.53 | — | — | exact |
| game-chess-move-gpt35 | fixed | 648.36 | — | — | exact |
| game-balrog-crafter-gemini25pro | variable | — | 99402 | 147646 | bounded |
| game-balrog-crafter-grok4 | variable | — | 89579 | 132349 | bounded |
| game-balrog-crafter-gemini25flash | variable | — | 61039 | 91186 | bounded |
| game-balrog-crafter-gpt5minimal | variable | — | 79919 | 120016 | bounded |
| game-balrog-crafter-gemini3pro | variable | — | 75668 | 114574 | bounded |
| game-balrog-crafter-gemini3flash | variable | — | 75536 | 111270 | bounded |
| game-balrog-crafter-gemini31pro | variable | — | 70644 | 109034 | bounded |
| game-balrog-crafter-claudeopus45 | variable | — | 69471 | 105994 | bounded |
| game-balrog-crafter-claudeopus45thinking | variable | — | 87093 | 129251 | bounded |
| game-balrog-crafter-gemini31prothinking | variable | — | 100207 | 149545 | bounded |
| game-balrog-crafter-vlm-claude35sonnet | variable | — | 307560834 | 307593253 | bounded |
| game-balrog-crafter-vlm-gemini25pro | variable | — | 399749450 | 399790996 | bounded |
| game-balrog-crafter-rekaflash3 | variable | — | 69900 | 101882 | bounded |
| game-portal-gpt6astra | variable | — | 60687942021 | — | bounded |
| GT ×3, AlphaStar, negotiation ×2, Pokemon, Factorio, BALROG DeepSeek-R1, Game Arena ×9, TextQuests ×4, KSP ×6 | see CSV | — | — | — | blank |
