# Tesseract on a clear printed test image

## perc-ocr-tesseract

The work unit is one complete transcription of the original 640 × 480 `phototest.tif`: 60 words, 286 raw characters, or 284 characters after collapsing whitespace. Text content and punctuation must match; page layout and line wrapping are not part of the human target. The source is a small, clear test image, not a representative full document page or an OCR benchmark average.

The [original image](https://github.com/tesseract-ocr/test/blob/232ff181c66516116ec0e84c4963f70de15050fd/testing/phototest.tif) and [gold transcription](https://github.com/tesseract-ocr/test/blob/232ff181c66516116ec0e84c4963f70de15050fd/testing/phototest.gold.txt) are pinned by their git object hashes in the source repository tree. The local inference run uses the original English float `tessdata_best` weights, Tesseract 5.5.1, `--oem 1`, `--psm 3` and no orientation-detection model. Its output equals the raw gold byte-for-byte, including whitespace.

### Neural operations

The counts come from instrumenting the original [Tesseract 5.5.1 source](https://github.com/tesseract-ocr/tesseract/tree/5.5.1). The counter measures actual executed logical neural arithmetic, including any network passes made by recognition; it does not estimate GPU utilization, multiply latency by hardware throughput, or infer cost from the number of output characters.

| Component | Counted operations |
|---|---:|
| Weight dot products: 2,131,653,952 multiply-adds × 2 | 4,263,307,904 |
| Bias additions | 9,701,993 |
| Tanh/logistic lookup interpolation and sign arithmetic | 72,118,822 |
| Recurrent elementwise state/output arithmetic | 7,389,440 |
| Softmax subtraction, accumulation and division | 417,915 |
| Softmax exponential evaluations, counted once each | 139,305 |
| Total | 4,353,075,379 |

`weightmatrix.cpp` covers the LSTM gate matrices and fully connected layers. Convolution in this engine is implemented by rearranging neighborhoods in `convolve.cpp` followed by a fully connected layer; its weight arithmetic is therefore already counted. It is not a missing separate convolution. Both directions and all actually executed recurrent timesteps pass through the counter.

The extended counter records 1,847,360 hidden-state positions, giving exactly four elementwise operations per position. There are no true 2D-LSTM timesteps in this run. Fully connected activations include 2,173,248 tanh positions and 139,305 softmax positions; four gate biases per hidden position plus these fully connected outputs reproduce all 9,701,993 bias additions. Tanh and logistic functions use lookup-table interpolation, with arithmetic counted along the actual branches. Recursive negative-argument calls appear in diagnostic invocation counts; their arithmetic is counted once per executed instruction in the source.

Comparisons, indexing, memory copies, integer bookkeeping, classical image/page analysis and beam decoding are outside this neural arithmetic count. An exponential is counted as one nonlinear operation, not as an asserted number of machine instructions. Even assigning 100 operations per exponential would give 4,366,866,574 operations, only 0.32% above the central convention. No arbitrary overhead factor is added.

Builds disable OpenMP so the simple counters cannot race. The instrumented build's output is identical to the gold transcription. `calculate.py` checks arithmetic, source hashes and transcript equality against the counter log.

### Human trial

One person transcribed `phototest.tif` once, on 2026-12-15, as a self test by the dataset's author: the image appeared when a timer started, the text was typed into a plain text box with no copy and paste, and the timer stopped when the typist judged the text finished. The result was 43.0 seconds, with 59 of the 60 words and 282 of the 284 whitespace-normalized characters correct. The one error was "teh" for "the" in the third repeat of the sentence, left uncorrected. The typist is fast, at about 80 words per minute on this text against the 51.56 of the typing study used below.

The network's output is exact and the person's has one transposition in 60 words, so the row is `match`. The 43 seconds is the low end of the human time and not its central value, because the row describes a typist of average speed.

### Human estimate

The image is legible and contains the same 45-character sentence four times. A normal text editor allows the human to type the introduction and that sentence once, then copy and paste the three repeats. This leaves 146 characters of fresh text entry.

[Dhakal et al.](https://userinterfaces.aalto.fi/136Mkeystrokes/) report 51.56 standard five-character words per minute. Applying that rate gives 33.98 seconds of fresh entry. Add 15 seconds for initial reading, 10 seconds for selecting/pasting the repeats and 20 seconds for final comparison and correction: 78.98 seconds, rounded to **80 seconds**. These additions are estimates for this inspected source, not measured human work on the image. A [reading-rate meta-analysis](https://biblio.ugent.be/publication/8647789) reports 238 words/minute for adult English nonfiction; 60 words at that rate takes 15.13 seconds. It calibrates initial reading, not proofreading.

The typing study starts timing at the first keypress after participants have read the sentence. Its WPM already includes corrections during typing, so no additional keystrokes-per-character multiplier is applied. The original uncorrected error rate, 1.167%, is not a post-proofreading accuracy measurement. The human level is the measured trial described under "Human trial" above.

Typing everything afresh at the same rate, then reading/checking, gives about 101 seconds. Inverting a mean rate does not establish the mean of completion times. A second-order speed-dispersion sensitivity increases the copying workflow to 84.2 seconds and the fresh-typing workflow to 111.2 seconds; neither is a recovered empirical mean. Thus the human statistic is a point estimate and its evidence is transferred timings.

The range is 43 to 170 seconds. Its low end is the measured trial above, which is faster than the 60 seconds estimated for fast copying at the source's approximate 78 WPM upper-decile speed. Its high end is slower fresh typing at the approximate 26 WPM lower-decile speed plus stated checking allowances. It is a workflow/population sensitivity, not a confidence interval. The source participants were self-selected and mainly young people interested in typing. The typing donor contains 2,534,400 sentence trials (168,960 included participants × 15), after the source's participant-level quality and technical exclusions. The initial-reading component also uses a reading-rate meta-analysis whose passage-attempt count is not established here. The attempt count is blank for the combined donors, rather than presenting the known typing count as the complete sample. [Detailed human arithmetic](human-review.md) gives the derivation.

## tesseract-eng-best-2017-09-14

The model record identifies the original English `tessdata_best` weights, not the release date of the later engine executable. The [initial public import](https://github.com/tesseract-ocr/tessdata_best/commit/9ddc24e750eec0994223a9edc3fcb434a2244f3b) is dated September 14, 2017, and credits Ray Smith. The weights' git object hash matches `eng.traineddata` in the original import tree. These English weights are credited to Google. The loaded network reports **1,461,007 stored weights**, including biases. Their total alone does not determine inference compute because different layers process different image/recurrent positions.

## Reproduction

From the dataset root:

```sh
sh research/ocr/reproduce.sh <sources dir> <new output dir>
```

The output directory must not exist. Required tools are Python 3, CMake, a C++ compiler, pkg-config and Leptonica development libraries. The script unpacks the original Tesseract source into the new directory, applies `instrument.py`, builds without OpenMP, runs recognition and writes the arithmetic and human-estimate checks. `instrumentation.patch` is a readable diff of the same changes. No download is required. A fresh-source rebuild reproduces the counter log, transcript, TSV and both calculation outputs byte-for-byte.

To recompute from an existing counter log without compiling:

```sh
python3 research/ocr/calculate.py <sources dir> <counter log> <transcript> <new JSON>
python3 research/ocr/review_human.py <sources dir> <new JSON>
```
