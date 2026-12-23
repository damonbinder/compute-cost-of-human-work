# Missing Epoch mathematics observations

Four original output-table records: three OTIS configurations and the Mistral API Mixtral observation on MATH Level 5. These are source-key coverage gaps, not new benchmark releases. The API `open-mixtral-8x7b` and HF `Mixtral-8x7B-Instruct-v0.1` rows have different reported outputs and scores; they remain separate observations with the same model coefficient. [Mistral’s model page](https://docs.mistral.ai/models/mixtral-8x7b-0-1) identifies the API alias and v0.1 architecture.

## Human baselines

OTIS uses the [original three-hour, 15-question format](https://web.evanchen.cc/mockaime.html). Assuming the participant uses that allowance gives 720 active seconds per question-equivalent, including unsuccessful effort. It is estimated, not a measured mean. The source score tables in the [2024 report](https://web.evanchen.cc/exams/sols-OTIS-Mock-AIME-2024.pdf) §3.1 and [2025 report](https://web.evanchen.cc/exams/sols-OTIS-Mock-AIME-2025.pdf) §3.1 give 92, 82, 115 official submissions. The 2025 introduction says 83/116, but its detailed frequency tables and accompanying sentence say 82/115, which is used here. Equal weighting of papers gives 51.5507246% accuracy; populations are trained contest participants. Llama 2’s 0% is below, DeepSeek-R1’s 53.33% broadly matches, and o3’s 83.89% is above. The `different_assessment` flag captures humans allocating effort over a whole paper versus AI answering isolated questions. Source successful-only testsolver clocks are not substituted for all-effort exam time.

MATH uses an assumed 600-second mean effort budget for an IMO-gold-level solver targeting roughly 90% correct across 1,324 Level 5 questions. The original question records show a mixture of algebra, geometry, counting, number theory and shorter prealgebra exercises. This is not a measured 90% Level 5 human result. The [MATH paper](https://arxiv.org/abs/2103.03874) timed a mixed 20-question test for one hour; its gold-medalist 18/20 does not measure this harder subset. The 600-second judgment and 5–20 minute sensitivity allow for harder problems than that mixed set, while OTIS testsolver tables provide a separate plausibility check. Humans see rendered diagrams; text AI receives Asymptote code. The [shared MATH baseline](../epoch/mathl5.md) records fuller question inspection.

## Compute reconstruction

OTIS input uses all 45 original question texts recovered from the original public Epoch archive identified by each record. The later run’s short instruction is transferred to historical configurations, with 12 assumed wrapper positions. MATH counts all 1,324 literal Level 5 test statements from the seven original task-distribution Parquets, plus 50 assumed instruction/chat positions. Known output reasoning is already in the source output mean and is not counted again. Historical input/cache/retry logs are absent: full fresh input is an assumption, not observed zero cache reuse.

Llama 2 uses the public NousResearch mirror’s actual SentencePiece vocabulary, https://huggingface.co/NousResearch/Llama-2-70b-chat-hf/resolve/d2b9264/tokenizer.model. DeepSeek-R1 uses the transferred DeepSeek-V3-0324 family tokenizer, https://huggingface.co/deepseek-ai/DeepSeek-V3-0324/resolve/main/tokenizer.json. o3 uses OpenAI’s o200k public rank table and tokenizer definition. Mixtral uses its original https://huggingface.co/mistralai/Mixtral-8x7B-Instruct-v0.1/resolve/main/tokenizer.json. The script checks each tokenizer file's hash. No model weights are downloaded or run.

The shared coefficients are 2×70B for Llama 2, 2×37B for R1, 2×assumed 50B for o3 and 2×12.9B active for Mixtral. Formula: (mean reconstructed input + reported mean output)×coefficient. Context-dependent attention is omitted by this approximation and added back in `compute_flops` ([the attention note](../attention-correction.md)). `models.csv` gives each coefficient's evidence; the undisclosed o3 size is estimated.

Run `python3 recompute.py --sources <source folder> --models ../../models.csv --selection selection.json --output <new output file>`. Requires tokenizers, sentencepiece, tiktoken and pyarrow. It refuses an existing output file. It also recomputes OTIS human accuracy directly from the report score tables and writes all question input counts.

## reas-epoch-otis-llama2-70b

Original identifier `Llama-2-70b-chat-hf`, benchmark `OTIS Mock AIME 2024-2025`. Input 209.2 + output 711.466666667 = 920.666666667 text tokens. At 140000000000 FLOPs/token: **1.28893333333e+14 FLOPs**. Human 720 seconds. Changing wrapper length by 20 positions changes total compute by 2.17%.

## reas-epoch-otis-r1

Original identifier `DeepSeek-R1`, benchmark `OTIS Mock AIME 2024-2025`. Input 184.311111111 + output 10790.4222222 = 10974.7333333 text tokens. At 74000000000 FLOPs/token: **8.12130266667e+14 FLOPs**. Human 720 seconds. Changing wrapper length by 20 positions changes total compute by 0.182%.

## reas-epoch-otis-o3high

Original identifier `o3-2025-04-16_high`, benchmark `OTIS Mock AIME 2024-2025`. Input 186.6 + output 13525.1777778 = 13711.7777778 text tokens. At 100000000000 FLOPs/token: **1.37117777778e+15 FLOPs**. Human 720 seconds. Changing wrapper length by 20 positions changes total compute by 0.146%.

## reas-epoch-mathl5-openmixtral8x7b

Original identifier `open-mixtral-8x7b`, benchmark `MATH level 5`. Input 143.9418429 + output 595.256042296 = 739.197885196 text tokens. At 25800000000 FLOPs/token: **1.90713054381e+13 FLOPs**. Human 600 seconds. Changing wrapper length by 20 positions changes total compute by 2.71%.
