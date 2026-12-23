# GT Sophy: a source-defined time-trial lap

## Source and overlap

Original [Wurman et al. Nature paper](https://www.nature.com/articles/s41586-021-04357-7), freely hosted in full with supplementary material by [coauthor Peter Stone](https://www.cs.utexas.edu/~pstone/Papers/bib2html-links/nature22.pdf). Timings are read from Figure 1 only to 0.1 s, not to invented millisecond precision. The original [author repository](https://github.com/SonyResearch/gt_sophy_public) provides October race videos; no race video was timed.

The separate game-gt-sophy-minute row describes **October head-to-head racing**, with a four-hidden-layer policy. This July 2 time-trial row instead uses two hidden layers and a measured lap work unit. It is a distinct policy/task setting, not a rescaling duplicate.

## Human and AI laps

Main Figure 1e shows 100 laps from the July 2, 2021 time-trial policy on Lago Maggiore GP. The paragraph "Time trials" states that this mean is about equal to the fastest recorded human lap; the comparison uses the same car. Figure 1d describes over 17,700 human best-lap records, and 1e isolates the fastest five. These are leaderboard best laps, not 17,700 timed attempts contributing to the selected human value.

Visual reading of the 0.1-second x-axis in 1e puts the fastest human marker around 114.18 s and the AI histogram center around 114.2 s. Use **114.2 s for each**, rounded to the plot's reliable precision; the two rounded numbers are not equality of exact clocks. The source's own text supports broad match. Human n=1 is the selected fastest recorded lap; the number of earlier attempts that driver made is not reported or counted. AI n=100 is explicitly given in the caption. The AI mean includes those 100 plotted laps; no inference is made about other failed training/evaluation laps outside that plotted sample.

Human time is a single selected best lap read approximately from a plot, not a sample mean. All prior practice and earlier unsuccessful attempts are outside this one-lap inference comparison. Mean AI versus best human does not compare average human reliability, so the different attempt selection is flagged. Both sides use the same lap-time scoring.

The numerical-state/map input advantage is concrete. Humans drive from the rendered view; the AI receives state and track geometry. Conversely humans can change gearing, traction control and brake balance, which the API did not permit the AI to control. Those differences are flagged as different inputs or tools. No human-learning claim is made.

## Policy operations

Main Figure 2 caption explicitly identifies the July 2 time-trial network as 2048×2; the Methods four-layer description and supplementary network table concern **October competitive racing**, so the October architecture is not applied to July laps. Methods "Game environment" states 10 Hz actions. "Actions" describes two continuous controls with Gaussian means and diagonal variances, giving four scalar policy outputs. Only the policy acts; the two Q-networks/target copies are training machinery, not inference helpers. Map transformations, game physics and controller bookkeeping are not neural helper calls.

The listed course representation is 60 three-dimensional points on each of three lines: 540 coordinates. Reconstruct a central 568 input features: 9 velocity/angular-velocity/acceleration components, 4 tyre loads, 4 slip angles, 2 progress sine/cosine terms, 1 surface-inclination scalar, 3 orientation components, 2 barrier/off-course flags and 3 previous-control scalars, plus 540 course coordinates. The source does not publish exact tensor packing or orientation representation. 568 is an explicit estimate; 560–580 tests this small first-layer ambiguity. Time-trial inputs do not add racing opponent slots.

Dominant matrix arithmetic at one multiply and one add per weight:

`2 × (568×2048 + 2048×2048 + 2048×4)`.

Add 4,096 hidden bias additions, 4,096 ReLU operations, 4 output biases and a 20-operation allowance for squashing/variance transforms. This is 10,739,736 FLOPs/action. Sampling/dropout and standardized feature arithmetic are negligible relative to the matrices. 10 actions/s × 114.2 s gives 1,142 nominal policy calls per mean lap, hence **12,264,778,512 FLOPs**. Rare network delays and plot rounding make this a reconstructed mean, not an exact recorded call count. Input dimension 560–580 changes the result by less than 0.5%; half a plotted tenth changes duration-derived work by 0.044%. No training, self-play or critics are added to this inference point.

The July checkpoint was private. Publication on February 9, 2022 is not its public model release; neither is the later commercial Sophy release.

## Reproduction

Python standard library only:

```sh
python3 recompute.py --sources SOURCE_DIR --output NEW_OUTPUT_JSON
```

`recompute.py`, beside this note, reconstructs the arithmetic from the explicit inputs above and records hashes of whatever files are in `SOURCE_DIR`. It refuses existing outputs and refuses writes inside the source directory. It does not run a policy, estimate timings from video length, or digitize the plot; its lap-time inputs are the rounded visual readings.
