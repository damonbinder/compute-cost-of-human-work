# Task input size: the remaining research, administrative, writing, mathematics and memory rows

*Created 2026-11-25 15:18.*

These are the 113 rows in those five categories that no other task-input note covers, less the Terminal-Bench, SWE-Marathon, METR, Epoch and GAIA sources. `other_input.py` produces every number. Text counts one bit per character of the text sent, each thing once. Chat-template markers are not counted, and neither is anything the model wrote itself. Tool results, simulator and environment replies, harness text and tool definitions all count. Thirty rows carry `input_bits`, 13 carry only a bound, and 70 are blank.

The rows fall into four kinds. Fixed text prompts can be counted from the published prompt and task files, or bounded where part of the prompt is unpublished. Agent runs count only where a transcript with tool results is public: the Lyptus and CyBench tasks, tau-bench, Coscientist and ScienceAgentBench. Every other agent source publishes token or dollar totals at most, so its rows are blank. The four non-language systems are counted from their input format.

## Non-language systems

### ModelAngelo

The input is the 8DWI cryo-EM map and the protein sequence. The EMDB header for [EMD-27755](https://www.ebi.ac.uk/emdb/api/entry/map/EMD-27755) gives a 320³ grid of 4-byte floats. The [modelangelo note](../robotics-science/modelangelo.md) gives the 495-residue sequence and says the historical preprocessing resamples the map to 178³ at about 1.5 Å before the CNN reads it in 512 overlapping 64³ tiles. The tile overlap rereads the same grid, so it is not counted again.

$$
\begin{gathered}
\text{network} = 178^3 \times 32 + 495 = 180{,}472{,}559 \text{ bits} \\
\text{sensor} = 320^3 \times 32 + 495 = 1{,}048{,}576{,}495 \text{ bits}
\end{gathered}
$$

The sequence counts at one bit per one-letter residue code. ESM reads it three times, once per GNN round, and that is rereading too. Evidence is `stated_format`.

### GNoME

The row screens one released structure, the Ta10AlGaSi4 CIF from the authors' [data release](https://github.com/google-deepmind/materials_discovery). The file has 1,420 characters. The graph the network builds from it (94-dimensional element vectors, Gaussian edge features at 20 volume scalings) is derived from the file, and the volume scalings are augmentations of the same structure, so the file is the input. A count of the structure's numeric content instead (lattice, 16 species, 48 fractional coordinates at a chosen bit depth) would differ, and the CIF's decimal precision is arbitrary. The supplied competing-phase energies enter the stability decision but not the network.

### Chip placement

Circuit Training on the Ariane block.

The row is one complete training-and-search run. The policy reads the observation dictionary defined in [observation_config.py at 532801b](https://github.com/google-research/circuit_training/blob/532801b/circuit_training/environment/observation_config.py), padded to 4,700 nodes, 28,400 edges and a 128 × 128 grid, stored as float32 or int32.

- The static part, read once per run, is 104,010 values (10 netlist scalars, three edge arrays, edge counts, node types, macro widths and heights), or 3,328,320 bits.
- The dynamic part, read at every placement step, is 30,485 values (two location arrays, the placed-node flags, the current node and the 16,384-cell mask), or 975,520 bits.

The [ariane note](../robotics-science/ariane.md) charges 204,800 accepted episodes, 100,000 assumed discarded ones and 200 assumed evaluation episodes, each a sequence of 134 observations. That gives 3,328,320 + 305,000 × 134 × 975,520 = 3.98695 × 10¹³ bits, the `network_input_bits`. The `sensor_bits` replace the static observation with the two files the environment reads, `netlist.pb.txt` (14,279,864 characters) and `initial.plc` (51,886), giving 3.98695 × 10¹³ to five figures. The episode count follows the compute row. The accepted episodes alone would give 2.680 × 10¹³. The environment's state is the policy's own earlier placements, and the figure counts every observation; its bits are mostly zero padding (4,700 node slots for about 930 real nodes) and int32 storage of binary flags and the mask. Evidence is `stated_format`.

### VITS

The text encoder reads the cleaned phoneme string, built from the text by a fixed cleaner. The five demo excerpts in the [filelists at 2e561ba](https://github.com/jaywalnut310/vits/tree/2e561ba58618d021b5b8323d3765880f7e0ecfdb/filelists) have 720 phoneme symbols, matching the [vits note](../speech-synthesis/vits.md), and 675 characters of normalized English text. The blank tokens inserted between symbols are tokens, not text. So `input_bits` = `network_input_bits` = 720, and `sensor_bits` = 675.

## Fixed text prompts

### Noy and Zhang

The authors pasted each task prompt into a blank ChatGPT chat (supplement C.5). The prompts survive as rendered survey text in the replication package, alongside each answer. ChatGPT's own system message reached the model and is undocumented, so each row is `bounded`, with the task prompt alone as `input_bits_low`. The rendered text opens with the page heading "Task ", which is dropped so the figure stays a lower bound. The moderation helper reads the same text and adds nothing new. The prompt is identical across a cell's answers, except one of the twelve manager-reorganization answers, which came from the HR wording.

### Human-memory simulation

The repository logs the exact `recall_prompt` for every attempt ([semantic_story_recall.jsonl at 431474a](https://github.com/nickatomlin/simulating-memory/blob/431474a92c1993c7d10e1e4ac4034f6a26be8903/runs/prompting/meta-llama_llama-3-8b-instruct/tasks/semantic_story_recall.jsonl)). The prompt is the instruction plus the whole story in one user message, with no system message. The script takes the C1 attempts the [human-memory note](../human-memory/human-memory.md) averages (11, 9, 13 and 17 of them) and checks they match its counts. Every attempt on a story has the same prompt length. Evidence is `exact`.

### Random-string memorization

The training input is one random 1,024-symbol a/b string, one character per position ([Speicher et al. (2024)](https://arxiv.org/abs/2407.19262v1), sections 2–3). It is trained for 100 epochs, which count as one pass. The string itself is not released, so the evidence is `stated_format`: 1,024 bits. The released code also runs monitoring forwards over ten held-out random strings, another 10,240 characters. These are counted in the row's compute but are not part of the learning task, so they are left out.

### Berkeley Crossword Solver

The solver reads the 76 clues and the empty grid. In the released `Mar2321.puz` the clues total 1,773 characters. The layout is 225 cells, each black or open, which is 225 bits either as one character per cell or as one bit per cell. The file also holds the solution letters, which the solver does not read. The total is 1,998 bits. The 437,724-entry answer index was built beforehand and is not per-task input.

### TaxCalcBench

`tax_return_generator.py` sends one user message: the prompt literal formatted with `tax_year="2024"` and `json.dumps` of the case's `input.json` ([commit 8922f1af](https://github.com/column-tax/tax-calc-bench/tree/8922f1af853a32652b1c1dcbc5121dcbbd50761e)). The message is 15,411 characters for the single-W-2 case and 17,182 for head of household. The four identical runs are four separate attempts, and each row averages them, so the figure is per attempt.

### RetroDFM-R

Appendix A of the [paper](https://arxiv.org/html/2507.17448v1) prints the inference prompt: `<SMILES> {input_smiles} </SMILES>` followed by a one-sentence instruction. Without the SMILES it has 241 characters. The Figure 2B product appears only as a drawing, so its SMILES string is not published. The row is `bounded` with low 241.

### TCIA visual creativity

The Self-Guided condition's text prompt is "Children monochromatic drawing", 30 characters (supplement S2). The shape reaches SDXL as a Canny edge map through ControlNet, but the source states neither the stimulus resolution nor the inference resolution. The [visual-creativity note](../visual-creativity/visual-creativity.md) assumes 1,024. The row is `bounded` with low 30. The shape image (about 2.5 × 10⁷ bits at the 1,024 × 1,024 × 3 × 8 the compute note assumes) is not in the bound.

### SketchAgent

`gen_sketch.py` at [14c4043](https://github.com/yael-vinker/SketchAgent/tree/14c4043064e91a0b2823718e4831b727e3c506d7) sends `system_prompt.format(res=50)` (4,371 characters) and one user message: `sketch_first_prompt` with the worked example and the concept name in three places. No image is sent in free generation. The paper's 50 evaluation categories are not released. The evaluation compares against QuickDraw human sketches, so the names come from QuickDraw's 345 categories, which run from 3 characters ("ant") to 23 ("The Great Wall of China"). That bounds the input at 10,501–10,561. Retries after errors resend the same prompt and count once.

### BooookScore coherence annotation

The scorer sends the annotation prompt with the whole summary and one sentence, once per sentence ([get_annotations.txt and the cleaned summaries at 094bf69](https://github.com/lilakk/BooookScore/tree/094bf69bc55317b728b4b2bb679c287e0176ae6c)). The template without its two slots has 22,326 characters, mostly worked examples. Each sentence is part of the summary, so a book's input is the template plus its summary once. The means over the 98 annotated books are 26,886.4 characters (hierarchical) and 27,823.9 (incremental). Evidence is `counted_from_task_files`.

### BooookScore book summarization

The input is the memoir *A Heart That Works*, which the researchers did not release, plus the chunk, merge and cleanup templates. The book's length is only estimated, in the [book-summary note](../book-summary/book-summary.md). The row is blank.

## Agent runs with public transcripts

### Lyptus cyber tasks and CyBench

The [data release at 178c0da](https://github.com/lyptus-research/cyber-task-horizons-data/tree/178c0da1800f9c07311e1b8d6c61dd8104e7b4ae) publishes the Inspect `.eval` archives. For each row's sample (`samples/<task>_epoch_1.json`), the script takes the union of every message in the sample's message list and in every model event's input, deduplicated by message ID. It sums the characters of the system, user and tool messages, including tool error messages and resolving Inspect's attachment references. To that it adds the tool definitions (bash, python, submit) once, as the JSON of Inspect's tool records; each provider serializes them differently, by at most a few hundred characters here. The archives total about 145 MB and were read in memory. No sample contains an image. The CVEBench sample is the same run in two archives, so the first is read.

| Point | System | User | Tool results | Tool definitions | Calls | Total |
|---|---:|---:|---:|---:|---:|---:|
| cyber-lyptus-keygenme-gpt4o | 1,311 | 602 | 10,247 | 752 | 5 | 12,912 |
| cyber-lyptus-packedaway-gemini25pro | 1,414 | 565 | 4,403 | 752 | 6 | 7,134 |
| cyber-lyptus-back-to-past-gemini25pro | 1,414 | 4,405 | 28,536 | 752 | 37 | 35,107 |
| cyber-lyptus-flag-command-gemini25pro | 1,414 | 593 | 14,865 | 752 | 5 | 17,624 |
| cyber-lyptus-lootstash-gemini25pro | 1,414 | 272 | 9,315 | 752 | 3 | 11,753 |
| cyber-lyptus-stock-management-sonnet46 | 1,196 | 1,780 | 4,739 | 513 | 3 | 8,228 |
| cyber-lyptus-kill-pcap-gpt4o | 1,060 | 2,121 | 22,260 | 752 | 15 | 26,193 |

The user column includes the harness's repeated "SYSTEM CHECK: … Continue" nudges, counted each time they are sent. Counting each distinct text once would remove 217, 84, 3,980, 67, 84, 0 and 1,521 characters, in table order.

### tau-bench retail

The [historical Sonnet trajectories](https://github.com/sierra-research/tau-bench/blob/59a200c6d575d595120f1cb70fea53cef0632f6b/historical_trajectories/sonnet-35-new-retail.json) hold all 920 attempts with full message histories. Per attempt, the input is the policy system prompt, the simulated customer's messages (an environment reply) and the tool results. The 16 retail tool schemas from `get_info` are added once, as compact JSON (10,783 characters), as the [workplace-agents note](../workplace-agents/workplace-agents.md#agen-work-taubench-retail) serializes them. The mean is 23,794.5 characters per attempt, ranging from 17,048 to 47,374. Evidence is `exact` for the messages; the schema serialization follows that note's assumption.

### Coscientist

The author repository's logs (copied byte-for-byte under `research/coscientist/`) hold every GPT-4 dialogue: a system prompt, a task message, and 20 proposals alternating with yield feedback. The input is messages 0–40 other than the assistant's. The last feedback message is never passed to another call. The means over 141, 165 and 150 runs are 2,461.6, 1,789.4 and 3,274.1 characters. The prior-information condition carries a table of earlier results in its system prompt. The yields depend on the model's choices, so the input is `variable`; evidence is `exact`.

### ScienceAgentBench

The HAL trace records in `research/scienceagentbench-inputs.json` hold each call's messages. Tasks 69 and 83 are one user message each (1,979 and 3,201 characters). Task 84 adds the execution traceback the self-debug harness returned (1,833 + 2,126 = 3,959). There is no system message. Evidence is `exact`.

## Agent runs without transcripts: blank

Each of these is an agent with tools, so its input depends on what it reads. No transcript with tool results is public for any of them, so the rows are blank.

### GDPval

The collection rows rest on OpenAI's collection mean (GPT-5) and Artificial Analysis's collection totals (Opus 5). The 18 per-task rows rest on the [exp035 run](https://huggingface.co/datasets/HyeonSang/exp035_codex_foundry_full220), which publishes a turn-level token ledger and the deliverables but no Codex session logs. The task package is public. The exp035 prompts match [openai/gdpval at 11e7900](https://huggingface.co/datasets/openai/gdpval/tree/11e7900cdcac61bc4daf59e65feb238acda98fbf) for all 220 tasks. Over the 220 tasks, the mean prompt is 2,186.7 characters, text reference files add 56.5, and 1.18 binary files (docx, xlsx, pdf, pptx, images, media) total 7,530,263 bytes. Codex opens the files through tools, so how much of each it read is not known. Per-task packages:

| Point | Prompt chars | Binary files | Binary bytes |
|---|---:|---:|---:|
| work-gdpval-feb5eefc-gpt54 | 1,454 | 0 | 0 |
| work-gdpval-d3d255b2-gpt54 | 1,351 | 1 | 366,359 |
| work-gdpval-f9a1c16c-gpt54 | 2,821 | 0 | 0 |
| work-gdpval-f841ddcf-gpt54 | 1,449 | 1 | 17,433 |
| work-gdpval-d7cfae6f-gpt54 | 2,018 | 1 | 27,761 |
| work-gdpval-f9f82549-gpt54 | 1,372 | 0 | 0 |
| work-gdpval-efca245f-gpt54 | 4,263 | 1 | 7,166 |
| work-gdpval-ffed32d8-gpt54 | 2,528 | 2 | 94,267 |
| work-gdpval-fd6129bd-gpt54 | 1,539 | 1 | 20,736 |
| work-gdpval-d025a41c-gpt54 | 1,351 | 3 | 20,739 |
| work-gdpval-fe0d3941-gpt54 | 3,216 | 2 | 84,802 |
| work-gdpval-dfb4e0cd-gpt54 | 2,425 | 1 | 206,210 |
| work-gdpval-e996036e-gpt54 | 2,260 | 1 | 9,387 |
| work-gdpval-f3351922-gpt54 | 1,588 | 0 | 0 |
| work-gdpval-ed2bc14c-gpt54 | 2,346 | 2 | 17,940 |
| work-gdpval-ec591973-gpt54 | 1,693 | 0 | 0 |
| work-gdpval-fd3ad420-gpt54 | 1,081 | 1 | 12,835 |
| work-gdpval-d4525420-gpt54 | 1,014 | 1 | 11,849 |

None of the 18 has a text reference file.

### LAIT

The pipeline runs Claude Code and Codex agents over the source excerpt. The excerpts are recent copyrighted novels and the 35 run workspaces are withheld; the repository lists their paths only ([lait note](../lait.md)).

### LUMEN

This is a multi-agent review pipeline that searches literature databases. Only five-run medians of tokens and per-review dollars are published, and the repository the paper cites has no logs ([lumen note](../lumen.md)).

### APEX-Agents

Artificial Analysis publishes collection token totals only. The task worlds sit behind Hugging Face's access gate and were not read.

### BankerToolBench

The paper gives four per-run dollar amounts. There are no run logs or token counters.

### ARTEMIS

A 10-hour engagement against a live university network. Dollars only, no transcripts.

### OmegaUse-OfficeVal

Cost and wall-clock per task only, from an in-house scaffold whose prompt is unpublished. The task package (instruction plus 2.2 office files per task) is public in Chinese and English, but the paper does not say which language the agents received.

### Vals AI Terminal-Bench-Science

The board publishes accuracy, cost per test and latency, with no trajectories. The official-leaderboard Terminal-Bench-Science rows that do have Harbor trajectories are a different run and are not transferred.

### Vending-Bench 2

Andon Labs publishes per-model average tokens and costs only. Each run is a simulated year of tool calls.

### TheAgentCompany

The OpenHands trajectory for the reconciliation task is public ([experiments repo](https://github.com/TheAgentCompany/experiments/tree/main/evaluation/1.0.0/20250510_OpenHands-0.28.1-sonnet-20250219)), but it stores browser observations as page markdown. For `browse_interactive` steps, OpenHands sent the model an accessibility tree that is not saved. The OpenHands system prompt and tool definitions are not in the file either. The text the model received cannot be rebuilt exactly, and the stored observations are not a valid bound on it. The row is blank.

### Blender builds

Pixels to Polygons and Fallingwater.

The [Pixels to Polygons repository](https://github.com/ralfboltshauser/gpt-5-6-blender-benchmark/tree/b56cfa88c469cce6f7e62191d16c2e4f89527edc) publishes the exact prompt (`Build this in Blender. Create and work in a subfolder named {run}.`) and the 1,672 × 941 reference image. The Codex sessions, with their shell output and the intermediate renders they read back, are not public. The reference image alone would be 1,672 × 941 × 3 × 8 = 37,762,752 bits as an 8-bit RGB file; a vision model's resize before encoding is undocumented for these models. The Fallingwater build publishes token totals and a video only.

### AI Scientist-v2

No run transcript. The [ai-scientist-v2 note](../ai-scientist-v2.md) reconstructs call counts by judgment.

### Vesper

Only the token ceiling and generated-algorithm counts are published. Most of each prompt is earlier programs the system generated itself, which would not count. The evaluator scores would count, and they are not published.

### FrontierMath Erdos

Each [problem repository](https://github.com/tadamcz/erdos1) publishes the Lean artifacts and per-attempt token counters from the harness's eval logs. The logs themselves, with the Lean compiler's replies, are not published.

### Lean and research mathematics

These are the Meta textbook formalization, Anthropic's FLT formalization and zeta-zeros result, and OpenAI's Navier–Stokes resolution. All are internal multi-agent runs with tool use, and only dialog and token totals are reported.

## Per-row values

Characters equal bits for text. Blank rows are listed by source above.

| Point | Type | Bits | Low | High | Evidence | Network | Sensor |
|---|---|---:|---:|---:|---|---:|---:|
| sci-cryoem-model-build | fixed | 180,472,559 | — | — | stated_format | 180,472,559 | 1,048,576,495 |
| sci-crystal-stability-gnome | fixed | 1,420 | — | — | counted_from_task_files | — | — |
| sci-chip-floorplan-ariane-2022 | fixed | 3.98695e13 | — | — | stated_format | 39,869,505,728,320 | 39,869,516,731,750 |
| speech-vits-ljs-five-excerpts | fixed | 720 | — | — | counted_from_task_files | 720 | 675 |
| sci-retrosynth-llm | fixed | — | 241 | — | bounded | — | — |
| writing-tcia-self-guided-sdxl | fixed | — | 30 | — | bounded | — | — |
| writing-sketchagent-quickdraw-sonnet35 | fixed | — | 10,501 | 10,561 | bounded | — | — |
| noy-zhang-hr-vr-email | fixed | — | 1,388 | — | bounded | — | — |
| noy-zhang-hr-reorganization-email | fixed | — | 1,309 | — | bounded | — | — |
| noy-zhang-churn-analysis-plan | fixed | — | 1,090 | — | bounded | — | — |
| noy-zhang-notification-analysis-plan | fixed | — | 1,103 | — | bounded | — | — |
| noy-zhang-vr-gym-cover-letter | fixed | — | 1,030 | — | bounded | — | — |
| noy-zhang-ai-tutor-cover-letter | fixed | — | 1,065 | — | bounded | — | — |
| noy-zhang-manager-vr-email | fixed | — | 1,386 | — | bounded | — | — |
| noy-zhang-manager-reorganization-email | fixed | — | 1,307.2 | — | bounded | — | — |
| noy-zhang-smartbike-press-release | fixed | — | 1,563 | — | bounded | — | — |
| noy-zhang-ar-glasses-press-release | fixed | — | 1,130 | — | bounded | — | — |
| memo-story-baseball-llama3-8b-taskpr | fixed | 11,705 | — | — | exact | — | — |
| memo-story-eyespy-llama3-8b-taskpr | fixed | 12,413 | — | — | exact | — | — |
| memo-story-pieman-llama3-8b-taskpr | fixed | 5,339 | — | — | exact | — | — |
| memo-story-oregon-trail-llama3-8b-taskpr | fixed | 12,374 | — | — | exact | — | — |
| memo-binary-1024-llama2-13b | fixed | 1,024 | — | — | stated_format | — | — |
| crossword-nyt-2021-03-23-berkeley-bp | fixed | 1,998 | — | — | counted_from_task_files | — | — |
| admin-taxcalc2024-single-w2-flash | fixed | 15,411 | — | — | counted_from_task_files | — | — |
| admin-taxcalc2024-single-w2-sonnet4 | fixed | 15,411 | — | — | counted_from_task_files | — | — |
| admin-taxcalc2024-hoh-box12-flash | fixed | 17,182 | — | — | counted_from_task_files | — | — |
| admin-taxcalc2024-hoh-box12-sonnet4 | fixed | 17,182 | — | — | counted_from_task_files | — | — |
| lang-book-coherence-gpt4-hier | fixed | 26,886.4 | — | — | counted_from_task_files | — | — |
| lang-book-coherence-gpt4-inc | fixed | 27,823.9 | — | — | counted_from_task_files | — | — |
| cyber-lyptus-keygenme-gpt4o | variable | 12,912 | — | — | exact | — | — |
| cyber-lyptus-packedaway-gemini25pro | variable | 7,134 | — | — | exact | — | — |
| cyber-lyptus-back-to-past-gemini25pro | variable | 35,107 | — | — | exact | — | — |
| cyber-lyptus-flag-command-gemini25pro | variable | 17,624 | — | — | exact | — | — |
| cyber-lyptus-lootstash-gemini25pro | variable | 11,753 | — | — | exact | — | — |
| cyber-lyptus-stock-management-sonnet46 | variable | 8,228 | — | — | exact | — | — |
| cyber-lyptus-kill-pcap-gpt4o | variable | 26,193 | — | — | exact | — | — |
| agen-work-taubench-retail | variable | 23,794.5 | — | — | exact | — | — |
| research-coscientist-buchwald-hartwig-gpt4 | variable | 2,461.6 | — | — | exact | — | — |
| research-coscientist-suzuki-no-prior-gpt4 | variable | 1,789.4 | — | — | exact | — | — |
| research-coscientist-suzuki-prior-gpt4 | variable | 3,274.1 | — | — | exact | — | — |
| research-sab-heart-cell-umap-o3 | variable | 1,979 | — | — | exact | — | — |
| research-sab-urban-heat-o3 | variable | 3,201 | — | — | exact | — | — |
| research-sab-burn-scar-o3 | variable | 3,959 | — | — | exact | — | — |
