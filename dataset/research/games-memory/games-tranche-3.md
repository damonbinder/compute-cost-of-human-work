# Go and simulated racing: inference

FLOPs count model execution with multiply and add separate. The racing rows describe real-time gameplay, not physical driving. Training, rendering and game simulation are outside their inference scope. Numerical recipes and sensitivities are in calculations-tranche-3.py.

## gt2020

Primary source: [Fuchs et al.](https://arxiv.org/html/2008.07971v2), §III-B architecture, §IV conditions, Table I performance, §VI-B evaluation frequency and §VI-H version limitation. Setting A uses Audi TT Cup 2016. Its best AI lap is 75.913 s; best human 76.062 s. This tiny gap supports broadly comparable elite performance, despite the paper's superhuman title. The source's later-update experiments cannot be pooled with these historical timings.

The deployed policy has two 256-unit hidden layers and two control dimensions. Table II gives 13 rangefinders and 10 curvature measurements; §III-B gives velocity 3, acceleration 3, heading 1, prior steering 1 and contact 1. Together these are 32 inputs. Evaluation operates at 60 Hz; training at 10 Hz. Count a Gaussian mean and scale for each of the two control outputs (four scalar outputs). The total learning-system parameter count is not needed to establish the actor width. Only the actor runs during deployment.

Recipe: `2*(32*256 +256*256 +256*4)`, plus hidden biases/ReLUs and 100 operations for output transformations, gives 150,632 FLOPs/action. Multiply by 60 Hz × 60 s. Using the entire advertised parameter total would substantially overcount.

Human 60 s is the task's specified duration, not a completion-time estimate or recorded-attempt statistic. The performance observation is race speed; neither human nor AI completion probability is being inferred. Precision of numerical state versus human visual input is flagged.

## sophy

Primary source: [Wurman et al. author PDF](https://sam.barrettnexus.com/publications/papers/nature22.pdf), printed pp. 227–229/main Fig. 3 and Methods: Game environment, Actions, Features, Training algorithm, and Human–agent differences. The October 2021 team result 104–52 supports above-world-class race performance. The July network and July time-trial results do not establish this architecture's performance.

October policy: four 2048-unit hidden layers, 10 Hz actions, two Gaussian control dimensions. Course geometry contributes 60 3D positions on each of three lines, hence 540 inputs. Vehicle, track and control state add roughly 28; nearby cars add relative position, velocity and acceleration. The exact packed feature width is not reported. The agent gets numerical state; humans can additionally control gearing/traction.

**Reconstruction:** use 640 inputs, approximately 568 base plus up to eight 9-component opponent slots. This is a rounded allowance, not a claim that eight slots were used. Any width from 568 to 740 inputs changes the total only −1.1% to +1.5%, because the three 2048-square hidden matrices dominate. Four Gaussian outputs and small bias/activation/output-transform allowances give 27,820,136 FLOPs/action; 600 actions give 16,692,081,600 FLOPs per minute. Dropout and feature arithmetic are small relative to the matrices; no Q/value network is needed for acting. The inputs are assumed because exact input packing is unresolved.

Human 60 s is exact by the normalized gameplay unit. Team race performance is transferred to one car's minute of control; this does not claim that every minute or car won. It is the same deployed policy and racing activity.

## alphagozero

Primary source: [Silver et al. original paper](https://ai6034.mit.edu/wiki/images/Nature24270_AlphaGoZero.pdf), Fig. 3a; Methods Neural network architecture, Evaluator, Self-play and Evaluation. Fig. 3's 20-block three-day learning curve uses 0.4 s searches and ends above AlphaGo Lee. Evaluator/self-play use 1600 simulations. The Elo scale is anchored through human matches. The separate 100–0 match used long tournament clocks and is **not** the performance result attached here.

The 20 blocks mean one stem plus 19 residual blocks, each with two convolutions. Inputs 19×19×17, width 256. Policy head: 1×1 conv to 2 channels then 722→362. Value head: 1×1 conv to 1 channel then 361→256→1. Random symmetry is one transform per leaf, not an eight-pass ensemble.

**Arithmetic:** spatial MACs sum the stem, 38 residual convolutions and both heads. Count two operations/MAC, inference batchnorm as scale+offset, ReLUs and skip additions. Result 16,224,527,019 FLOPs/evaluation. Ordinary tree reuse retains the next root between moves. The nominal 1600 evaluations give 25,959,243,230,400 FLOPs/move, with no fresh root evaluation added on every move. Terminal leaves may avoid a network call; this is the nominal search recipe, not profiler output. Integer Go rules and tree bookkeeping are not represented as floating-point neural compute.

**Human-time evidence and judgment:** [Fan Hui’s DeepMind-published game-1 commentary](https://deepmind-media.storage.googleapis.com/alphago/pdf-files/english/ls-vs-ag1/LS%20vs%20AG%20-%20G1%20-%20English.pdf), PDF pp. 17–22, reports Lee’s remaining minutes as 90 after move 57, 87 at 61 and 83 after 73. AlphaGo has 78 minutes after 73. Both began with 120 minutes. Lee’s first smoking break is described after 77 (PDF p. 24); the selected prefix precedes it.

These rounded, overlapping prefixes imply own-clock averages of 62.1, 63.9 and 60 seconds per Lee move, not independent timing samples. Through move 73 there are 37 Lee moves: his own clock consumes 37 minutes and AlphaGo’s 42 minutes. Own-clock effort is 60 seconds/move. Adding half the opponent’s clock gives 94.1 seconds; full engagement gives 128.1 seconds. These are engagement scenarios, not measured active-thinking durations or confidence bounds.

Select **60 seconds**, Lee's own clock, with **60 to 128.1 seconds** as the range. Under the convention stated in `chess.md#the-clock-convention`, the own-clock reading is the central, the own-plus-opponent reading is the ceiling, and the low sits at the central because in a title match idle time inside the player's own turn is small and thinking on the opponent's turn is nonnegative. The derivation is in `../alphago-zero/alphago-zero.md#human-active-time`. This transfers an early-game prefix from one long-clock match to a representative elite move; it does not claim a measured full-game mean. The 37 contributing human moves are timed cumulatively in one game prefix; the overlapping clock checkpoints do not add new attempts. Performance is above, based on Fig. 3’s human-anchored Elo assessment, not on a claim that additional human time guarantees matching AI quality; `different_assessment` records that transfer.
