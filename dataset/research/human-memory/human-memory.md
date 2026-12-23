# Fixed-story recall with Llama 3 8B

## Sources and work unit

[Wang et al., Simulating Human Memory with Language Models](https://arxiv.org/abs/2605.25680), May 25, 2026, and [author repository](https://github.com/nickatomlin/simulating-memory), pinned to commit 431474a92c1993c7d10e1e4ac4034f6a26be8903, which holds the task code, prompts, outputs and human records. Only prompting condition C1 (TaskPr: ordinary task instruction) is used. C2/C3/C4 human simulation and the compactor are excluded.

Each point is one reading-and-free-recall attempt on a named, fixed story. Humans have five minutes to read, then the story disappears and they type their recollection, using original words where possible. The model receives the entire story in one request and retains it in context while answering. This is a concrete difference in inputs. It is an imperfect memory comparison, not evidence that models retain information without contextual access.

The source stories contain 948–2338 whitespace-separated words. The full story is supplied and full generated recall is counted; the output is not constrained to 200 words.

## Human records and time

The released folder contains 56 JSON records: 53 completed sessions with positive task durations and three started/incomplete records lacking completed-task timings. All 53 completed records are used without selection on score or duration, including long sessions. There are 52 distinct participant IDs: participant 0063 completed two different stories. No same-story repeat is counted. These are released-session observations, not a reconstruction of the paper's stated 50-person cohort. The public src/score.py similarly loads every scored JSON record; no participant eligibility list or cohort filter is provided, so the published 50-person sample size is not claimed for these subsets.

Human time is the arithmetic mean of duration_ms/1000 for that story. The recorded started_at-to-completed_at intervals differ from duration_ms by only 0–24 milliseconds, consistent with near-contemporaneous timestamp/counter sampling. This is the recorded task-session clock, covering study and typing, used as an active-engagement proxy. No pause/focus events or finer study/typing timestamps are released. No idle interval is invented or subtracted. The five-minute study interval is included once; the recorded durations already include it. The largest durations are 1206.616 s for Eyespy and 1466.095 s for Oregon Trail; they remain in the mean. Completed means a response was submitted, not that a correctness threshold was passed.

These browser-clock durations are treated as recorded task timings, with the limitation that they are an upper bound on active time. Recruitment specifies US-based native English speakers experienced on Prolific, not memory specialists. They are typical adults, though eligibility of every extra released participant cannot be independently verified.

## Performance

Use released embeddingSimilarity, not BLEU. The original scorer explicitly says browser BLEU is near-zero across participants and uses embedding similarity instead. The model scorer uses all-MiniLM-L6-v2, with source and recall first normalized and truncated to 200 words each. The human platform's actual implementation is not released; the model code explicitly describes this as matching that platform's 200-word truncation. This is a shared scoring convention, not an exact-recall accuracy percentage. It emphasizes the story beginning and cannot establish factual correctness or coverage of the entire narrative. Embedding model calls are external scoring and excluded from task compute.

Baseball's mean similarity difference is small (0.637 versus 0.611): classify broadly match. Eyespy 0.760 versus 0.619, Pieman 0.880 versus 0.613, Oregon Trail 0.737 versus 0.534: classify above on the reported recall-similarity criterion. These are judgments about the observed metric, not universal thresholds or exact-word claims. All attempts, not only good outputs, contribute. The first Baseball output contains a factual reversal: it attributes the sports/slang defense to Joe rather than Clara. Similarity is not factual perfection.

## Compute

The selected hosted model directory is meta-llama_llama-3-8b-instruct: the Meta-Llama-3-8B-Instruct model record (released April 18, 2024), 8B reported parameters and 16B FLOPs/token. This is not GPT-4 and not Llama 3.1. The unmodified public [NousResearch Llama 3 tokenizer distribution](https://huggingface.co/NousResearch/Meta-Llama-3-70B-Instruct/resolve/main/tokenizer.json) provides the family vocabulary. The same generation-family vocabulary serves 8B and 70B, but no native API token counters are available, so the hosted wrapper's tokenization remains an assumption.

Tokenize each exact recall_prompt and llm_recall. Add 10 input framing tokens for the original single-user Llama 3 chat format and one output end-of-turn token. No system message is supplied in semantic_story_recall.py. The source's OpenAI-compatible adapter submits one user message. Count full fresh input plus generated output per attempt; average then multiply by 16e9. No cache-read fields, finish reasons or raw usage objects survive in these records. This is explicit full-prefix accounting, not an assertion that server prompt reuse never occurred. Repeated prompts could have benefited from a provider cache. Source code retries API errors but the records do not identify failed-call work; no extra unobserved successful generations are imputed. Max reconstructed input+output is below 4k tokens, within Llama 3's 8k context. The native output is used, never the configured max-token budget.

Attention over context, small non-matrix operations and provider precision differences are not reconstructed by 2P/token. The token counts are reconstructed rather than native because hosted token/cache accounting is missing.

## Reproduce

Install the tokenizers package, then run `python3 recompute.py SOURCE_DIR --output NEW_OUTPUT_JSON`. `recompute.py`, beside this note, reads a copy of the author repository at the pinned commit in `SOURCE_DIR`, with the tokenizer above saved there as `llama-tokenizer.json` and the repository's GitHub tree listing as `tree.json`. It writes per-story means, medians, ranges, run counts, record IDs, scores, word counts and token counts, and refuses to overwrite an output. No model inference is performed.
