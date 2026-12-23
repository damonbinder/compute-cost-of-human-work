# StarCraft and retrieval

Arithmetic is executable in calculations-tranche-4.py.

## game-sc2-alphastar-minute

Sources: [original DeepMind paper](https://storage.googleapis.com/deepmind-media/research/alphastar/AlphaStar_unformatted.pdf), Methods Interface and Architecture, Extended Data Fig. 2; [original supplementary archive](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41586-019-1724-z/MediaObjects/41586_2019_1724_MOESM2_ESM.zip), detailed-architecture.txt and bnet.json. The later AlphaStar Unplugged architecture is not used.

Reported: the final agent reached Grandmaster in all three races, above 99.8% of ranked players. Inference uses 55M weights, a three-layer entity transformer, a spatial encoder, recurrent core and conditional action heads. Entity input is padded/masked up to 512 entries. Spatial input 128×128 becomes 16×16; the location decoder upsamples to 256×256. Fig. 2 gives mean requested observation spacing 369 ms, separately from 113 ms observation-to-action latency. The interface has camera and action restrictions, but structured state and unit selection still differ from human controls.

**Compute estimate:** count 55M deployed weights once, then add the repetitions implied by entity and spatial dimensions. This is not simply 2*55M per action. The script exposes every added MAC component, avoids adding the first use twice, and adds attention QK/AV products. Four-convolution-resolution stages, eight 128-channel residual convolutions and conditional location decoding dominate alongside entity projection/attention.

Assumptions: 512 padded entities are processed even if masked; approximate preprocessed entity width 1856; an initial 1856→256 projection before the first transformer (not explicitly specified in the supplement); 75% of actions use the location head; eight unit selections where applicable. Minor scalar/head work is covered by the 55M baseline and a 2% elementwise allowance. The conditional-head approximation slightly overcounts the one-use baseline on actions skipping heads. These are explicit approximations to an unavailable execution trace.

Result 6.206 GFLOPs/observation and an estimated 162.60 observations/minute, giving 1.009e12 FLOPs/minute. This uses requested 369 ms spacing as start-to-start scheduling because the agent requests its next observation ahead of time; it is not executed-forward-pass telemetry. If 113 ms were additive, the result would be 0.773e12. A 256-entity/50%-location scenario is 0.614e12; all-location at 512 entities 1.057e12. These are workload scenarios, not confidence intervals. Direct first-layer Q/K/V projection from 1856 features instead of the assumed initial 1856→256 projection adds 0.786 GFLOPs/observation, approximately 13%; the point uses the initial-projection convention. The supplement does not settle this implementation choice.

Human 60 seconds is exact by work unit. `expert` describes a Grandmaster-ranked player, not necessarily one of the world's handful of championship professionals; `match` compares within that rank. Training and game simulation/rendering are excluded.

## Shared retrieval model and computation

[Meta's model card](https://huggingface.co/meta-llama/Llama-3.1-405B-Instruct) establishes 405B dense parameters and July 23, 2024 release. [Llama paper Table 3](https://arxiv.org/html/2407.21783v3#S3.T3) gives 126 layers and width 16,384. The row uses the `llama-3.1-405b-instruct` model record.

The inference recipe is `2*405e9*N + 2*126*16384*N*(N+1)`: dense-weight operations plus causal QK/AV attention, with multiply/add separate. Grouped KV heads reduce projection/cache costs, not the number of query-head attention products. Efficient causal attention omits masked upper-triangle products. Minor norms/softmax are omitted; the dense coefficient also slightly overcounts embeddings. Keys and values are retained within each request, so the prefix is processed once rather than recomputed for every output token. No cross-request prefix-cache reuse is assumed. At 128K, ignoring attention would miss about 39% of this estimate, so the row uses an operation count rather than the shared token coefficient alone.

## memo-book-needle-llama-128k

Sources: [Llama paper §5.2.6](https://arxiv.org/html/2407.21783v3#S5.SS2.SSS6), single-needle paragraph (not the 98.1% multi-needle aggregate); [Kamradt task repository](https://github.com/gkamradt/needle-in-a-haystack), needlehaystack/tasks/single_needle.py. Its code explicitly preserves the original San Francisco activity example. Meta reports 100% single-needle retrieval across tested lengths/depths. The exact Meta prompts are not published, so this row uses the classic task as a representative transfer, not a claimed replay of a particular Meta record.

**Inspected task:** a short activity sentence is inserted into prose; the question asks for that activity in San Francisco. A human can search the phrase “best thing” or relevant location and read nearby matches. There is no reason to read every essay or memorize the text. The document is already open and searchable; no AI assistance.

**Human judgment:** 30 seconds to read the query, choose a discriminating search phrase, inspect a few hits and type the short answer. A reasonable 10–60 second range covers an immediate match versus several irrelevant location hits. This simple UI task does not justify borrowing hours of book-reading time. Human target is a correct answer, giving match by construction to the reported near-perfect task family. No measured human timing is claimed. The tools difference is flagged.

Workload assumption: 128000 input tokens including the needle/prompt and 20 output tokens. This normalizes the source's “128K” endpoint; it is not an exact usage counter. The resulting 128020 tokens give 1.713636e17 FLOPs. Using 131072 rather than 128000 input tokens would alter the total by only a few percent; short output length contributes little.
