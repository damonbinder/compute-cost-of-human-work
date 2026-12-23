# SketchAgent human source and released-output audit

Human duration: **10.4950695 seconds**, about 10.5 seconds. This is a transferred estimate: raw QuickDraw first-to-last-point mean 8.4950695 seconds plus 2 seconds for initial planning/moving to the first point. It is not a measured completion time for SketchAgent's exact evaluation cohort.

## Original evaluation

Main paper §5.1 randomly selects 50 QuickDraw classes and generates 10 sketches/class. The human CLIP baseline comes from QuickDraw. Top-1 recognition is 0.23±0.05 for default SketchAgent versus 0.27±0.07 human; top-5 is 0.44±0.03 versus 0.49±0.06. These are reasonably close, not evidence of identical task success.

Supplement §2.1's 2AFC experiment instead uses 50 sketches from 50 classes **per method**, with 150 MTurk workers each completing 50 sessions. It asks which sketch appears human-drawn. Human sketches receive 54.68±4.61% preference over SketchAgent. This supports broadly matching human-like appearance; it is not 54.68% task accuracy, and the 150 judges are not 150 drawing-time participants. Neither the code repository nor the separate website repository supplies evaluation IDs or the complete 50-class list.

## Native human timings

Original documentation: https://github.com/googlecreativelab/quickdraw-dataset . Raw data documentation says each stroke has x,y,t arrays, with t in milliseconds from the first point. Simplified files delete these timestamps; they cannot recover duration.

Selected 20 of the 345 original classes by ascending SHA256 of `sketchagent-human-duration-v1:` plus exact category name, before reading timings. Classes are bottlecap, car, sink, dog, goatee, mouse, potato, church, laptop, dragon, boomerang, cat, broom, horse, scissors, peanut, stove, spreadsheet, hand, mountain. This supplies a broad mix rather than selecting the easiest recognition classes. Within each class, the first 100 raw records are a convenience prefix, not a random subsample of users. There are 2000 unique drawing IDs from 92 countries; 1844 are marked recognized. All records, including 156 unrecognized drawings, are included.

Raw URL pattern is `https://storage.googleapis.com/quickdraw_dataset/full/raw/<URL-encoded-category>.ndjson`; each class's first 100 records are read as an HTTP byte range ending after a complete newline-delimited JSON record. Twenty files are the broad sample; five additional gallery-animal files are counted separately and do not enter the chosen mean.

For each drawing, the envelope is `(max(t)-min(t))/1000`; pen-down time is the sum of each stroke's own duration. Broad-sample mean envelope 8.4950695 seconds, median 7.499 seconds, mean pen-down 5.7713895 seconds, mean 5.741 strokes. The envelope includes pen-up movement/thinking between strokes, appropriate active drawing effort for a short sketch, but it may include small pauses. It excludes initial planning before the first point. Nine records exceed 20 seconds; maximum 29.63 seconds. They are kept, not clamped to the game limit or discarded merely for disagreeing with it.

A 2-second initial allowance is a judgment for reading a simple concept and choosing a starting shape. It does not assume planning always begins at the first recorded point. Mean envelope plus 0–5 seconds gives 8.495–13.495 seconds; pen-down alone 5.771 seconds is an incomplete-component lower scenario, not the preferred total. Variation in category mixture and desired detail remains more important than reporting decimal precision. The original study's selected 50 categories and drawing IDs are unknown, so this is a category-population transfer. The QuickDraw time cap is not used as measured active time.

The five gallery-only timing sets (100 each) have envelope means: butterfly 7.696s, camel 8.789s, elephant 11.937s, frog 10.825s, raccoon 13.302s. Their greater animal-detail burden shows why substituting an all-animal sample for the unknown 50-category aggregate would bias the timing estimate.

## Attributable original outputs

The project page https://yael-vinker.github.io/sketch-agent/ is backed by **yael-vinker/sketch-agent**, separate from code repo **yael-vinker/SketchAgent**. The website tree is pinned at 54bf05309b0c2f23dcd1bfee2510cbf0640ece69. Its 49 SVG assets include 15 individual gallery examples (five animals plus landmarks/science), seven variability sheets, user/agent/collaboration triples, and explanatory figures; they are not 49 independent evaluated AI outputs.

The gallery's individual SVGs are rendered outputs, not the original <thinking>/stroke-command transcripts. No JSON, CSV, API traces or evaluation manifest appears in the full 92-entry website tree. The main code tree likewise has no generated-output corpus. The SVGs can support visible-output inspection and geometric path counts, but cannot reveal hidden natural-language planning length or exact API token usage. Paper-wide generation-cost evidence is stronger for that purpose if its scope is disclosed.

Supplement §1 explicitly names Claude 3.5 Sonnet 20240620. Default stochastic settings were used for the 50×10 generation experiment; temperature 0/top_k 1 were used only for controlled conditions, so today's deterministic code default does not describe the evaluation protocol.

## Replay

`python3 audit_human.py --sources <published-human-source-directory> --output <new-json-outside-sources>` uses the standard library only. It verifies raw manifest byte lengths/hashes and every SVG's original Git blob hash, recomputes category selection, checks 2000 unique IDs, and returns all per-drawing/per-category timings. No model execution or paid API call is involved.
