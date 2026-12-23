# Input bits for the physical-task rows

*Created 2026-11-25 15:13.*

This note covers 48 `physical_tasks` rows: robot manipulation, driving, drones, locomotion, surgery, and table tennis. 43 rows have an input figure. Five are blank because the source does not publish the input format: Dex-Net, RT-2, Helix, Sparrow, and PR2 towel, which has `sensor_bits` only. Every number comes from `physical_input.py` in this folder.

Each row covers the same unit of work as its compute figure, and the number of policy calls is the one in the row's compute recipe. The script follows these conventions:

- Images are counted as pixels × channels × 8 bits, which is the uint8 data before float conversion.
- Each new frame counts once. openpilot's 12-channel input is two YUV frames, so each inference adds one 6 × 128 × 256 frame per camera. In SRT-H, the high-level policy's five-frame history at 1 s spacing, refreshed every 3 s, adds one frame per second.
- Low-dimensional state vectors are counted as values × 32 bits, because the policy code feeds them as float32. No source states a storage width. This choice only matters for Cassie and ANYmal, where state is the whole input.
- Text is 1 bit per character and is counted once per unit, even when it is re-sent with every call.
- Self-generated inputs are excluded. These are previous actions, recurrent state and feature buffers, clock or CPG phase, `prev_desired_curv`, and quantities derived from the system's own detector outputs: ball state in table tennis, gate corners in Swift and MonoRace, and the high-level policy's instruction to the low-level policy in SRT-H.
- `input_bits` is the same as `network_input_bits`. `sensor_bits` is the camera stream at native resolution and native rate, filled only where a source states both.
- `input_type` is `variable` wherever the unit is one task completion whose duration depends on the policy. A row is `fixed` when the unit is a fixed time (one minute), a configured episode length (ACT, Mobile ALOHA), or a fixed set of sensing (Dex-Net, Sparrow).

## Per source

**ACT / ALOHA.** [Zhao et al. (2023)](https://arxiv.org/pdf/2304.13705), Sec. IV, describes four Logitech C922x webcams each streaming 480×640 RGB, with control and data recording at 50 Hz, and 14 joint positions. Temporal ensembling queries the policy every step, so the call counts are 800 for cup and 1000 for shoe. One call is 4 × 480 × 640 × 3 × 8 + 14 × 32 = 29,491,648 bits.

**Cassie.** The controller runs at 40 Hz. Its state is 35 proprioceptive values, 2 gait parameters, and 1 speed command. The 2 phase coordinates come from the controller's clock and are excluded. The mean successful run is 25.953 s, so the input is 38 × 32 × 40 × 25.953 = 1.26e6 bits.

**Mobile ALOHA.** The policy reads three 480×640 RGB cameras and 14 proprioceptive values. The episode is 1500 steps, with one call every 32 steps, so there are 47 calls. The 10 warm-up passes reuse the first observation and add no new input. `sensor_bits` assumes the cameras deliver frames at the 50 Hz control rate, the same ALOHA recording setup.

**Swift.** The gate detector takes 384×384 grayscale images at 30 Hz, and a normalized lap is 5.82 s, so the input is 2.06e8 bits. The policy's 31-dim observation is excluded. It mixes visual-inertial odometry state, gate corners derived from the detector, and the previous action. The source does not state the camera's native format.

**ANYmal.** [Miki et al. (2022)](https://arxiv.org/html/2201.08117v1), Table S3, lists these inputs at 50 Hz: command 3, body orientation 3, body velocity 6, joint position 12, joint velocity 12, and height samples 208. That is 244 values over the 4,680 s route. The joint-target history (24) and CPG phase (13) are self-generated and excluded. The joint position and velocity histories (36 + 24) are left out of the central figure; see the alternative counts below. The height samples come from a conventional elevation map. The depth and LiDAR stream that feeds the map is unsized, so `sensor_bits` is blank.

**PR2 towel.** The [ICRA 2010 paper](https://people.eecs.berkeley.edu/~pabbeel/papers/Maitin-ShepardCusumano-TownerLeiAbbeel_ICRA2010.pdf), Sec. V, reports 1,966 stereo pairs from two 3312×4416 (14 MP) color Canon G10 cameras across 50 towels. That gives `sensor_bits` = 39.32 × 2 × 3312 × 4416 × 24 = 2.76e10. The algorithm's input is a foreground crop capped at 2 MP, but no measured crop size is published, so `input_bits` is blank. The 640×480 head stereo pair is used for segmentation a number of times the paper does not give.

**pi0 shirt.** The policy reads three cameras at 224×224, the `IMAGE_RESOLUTION` in the authors' [openpi code](https://github.com/Physical-Intelligence/openpi/blob/main/src/openpi/models/model.py), plus a 14-dim state, over 80 calls. The prompt text is unpublished and omitted. The compute note assumes 20 positions for it.

**Table tennis.** The RSS 2023 system paper (Sec. II.B) feeds the detector raw Bayer crops of 512×1024, single channel, from two Ximea cameras at 125 Hz. The full sensor is 1280×1024. The paper does not state the bit depth, and 8 bits is assumed. The low-level controller also reads 8 joint positions at 50 Hz, verified in [arXiv 2408.03906](https://arxiv.org/html/2408.03906v1). The opponent's paddle pose comes from the PhaseSpace motion-capture system at an unstated size and rate, and is omitted.

**VIMA.** [VIMABench](https://github.com/vimalabs/VIMABench/blob/97e0af11e126fd477c9d81eeabfb6c739021c680/vima_bench/tasks/task_suite/base.py) defaults give two observation views of 128×256 RGB and prompt placeholder images of 128×256. The prompt has two object images in two views and the text template without placeholders, "Put the  into the .", which is 19 characters. The episode has 1.25 calls. In the compute central, the Mask R-CNN detector resizes each view to 667×1333, and the network-input figure uses that resized size. `sensor_bits` uses the native renders. The simulator also returns a segmentation mask, which is not counted.

**OpenVLA.** Each call reads one 224×224 RGB image, over 42.5 calls. The prompt "In: What action should the robot take to put yellow corn on pink plate?\nOut:" is 76 characters and is counted once. The source does not state the Bridge camera's native resolution.

**DAVE-2.** [Bojarski et al. (2016)](https://arxiv.org/abs/1604.07316) gives a 66×200×3 input at 30 frames per second. Over 60 s that is 5.70e8 bits.

**MonoRace.** The camera captures 820×616 at 90 Hz, and each frame is adaptively cropped or resized to 384×384 for GateNet ([arXiv 2601.15222](https://arxiv.org/abs/2601.15222), lines 739–742 and 838–841). The race is 16.59 s. The paper does not state the channel count, and 3 channels is the compute note's central. The grayscale alternative is one third of this figure. The G&CNet's 24-value state at 500 Hz is excluded, as for Swift.

**SRT-H.** [Kim et al. (2025)](https://arxiv.org/abs/2505.10251v2) describes two policies. The high-level policy takes one new 224×224 endoscope frame per second. Its centered crop of the same frame is not counted again. The low-level policy takes the endoscope-left image and two wrist images at 224×224 per call, at 1.5 calls/s, or 1 call/s for the 1/17 grasp share of the procedure. That gives 466.18 calls for the procedure and 27.15, 37.5, and 28.5 calls for the three subtasks. The low-level instruction is the high-level policy's output and is excluded. `sensor_bits` is the 960×540 endoscope-left stream plus two 640×480 wrist streams, all RGB at 30 FPS.

**Physical Intelligence π0.6, π*0.6, and π0.7.** The policies take three 448×448 cameras (π0.6 [model card](https://website.pi-asset.com/pi06star/PI06_model_card.pdf)) at 2.5 chunks per second. The robot-seconds per completed task are 3600 divided by successes per hour, using the same values as `pi_chunk_flops.py`. One chunk is 14,450,688 bits. The state dimension and prompt text are unpublished and omitted.

**openpilot.** The model runs at 20 Hz, 1,200 inferences per minute. Each inference adds one 6×128×256 uint8 frame per camera, from `MODEL_FRAME_SIZE = 512*256*3/2` in [driving.h at v0.8](https://github.com/commaai/openpilot/blob/v0.8/selfdrive/modeld/models/driving.h). That is one camera through v0.8.5 and two from v0.8.16. The small inputs come from the ONNX models' input shapes: desire is 8 float32 per inference, `lateral_control_params` or `action_t` is 2 per inference where present, and `traffic_convention` (2 values) is counted once. For v0.8 this gives 1200 × (1,572,864 + 256) + 64 = 1.888e9, which matches the hand example. `sensor_bits` is the NV12 frame (12 bits/px) that modeld receives at 20 fps, using the sizes in openpilot's `common/transformations/camera.py`. The comma two camera is 1164×874 and is used for v0.8 and v0.8.5. The comma three/3X camera is 1928×1208, two cameras, for v0.8.16 to v0.9.9. v0.11.1 and master also run on hardware with a 1344×760 configuration, so `sensor_bits` is blank there.

**BEHAVIOR.** The policy takes three 224×224 RGB cameras ([arXiv 2512.06951](https://arxiv.org/abs/2512.06951), App. B) and 23-D proprioception at 1.5 cycles per robot-second. The episode length is the mean demonstration duration, the row's central. The report says images were generated at 224×224, but it does not state the simulator's render rate, so `sensor_bits` is blank. The task identity (one of 50 embeddings) is omitted.

**Blank rows.** Dex-Net 2.0 is blank because the paper names the Primesense Carmine 1.08 but gives no depth resolution or bit depth. The network sees 1000 crops of 32×32, but crops of one image count once. RT-2 is blank because the deployed image resolution is not stated; 224 px is the compute note's assumption. Helix is blank because the camera resolution, rate, and token count are undisclosed. Sparrow is blank because the deployed sensing is undisclosed and the compute uses a proxy. PR2 towel has an input blank for the reason given above.

## Per row

| point_id | input_type | input_bits | sensor_bits | evidence |
|---|---|---:|---:|---|
| `act_cup_episode` | fixed | 2.35933e+10 | 2.3593e+10 | stated_format |
| `act_shoe_episode` | fixed | 2.94916e+10 | 2.94912e+10 | stated_format |
| `robo-100m-cassie` | variable | 1.26237e+06 | — | stated_format |
| `robo-cabinet-aloha` | fixed | 1.03959e+09 | 3.31776e+10 | stated_format |
| `robo-drone-swift` | variable | 2.05967e+08 | — | stated_format |
| `robo-grasp-dexnet` | fixed | — | — | — |
| `robo-terrain-anymal` | variable | 1.82707e+09 | — | stated_format |
| `robo-pick-rt2` | variable | — | — | — |
| `robo-package-helix` | variable | — | — | — |
| `robo-towel-pr2` | variable | — | 2.76041e+10 | — |
| `robo-shirt-pi0` | variable | 2.8905e+08 | — | stated_format |
| `robo-binpick` | fixed | — | — | — |
| `physical-table-tennis-dambrosio2024-minute` | fixed | 6.29153e+10 | 1.57286e+11 | stated_format |
| `phys-vima200m-visual-manipulation` | variable | 5.64924e+07 | 5.11183e+06 | stated_format |
| `phys-openvla-corn-placement-demos` | variable | 5.11796e+07 | — | stated_format |
| `physical-dave2-steering-minute` | fixed | 5.7024e+08 | — | stated_format |
| `robo-drone-monorace` | variable | 5.284e+09 | 1.81007e+10 | stated_format |
| `robo-cholecystectomy-srth` | variable | 2.06588e+09 | 2.5855e+11 | stated_format |
| `robo-clip-artery-first-srth` | variable | 1.1988e+08 | 1.47626e+10 | stated_format |
| `robo-clip-artery-third-srth` | variable | 1.65581e+08 | 2.03904e+10 | stated_format |
| `robo-cut-artery-srth` | variable | 1.25841e+08 | 1.54967e+10 | stated_format |
| `robo-shirt-flat-pi06` | variable | 2.65421e+09 | — | stated_format |
| `robo-laundry-fold-pi06` | variable | 6.91788e+09 | — | stated_format |
| `robo-table-bus-pi06` | variable | 2.96932e+09 | — | stated_format |
| `robo-laundry-pickup-pi06` | variable | 1.28641e+09 | — | stated_format |
| `robo-make-bed-pi06` | variable | 5.28684e+09 | — | stated_format |
| `robo-laundry-fold-pistar06` | variable | 2.17122e+09 | — | stated_format |
| `robo-laundry-diverse-pistar06` | variable | 1.56506e+10 | — | stated_format |
| `robo-espresso-pistar06` | variable | 4.53157e+09 | — | stated_format |
| `robo-box-assembly-pistar06` | variable | 9.83784e+09 | — | stated_format |
| `robo-laundry-fold-pi07` | variable | 2.2178e+09 | — | stated_format |
| `robo-laundry-diverse-pi07` | variable | 1.07416e+10 | — | stated_format |
| `robo-espresso-pi07` | variable | 4.70568e+09 | — | stated_format |
| `robo-box-build-pi07` | variable | 6.75212e+09 | — | stated_format |
| `physical-lanekeep-openpilot-v08-minute` | fixed | 1.88774e+09 | 1.46496e+10 | stated_format |
| `physical-lanekeep-openpilot-v085-minute` | fixed | 1.88774e+09 | 1.46496e+10 | stated_format |
| `physical-lanekeep-openpilot-v0816-minute` | fixed | 3.77518e+09 | 6.70759e+10 | stated_format |
| `physical-lanekeep-openpilot-v094-minute` | fixed | 3.77518e+09 | 6.70759e+10 | stated_format |
| `physical-lanekeep-openpilot-v097-minute` | fixed | 3.77526e+09 | 6.70759e+10 | stated_format |
| `physical-lanekeep-openpilot-v099-minute` | fixed | 3.77526e+09 | 6.70759e+10 | stated_format |
| `physical-lanekeep-openpilot-v0111-minute` | fixed | 3.77518e+09 | — | stated_format |
| `physical-lanekeep-openpilot-v0111big-minute` | fixed | 3.77518e+09 | — | stated_format |
| `physical-lanekeep-openpilot-chestnut-minute` | fixed | 3.77526e+09 | — | stated_format |
| `robo-popcorn-behavior-rlc` | variable | 5.8483e+08 | — | stated_format |
| `robo-hotdogs-behavior-rlc` | variable | 1.65205e+09 | — | stated_format |
| `robo-bacon-behavior-rlc` | variable | 1.38755e+09 | — | stated_format |
| `robo-radio-behavior-rlc` | variable | 3.88622e+08 | — | stated_format |
| `robo-boxes-storage-behavior-rlc` | variable | 2.63688e+09 | — | stated_format |

## Alternative counts

1. **Upsampled detector input (VIMA).** The network-input figure counts the detector's 667×1333 resize of a 128×256 render, which is 11× the native figure. Using native resolution gives 5.11e6 bits.
2. **Crop of the same frame (SRT-H).** The high-level policy also receives a separately resized center crop of each endoscope frame. Counting the crop as a second image adds 1 frame/s × 1.20e6 bits, which raises the procedure figure by 18%.
3. **State-vector width.** The script uses 32 bits per value throughout. This determines the whole figure for Cassie (1.26e6) and ANYmal (1.83e9).
4. **ANYmal history channels.** The joint position (36) and velocity (24) histories may be samples at sub-step lags from a faster estimator, in which case they are new data rather than a repeated stack. Including them raises the row by 60/244, or 25%.
5. **Estimator state derived partly from the system's own detector.** These are excluded: Swift's 31-dim observation (about 3e5 bits per lap at float32 for the 15 state values), MonoRace's G&CNet state (up to 24 × 32 × 500 × 16.59 = 6.4e6 bits, 0.1%), and table tennis ball state.
6. **openpilot `nav_features` (v0.9.4).** These are 256 float32 values per inference from the navigation model's map image, zero unless a route is set. Counting them adds 9.8e6 bits, 0.26%.
7. **Unsized extras omitted.** These are the table tennis motion-capture paddle pose, the state and prompt for the PI rows, the BEHAVIOR task identity, and the unused right endoscope image in SRT-H.
8. **Assumed bit depth or channels.** The table tennis raw Bayer depth is assumed to be 8 bits, and the MonoRace channel count is assumed to be 3. Neither is stated in its source.
