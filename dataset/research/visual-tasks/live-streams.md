# Tasks on a live stream of pixels

*Created 2026-12-15 14:40.*

This note covers ten rows where an AI system works from a stream of video frames and matches or beats a measured person. Six are games played at the game's own clock, where a second of the system running is a second of a person playing; each becomes one minute of play. Four are judgments about a short video clip (lipreading on three datasets and spotting a deepfake), where the unit is one clip and the person's time is watching it plus giving the answer.

The arithmetic is in `live_streams_compute.py`, which reads one fvcore count written by `live_streams_count_torch.py` (EfficientNet-B7). Both sit beside this note, and every number they produce is stated below. Each takes explicit paths and writes only the file it is given:

```
python live_streams_count_torch.py --out <counts.json>
python3 live_streams_compute.py --torch-counts <counts.json> --out <results.json>
```

## Conventions

Compute is a count of multiply-accumulates (MAC) from the published layer shapes, at two FLOP per MAC. Biases, activations, normalization and pooling are left out, as are non-neural steps (face detection by classical methods, finite-state decoding, Kalman filters). Everything the system runs to produce its answer is counted, with no split into a vision share. No training compute is counted.

For a game the unit is one minute of play: `human_time` is 60 seconds (`defined_duration`), and compute and input are the per-second rates times 60. The score that decides the performance label is measured over whole episodes and carried to the minute.

Input is the pixel values the network is fed, times the bits each is stored in, with each value counted once. A stack of the last four frames adds one new frame per step, so it is counted once. Where the source states the screen before preprocessing, that goes in `input_sensor_bits`. The Atari emulator's screen is 210 × 160 at 60 Hz with a 128-colour palette (7 bits), as in `research/task-input/games.md#dqn-atari`; one minute is 3,600 × 210 × 160 × 7 = 846,720,000 bits.

Atari agents in the DQN line act on every fourth emulator frame, so 60 × 60 / 4 = 900 decisions a minute, each adding one 84 × 84 8-bit frame: 900 × 84 × 84 × 8 = 50,803,200 bits.

For the lipreading clips, typing time comes from [Dhakal et al. (2018)](https://userinterfaces.aalto.fi/136Mkeystrokes/resources/chi-18-analysis.pdf), Table 3: a mean of 51.56 words per minute, a word being any five characters, over 168,960 participants typing 15 sentences each. Characters per spoken word come from the thirteen ground-truth BBC sentences printed in Tables 6 and 7 of [Chung et al. (2017)](https://arxiv.org/abs/1611.05358): 101 words and 629 characters counting one space after each word, 6.23 characters per word. A clip of n words therefore takes n × 6.23 / 5 / 51.56 × 60 seconds to type.

## game-pong-distilled-dqn-net3-minute

**System.** The smallest single-game student of [Rusu et al. (2016)](https://arxiv.org/abs/1511.06295), Dist-KL-net3, distilled from a DQN teacher. Table A1 gives the layout: four stacked 84 × 84 frames, convolutions of 16 filters (8 × 8 stride 4), 16 (4 × 4 stride 2) and 16 (3 × 3 stride 1), a 64-unit fully connected layer and up to 18 outputs, 61,954 parameters.

**Compute.** The feature maps are 20 × 20, 9 × 9 and 7 × 7, so one pass is 20² × 16 × 256 + 9² × 16 × 256 + 7² × 16 × 144 + 784 × 64 + 64 × 18 = 2,134,400 MAC. The script rebuilds the parameter count from the same shapes and gets 61,954, matching Table A1 with 18 outputs. Rusu et al. use the DQN preprocessing and action repeat, one pass per four emulator frames, so one minute is 900 × 2 × 2,134,400 = **3,841,920,000 FLOP**. The DQN teacher the dataset already carries for this task costs about four times as much.

**Input.** 50,803,200 bits a minute, with 846,720,000 bits at the emulator, as in Conventions.

**Score and human level.** Table B1 gives Dist-KL-net3 a Pong score of 15.7 under the human-starts evaluation, against 16.2 for its teacher. The protocol (Appendix A, "Agent Evaluation") starts the agent from 100 positions sampled from a professional's play and lets it act for up to 30 minutes with ε = 0.05, scoring only points the agent wins. This protocol is that of [Nair et al. (2015)](https://arxiv.org/abs/1507.04296), whose Table 3 ("Raw data – human starts") gives a professional human player 15.50 on Pong and the DQN 16.20, the same 16.2 Rusu et al. report for their teacher. [Wang et al. (2016)](https://arxiv.org/abs/1511.06581), Table 3, repeats the human 15.5. The student's 15.7 against the professional's 15.5 is a **match**.

**Human time.** One minute of play, as on the task's existing row.

## game-breakout-distilled-dqn-net3-minute

Same network, compute and input as the Pong row: **3,841,920,000 FLOP** a minute. Table B1 of Rusu et al. gives Dist-KL-net3 238.8 on Breakout under human starts, against 303.9 for its teacher. Nair et al. Table 3 gives the professional 27.90 under the same protocol and DQN 303.90. At 238.8 against 27.9 the network is **above** the person by a wide margin.

## game-dmlab-grid-cell-agent-minute

**System.** The grid cell agent of [Banino et al. (2018)](https://www.nature.com/articles/s41586-018-0102-6), which navigates DeepMind Lab mazes from first-person images and its own velocities.

**Score and human level.** The Supplementary Information ([PDF](https://www.its.caltech.edu/~jkenny/nb250c/papers/Banino-2018-supp.pdf), lines 740–744) reports the agent's average score over 100 episodes in the "goal-driven" maze as 346.50 against 261 for a professional human player, and 284.30 against 240.5 in "goal-doors". The person had 10 practice episodes in each environment and was tested on 20. Episodes last 5,400 environment steps, 90 seconds. The agent is **above** the person in both mazes; the row uses goal-driven.

**Compute.** Methods ("Agent architectures") and the Supplementary Methods (lines 849–855) give two convolutional networks, one in the vision module and one in the actor-critic learner. Each has four 5 × 5 convolutions of 16, 32, 64 and 128 filters at stride 2 and padding 2, then a 256-unit layer. On a 3 × 84 × 84 input the maps are 42², 21², 11² and 6², so each network is 22,509,248 MAC. The rest is small: a 256 → 268 readout of predicted place and head-direction cells, the 128-unit grid LSTM on 4 velocity inputs plus those 268 predictions, its 512-unit linear grid layer, and the 256-unit policy LSTM on the 256 visual features, reward, the previous one-hot action (6), the current grid code (512) and the goal grid code (512), with 7 outputs. One step is 46,939,264 MAC. The supplement's hyperparameter table gives an action repeat of 4, so the agent acts 60 / 4 = 15 times a second and one minute is 900 × 2 × 46,939,264 = **84,490,675,200 FLOP**.

The Methods describe the image as "a three-channel (RGB) 64 × 64 image φ ∈ [−1, 1]^(3×84×84)", stating both sizes in one sentence. The row takes the tensor's 84 × 84. At 64 × 64 one step is about 5.0 × 10⁷ FLOP rather than 9.4 × 10⁷.

**Input.** 900 × 84 × 84 × 3 × 8 = 152,409,600 bits a minute. The four velocity values per step are left out as non-pixel input. The display the person played on is not stated.

**Comparison issues.** The agent receives its translational and angular velocities as numbers, which the person had to judge from the screen.

## game-atari57-r2d2-minute

**System.** R2D2 ([Kapturowski et al.](https://openreview.net/forum?id=r1lyTjAqYX), submitted to ICLR 2019 in September 2018), one network trained per game.

**Score and human level.** [Badia et al. (2020)](https://arxiv.org/abs/2003.13350), Table 1, report their R2D2 run over the 57 games at a median human-normalized score of 1935.86%, above the human on 52 of 57 games. The human is the professional games tester of [Mnih et al. (2015)](https://deepmind-media.storage.googleapis.com/dqn/DQNNaturePaper.pdf), Methods: about 20 episodes per game of up to 5 minutes each after about 2 hours of practice, on the same emulator, with no pausing. The system is **above** the tester.

**Compute.** [Badia et al. (2020), NGU](https://arxiv.org/abs/2002.06038), Table 8 gives the shared R2D2 preprocessing: greyscale, action repeat 4, one frame per step with no stacking, frames 3 and 4 max-pooled, 30 random no-ops at the start, 30-minute episodes. The network, following the dueling DQN torso with an LSTM, is three DQN convolutions (32 of 8 × 8 stride 4, 64 of 4 × 4 stride 2, 64 of 3 × 3), a 512-unit layer, a 512-unit LSTM whose input adds the previous one-hot action (18) and the reward, and dueling heads of 512 → 512 → 1 and 512 → 512 → 18: 9,555,456 MAC a step. One minute is 900 × 2 × 9,555,456 = **17,199,820,800 FLOP**.

The R2D2 paper itself could not be opened (its only copy sits behind a browser check), and the NGU table does not give the frame size. The row takes 84 × 84, the size of the DQN pipeline R2D2 inherits, so `compute_evidence` is `derived_assumed_inputs`.

**Input.** 50,803,200 bits a minute, with 846,720,000 at the emulator.

**Unit.** The task is one minute of an Atari 2600 game. The per-step compute is the same in every game, so the 57-game suite on which R2D2 is scored measures that one task; the suite is the evidence for the label, not part of the task.

## game-doom-arnold-minute

**System.** Arnold ([Lample and Chaplot 2017](https://arxiv.org/abs/1609.05521)), with [code](https://github.com/glample/Arnold).

**Score and human level.** Table 1 compares the agent with the average of 20 human players on the limited deathmatch map with rocket launchers. Playing separately against bots for three minutes, the humans' kill-to-death ratio is 1.52 and the agent's 5.12 (12.6 against 27.6 kills). Playing each other for five minutes, the humans' ratio is 0.49 and the agent's 1.33. The agent is **above** the people in both.

**Compute.** Section 5.1: a 440 × 225 screen resized to 108 × 60 in colour. Section 4.2: a frame skip of k = 4, so the agent sees one screen in every 5 of Doom's 35 frames a second ([Kempka et al. 2016](https://arxiv.org/abs/1605.02097)), 7 steps a second. The action network is a DRQN: convolutions of 32 filters (8 × 8 stride 4) and 64 (4 × 4 stride 2), giving 6 × 12 × 64 = 4,608 features, a 512-unit LSTM, a 4,608 → 512 → 1 enemy-detection head and the Q outputs, 17,445,376 MAC. The navigation network is a DQN on four stacked frames with the same convolutions, a 512-unit layer and three actions, 13,665,792 MAC. Section 4.2: during evaluation the action network is called at every step, and if no enemies are detected in the current frame, or the agent has no ammunition, the navigation network decides the action. The detection is the action network's game-feature head, trained on labels from the game engine and run on pixels alone at test time. The row counts both networks at every step, 31,111,168 MAC, because how often an enemy was detected was not published. The repository's README gives `--remember 1` for evaluation, which feeds the recurrent network one new frame a step. One minute is 420 × 2 × 31,111,168 = **26,133,381,120 FLOP**.

**Input.** 420 × 108 × 60 × 3 × 8 = 65,318,400 bits a minute. The screen the agent's frames are cut from, 440 × 225 colour at 35 frames a second, is 4,989,600,000 bits a minute.

## game-quake3-ctf-ftw-minute

**System.** The For The Win agent of [Jaderberg et al. (2019)](https://arxiv.org/abs/1807.01281), playing two-versus-two capture the flag on procedurally generated maps in a Quake III Arena engine.

**Score and human level.** In a tournament on maps neither agents nor people had seen, with 40 human participants who had first-person game experience (supplementary materials), a team of two humans captured on average 16 fewer flags per game than a team of two agents. In a separate study two professional games testers with full communication, after twelve hours of practice against a fixed pair of agents, won 25% of games and drew 6.3%. The agent is **above** the people.

**Compute.** The supplement gives 84 × 84 colour observations at 15 a second against the humans' 800 × 600 at 60 Hz (its table comparing agent and human conditions) and a visual network of a 32-filter 8 × 8 convolution, a 64-filter 4 × 4 convolution, two residual 3 × 3 convolutions of 64 and a 256-unit layer. The figure does not label the strides; the row takes 4, 2, 1 and 1, which gives 20 × 20 and 9 × 9 maps and 12,410,880 MAC. The recurrent core is not published in full, so it is estimated: two variational units, each a 256-unit LSTM on an assumed 600-wide input plus two 256 × 256 layers, a memory read over 450 slots of 32, six policy heads of 512 → 256 → up to 5, and a baseline, 2,969,472 MAC. A step is 15,380,352 MAC, and one minute is 900 × 2 × 15,380,352 = **27,684,633,600 FLOP**. The recurrent part is a fifth of the total, so its assumptions move the row by less than that.

**Input.** 900 × 84 × 84 × 3 × 8 = 152,409,600 bits a minute.

## perc-lipread-lrs-was

**System.** Watch, Attend and Spell, lips only, with curriculum learning, scheduled sampling and beam search ([Chung et al. 2017](https://arxiv.org/abs/1611.05358)).

**Score and human level.** Table 5 gives the model 50.2% word error rate on the LRS test set. Section 5.2: a professional lipreader with about 10 years' experience deciphered 200 random test videos and scored 73.8% WER excluding the samples the lipreader declined, 87.6% including them. The lipreader saw the full face, was told which programme the video came from, could look at training videos with their transcripts, and had 10 times the video's duration, watching as often as they wished. The model is **above** the person.

**Compute.** Supplementary Table 9 gives the ConvNet, which takes a 5-frame sliding window of 120 × 120 grey lip crops and moves one frame at a time: conv1 96 filters 3 × 3 to 109 × 109, conv2 256 to 27 × 27, conv3 to conv5 512 at 13 × 13, fc6 6 × 6 × 512 → 512. Following the printed output sizes, one window is 1,218,808,800 MAC. (The printed sizes do not all follow from the printed strides and kernels; they are taken as printed.) The Watch encoder is a three-layer LSTM of 256, 1,835,008 MAC a frame. The Spell decoder is a three-layer LSTM of 512 with attention over the video and audio context vectors and a 45-character output; per decoding step, with an assumed attention width of 256, it is about 6.6 × 10⁶ MAC. Beam search keeps 4 hypotheses.

The LRS test set holds 11,783 utterances (Table 2); [Afouras et al. (2018)](https://arxiv.org/abs/1809.02108), Table 1, give it as 77k words and 7.5 hours. A mean clip is 7.5 × 3,600 / 11,783 = 2.29 seconds, 57.3 frames at 25 Hz, and 6.53 words, about 40.7 characters. The encoder is 57.3 × (1,218,808,800 + 1,835,008) = 6.99 × 10¹⁰ MAC and the decoder 4 × 41.7 steps of the Spell step plus a one-off projection of the encoder outputs, 1.10 × 10⁹ MAC. One clip is **1.4206 × 10¹¹ FLOP**.

**Input.** 57.3 frames × 120 × 120 × 8 = 6.6 × 10⁶ bits, each frame counted once across the overlapping windows.

**Human time.** No timing is published. The floor is two viewings of the 2.29-second clip and typing its 6.53 words at the Dhakal rate, 4.58 + 9.47 = 14.1 seconds. The ceiling is the protocol's allowance of 10 times the clip, 22.9 seconds, which includes writing the answer. A professional who catches fewer than a quarter of the words and declines some clips plausibly uses much of the allowance, but nothing shows that every clip took all of it, so the central is the geometric mean of floor and ceiling, **17.9 seconds**.

## perc-lipread-lsvsr-v2p

**System.** V2P ([Shillingford et al. 2018](https://arxiv.org/abs/1807.05162)), a 3D-convolutional stack and bidirectional LSTMs predicting phonemes, decoded to words with a finite-state 5-gram language model.

**Score and human level.** Table 1 gives V2P 40.9% WER on the held-out LSVSR test set. Professional lipreaders from a lipreading company, watching whole-head crops up to 10 times at half or normal speed, scored 92.9% WER on 274 clips of at least six words, and 86.4% when given the first six words, the video's title and its category on 153 clips of at least 12 words (Section 5). The model is **above** the people.

**Compute.** Table 5 gives the network per frame on 128 × 128 × 3 lip crops: 3 × 3 × 3 convolutions of 64, 128, 256, 512 and 512 filters with temporal stride 1, spatial strides and pooling as printed, then three bidirectional LSTMs of 768 and two linear layers to 42 outputs. The convolutions are 418,927,680 MAC a frame and the recurrent and linear layers 37,387,776. The finite-state decoding is search over a weighted transducer, not neural arithmetic, and is left out.

The paper does not give the test set's clip count. The dataset holds 2,934,899 utterances in 3,886 hours, a mean of 4.77 seconds, and the clips are 1 to 12 seconds long (Section 3). The test set is about 37 minutes with about 63,000 frames and 7,100 words (Section 5), so 28.4 frames and 3.2 words a second. A 4.77-second clip is 135.3 frames and 15.2 words, and one clip is 135.3 × 2 × 456,315,456 = **1.2345 × 10¹¹ FLOP**. The clip length comes from the whole dataset, not from the test set, so `compute_evidence` is `derived_assumed_inputs`; compute and human time both scale with it.

**Input.** 135.3 × 128 × 128 × 3 × 8 = 5.32 × 10⁷ bits.

**Human time.** The floor is two normal-speed viewings and typing 15.2 words, 9.5 + 22.1 = 31.6 seconds. The ceiling is all ten viewings at half speed plus typing, 95.3 + 22.1 = 117.4 seconds. The central is their geometric mean, **60.9 seconds**.

## perc-lipread-lrs3-auto-avsr

**System.** Auto-AVSR's visual-only model ([Ma et al. 2023](https://arxiv.org/abs/2303.14307)), trained on 3,448 hours.

**Score and human level.** Table 4 gives 19.1% WER on the LRS3 test set. No study measures people on LRS3, which is TED and TEDx talks from YouTube. The closest is the LSVSR study above, professional lipreaders on YouTube clips at 92.9% WER without context. The model is **above** them, on a published study of a close task.

**Compute.** Section 3: a 3D convolutional stem and 2D ResNet-18 front-end, a 12-layer Conformer of width 768 (170.9 million parameters), a 6-layer Transformer decoder (64.5 million), SentencePiece units with a vocabulary of 5,000, and a Transformer language model for the visual-only model following [Ma et al. (2022)](https://arxiv.org/abs/2202.13084). The released configuration for the 19.1% model, `configs/LRS3_V_WER19.1.ini` in the [authors' repository](https://github.com/mpc001/Visual_Speech_Recognition_for_Multiple_Languages), sets a beam of 40, a CTC weight of 0.1 and a language-model weight of 0.3. The front-end on an 88 × 88 crop (a 5 × 7 × 7 stem of 64 filters at stride 2, then ResNet-18 from 22 × 22) is 316,158,976 MAC a frame; the Conformer is one MAC per weight per frame plus attention over the clip.

The LRS3 test set is 1,452 utterances, 11k words and 1 hour (Afouras et al. 2018, Table 1): 2.48 seconds, 62.0 frames at 25 Hz and 7.58 words a clip. The encoder is 3.03 × 10¹⁰ MAC. The decoder runs 40 hypotheses for each output token; the row takes one token a word plus the end of sentence, 8.58 steps, which is a floor for subword units. Its cross-attention keys and values are projected once per clip and the embedding is a lookup, leaving about 5.36 × 10⁷ MAC a hypothesis a step, 1.88 × 10¹⁰ MAC in all.

The language model scores every hypothesis at every step as well. Its architecture is not published, but the repository's model zoo lists its checkpoint at 191 MB, against 891 MB for the 250.4-million-parameter visual model. At 4 bytes a float32 weight, 191 × 2²⁰ / 4 = 50.1 million parameters; scaling by the visual model's checkpoint, 191 / 891 × 250.4 million = 53.7 million, a check. At one MAC per weight, 40 × 8.58 × 50.1 million = 1.72 × 10¹⁰ MAC (1.84 × 10¹⁰ at the larger size). One clip is (3.03 + 1.88 + 1.72) × 10¹⁰ MAC = **1.3251 × 10¹¹ FLOP**. The token count is a floor, so this is a best estimate tilted low, `derived_assumed_inputs`.

**Input.** 62.0 × 88 × 88 × 8 = 3.84 × 10⁶ bits.

**Human time.** The human level comes from the LSVSR study, so its protocol is applied to an LRS3 clip. The floor is two viewings and typing 7.58 words, 5.0 + 11.0 = 15.9 seconds; the ceiling is ten half-speed viewings plus typing, 49.6 + 11.0 = 60.6 seconds; the central is their geometric mean, **31.1 seconds**.

## perc-deepfake-dfdc-seferbekov

**System.** The winning solution of the Deepfake Detection Challenge, by Selim Seferbekov ([code](https://github.com/selimsef/dfdc_deepfake_challenge)).

**Score and human level.** [Groh et al. (2022)](https://arxiv.org/abs/2105.06496), Experiment 2, showed 50 videos sampled from the competition's private holdout set, half of them deepfakes, one at a time. Participants moved a slider from "100% confidence this is NOT a DeepFake" to "100% confidence this is a DeepFake"; a response on the correct side counts as accurate. The 304 recruited participants were accurate on 66% of attempts and the 9,188 who found the site themselves on 69%; the competition's leading model was accurate on 80% of the same videos. The model is **above** the people.

**Compute.** `predict_folder.py` reads 32 evenly spaced frames per video and runs seven EfficientNet-B7 classifiers (`tf_efficientnet_b7_ns`) on face crops resized to 380 × 380. `kernel_utils.py` halves each frame before an MTCNN face detector. fvcore counts B7 at 380 × 380 at 15,345,185,632 MAC; at 600 × 600 it counts 38.3 × 10⁹, against the 37B Tan and Le report for B7 in [their Table 2](https://arxiv.org/abs/1905.11946). DFDC videos are 10 seconds, mostly shot in 1080p ([Dolhansky et al. 2020](https://arxiv.org/abs/2006.07397), description of the source footage), so the detector sees 960 × 540; MTCNN's first stage over its image pyramid (minimum face 20 pixels, scale factor 0.709) is 648,976,470 MAC a frame, and the later stages, which run only on candidate boxes, are left out. With one face per frame, one video is 32 × (7 × 15,345,185,632 + 648,976,470) MAC = **6,916,177,657,216 FLOP**. Each extra face adds seven classifier passes on that frame.

**Input.** Per frame, the detector's 960 × 540 × 3 image and the classifier's 380 × 380 × 3 crop, which is cut from the full-resolution frame and so carries values the detector does not see: 32 × (1,555,200 + 433,200) × 8 = 509,030,400 bits.

**Human time.** Groh et al. report that recruited participants "spent a median duration of 22 seconds before submitting their initial guess", for 10-second videos, and that the non-recruited spent a similar time. The row takes **22 seconds**, a median over the recruited cohort's 6,390 trials. The 3 seconds they then spent revising after seeing the model's prediction are not part of the unaided task.

## Tasks considered and not built

Other live-stream tasks with a system at or above a measured person were examined.

- **Drone racing (MonoRace), table tennis against beginners and against intermediate players, and lipreading GRID (LipNet)** already have rows on the same systems, and the compute agrees: MonoRace's GateNet is 7.40 × 10⁹ FLOP a frame at 90 Hz in both counts, the table-tennis robot 5.06 × 10¹¹ FLOP a second, and LipNet 1.069 × 10¹⁰ FLOP a clip.
- **Gran Turismo time trials.** The vision-based GT7 agent of [Vasco et al. (2024)](https://arxiv.org/abs/2406.12563), at about 2.35 × 10⁹ FLOP a second, does the same task as the existing `drive-one-minute-in-a-gran-turismo-time-trial` row, whose state-based policy is cheaper.
- **Highway lane keeping (PilotNet, 2020).** [Bojarski et al. (2020)](https://arxiv.org/abs/2010.08776), Section 7, give a simulated precision of about 80% against "typically 66%" for human drivers, without saying how the human figure was measured, and the system still needed a human takeover about every 500 km of highway.
- **Forest trail following.** [Giusti et al. (2016)](https://rpg.ifi.uzh.ch/docs/RAL16_Giusti.pdf) compare their network with two people on single test images (Table I); no person flew the trail.
- **Trackmania.** The Linesight project reports beating ten of twelve campaign world records with tool-assisted runs, but publishes the times only in a video.
- **Atari 100k and the 41-game suite.** BBF ([Schwarzer et al. 2023](https://arxiv.org/abs/2305.19452)) and the 200-million-parameter Multi-Game Decision Transformer ([Lee et al. 2022](https://arxiv.org/abs/2205.15241)) play at or above the tester on subsets of the same games, at about 90 and 3,000 times R2D2's compute a minute (1.5 × 10¹² and 5.6 × 10¹³ FLOP against 1.7 × 10¹⁰). They are the same task as the R2D2 row.
- **Something-Something V2.** The only human figure for this action-recognition benchmark is an informal evaluation of about 60% on the earlier V1 collection ([Goyal et al. 2017](https://openaccess.thecvf.com/content_ICCV_2017/papers/Goyal_The_Something_Something_ICCV_2017_paper.pdf), Section 4.3).
