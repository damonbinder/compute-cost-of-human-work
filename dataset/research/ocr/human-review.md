# Human baseline review for phototest.tif

The 80-second central estimate is for an ordinary computer user using a text editor and checking the result. Typing all 284 characters plus a flat allowance would understate initial reading and proofing; the calculation instead uses the fact that much of the image's text repeats.

The inspected 640 × 480 image is clear black print with 60 words, one two-digit number, simple punctuation and eight printed lines. After whitespace normalization it contains 284 characters. The 45-character sentence “The quick brown dog jumped over the lazy fox.” occurs four times consecutively. Type the introductory text and that sentence once, then copy and paste the sentence three times. Only 146 characters need fresh entry. Preserve text and punctuation; reproducing the image's line wraps is not required for the normalized-text comparison.

[Dhakal et al.](https://userinterfaces.aalto.fi/136Mkeystrokes/) report 51.56 standard five-character words per minute (SD 20.20), with 1.167% mean uncorrected character error. Participants read and memorized each sentence before typing. Timing runs from first to last keypress, so it excludes initial reading. The speed includes corrections made during typing; multiplying it by a keystrokes-per-character factor would double-count those edits. Their source population is self-selected, mainly young people interested in typing, not a representative sample of all adults.

The measured speed is a transferred work-rate input, not a human timing observation on this image:

| Component | Seconds | Basis |
|---|---:|---|
| Fresh entry | 33.98 | 146 / 5 / 51.56 × 60 |
| Initial reading | 15 | 60 / 238 × 60 = 15.13 seconds using the [original reading-rate meta-analysis](https://biblio.ugent.be/publication/8647789); transfer to this short image |
| Selecting and pasting three repeats | 10 | Allowance for ordinary editor operations and confirming repeat count |
| Final comparison and correction | 20 | Allowance for checking this short, clear source; not a measured proofreading rate |
| Total | 78.98 | Round to 80 seconds |

Without the copying shortcut, typing all 284 characters requires 66.10 seconds at the same rate; adding initial reading and checking gives 101.10 seconds. This is a useful alternative workflow, not the observed population mean.

Inverting mean WPM does not produce mean completion time. Here the rate's coefficient of variation is 0.392. A second-order inverse-rate approximation increases the typing component by about 15.35%, putting the copying workflow at 84.20 seconds and fresh typing at 111.24 seconds. That approximation is a sensitivity calculation, not a fitted speed distribution or a recovered timing statistic. The 80 seconds is therefore a point estimate, not a mean.

A 60–170-second sensitivity range follows from workflow and speed. About 60 seconds represents a fast, copying workflow at the paper's approximate 90th-percentile speed (78 WPM), with 10 seconds reading, 7 seconds copying and 20 seconds checking. About 170 seconds represents fresh typing at its approximate 10th-percentile speed (26 WPM), with 15 seconds reading and 25 seconds checking. These are workflow/population scenarios, not a confidence interval.

The AI's exact output can be checked on this one image. The human target is a checked transcription at comparable quality; no human trial on this image establishes exact accuracy or proves that 20 seconds of checking removes every error. The 1.167% source error rate is unproofread residual error in a different task, not a post-check human score here.

The typing donor has 2,534,400 sentence trials (168,960 × 15), while the reading meta-analysis's passage-attempt count is unrecovered; the combined count is therefore blank.

Reproduce with `python3 research/ocr/review_human.py <sources dir> <new JSON>`. The standard-library calculator reads the source text and assumptions and refuses to overwrite an existing output.
