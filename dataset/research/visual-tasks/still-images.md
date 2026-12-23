# Single-image tasks done at a person's level

*Created 2026-12-15 14:01.*

Seventeen rows, each pairing one network that reads a single still image (or a fixed set of images, such as a face pair or a four-view mammogram) with a person doing the same judgment. Five are cheaper networks on tasks already in the dataset, two are new image sets that share a task name with an existing row, and ten are new tasks. Each row is the cheapest network found that scores at or above the person on the benchmark's own metric.

Conventions used throughout:

- **Compute** is FLOP per unit of work at 2 per multiply-accumulate (MAC). Where a paper reports "FLOPs", the note says whether the figure is MACs or 2 × MACs and how that was settled. Integer (int8) multiply-accumulates also count as two FLOP. Biases, activations and pooling are left out; they add a few percent to a convolutional network. The fvcore counts below also include one operation per batch-normalized value, about 0.2% of a ResNet's total.
- **Input** is the number of pixel values the network receives after its fixed preprocessing (resizing, cropping) times the bits each is stored in, normally 8 per colour channel. Padding added by the preprocessing is not counted. Crops or augmented copies of the same image count once.
- **A person's level** comes from a second person's labels scored on the benchmark's metric, a published study of people, or a published study on a close task. When the human evidence comes from a close task, a different population, or a converted measure, the row says so in `comparison_issues`.
- **Human time** is the person's whole active time on the unit of work, derived from published timings where they exist.

Two scripts beside this note carry the arithmetic, and the figures they produce are stated in each section below. `count_still_images.py` counts MACs with fvcore on the networks whose code is public (InceptionV3, EfficientNet-B2, ResNet-152, ViT-Tiny, the MedMNIST ResNet-18, MetaFormer-0 and UniAD). `still_images_arithmetic.py` multiplies out every other figure (compute scaling, the Llama recipe, input bits and human times). Both take an explicit output path. Four more scripts reproduce human-level figures (`keypoints_human_ap.py`, `crowd_30s_conversion.py`, `galaxy10_single_volunteer.py` with `galaxy10_fetch_labels.py`, and `blood_agreement.py`), and `tesseract-fast/` holds the instrumented Tesseract run.

## Shared timing evidence

### Dermoscopy diagnosis timing

[Dreiseitl, Pivec and Binder (2012)](https://pubmed.ncbi.nlm.nih.gov/22209476/) recorded 16 physicians diagnosing 28 digital dermoscopy images each on a screen, with an eye tracker. Mean time to diagnosis was 6.61 s for physicians with little expertise, 6.19 s for intermediate and 3.17 s for experts. Group sizes are not given in the abstract. This is the only measured timing found for a single-image medical judgment of this kind, and it is used for the MClass-D melanoma row and, as a transfer to a different domain, for the two defect-detection rows.

### COCO annotation stages

[Lin et al. (2014)](https://arxiv.org/abs/1405.0312), section 4, describe COCO's crowd pipeline on 328,000 images. Category labeling, in which a worker checks 11 super-categories and drags an icon onto one instance of each category present, took about 20,000 worker hours with 8 workers per image. Instance spotting, in which workers place a cross on every instance of each category found, took about 10,000 worker hours with 8 workers per image. Segmenting took "over 22 worker hours per 1,000 segmentations". Per image and per worker pass:

$$
\frac{20{,}000 \times 3600}{328{,}000 \times 8} = 27.4\ \text{s}, \qquad \frac{10{,}000 \times 3600}{328{,}000 \times 8} = 13.7\ \text{s}, \qquad \frac{22 \times 3600}{1000} = 79.2\ \text{s per outline}.
$$

For boxes, [Papadopoulos et al. (2017)](https://arxiv.org/abs/1708.02750), section 2, quote the ILSVRC protocol's median times: 25.5 s to draw a box and 9.0 s to verify it, 34.5 s together; their own extreme-clicking method takes 7.0 s per box at the same quality. COCO val2017 has 36,781 instance annotations on 5,000 images (`instances_val2017.json`), 7.36 per image.

### Zooniverse classification timing

[Ahuja et al. (2021)](https://arxiv.org/abs/2110.07750), Tables 1 and 2, report classification times from the Snapshot Safari projects on Zooniverse between July 2017 and June 2019, after removing the slowest 5% of classifications. For Snapshot Serengeti (189,295 subjects, 2,224,936 classifications) the mean time per subject is 17.06 s and the median 9 s. By content, blank subjects take 8.32 s on average and single-species subjects 27.62 s (8,354 subjects).

## perc-imagenet-effnet-b2-ns

Same task, human time and human cohort as the existing EfficientNet-B7 row: one ImageNet validation image, 26 s, a trained cohort averaging 82.1% top-1 ([Shankar et al. (2020)](https://proceedings.mlr.press/v119/shankar20c/shankar20c-supp.pdf), Table 4).

**Score.** [Xie et al. (2020)](https://arxiv.org/abs/1911.04252v2), Table 9, row "Noisy Student Training (B2, L2)": 82.4% top-1 and 96.3% top-5 with 9.2M parameters, the B2 student trained with the EfficientNet-L2 teacher. Version 1 of the paper (2019-11-11) gives 82.2% for this model; 82.4% first appears in version 2 (2020-01-07). The [EfficientNet README](https://github.com/tensorflow/tpu/blob/master/models/official/efficientnet/README.md) links the released `noisy_student_efficientnet-b2` checkpoint at 82.4% and notes that the Noisy Student results are "derived from baselines that don't use holdout eval set". Evaluation is one centre crop at 260 × 260 with no test-time augmentation. At 82.4% against 82.1% the label is match.

**Compute.** The TensorFlow-padding EfficientNet-B2 (timm `tf_efficientnet_b2`, the architecture of the released checkpoint) counts 1,021,308,768 MAC at 260 × 260, so **2.043e9 FLOP**. EfficientNet's own table gives 1.0B "FLOPS", the same count in MACs.

**Input.** 260 × 260 × 3 × 8 = **1,622,400 bits**.

## perc-mnist-munas

Same task, human time and human level as the LeNet-5 row: one clean MNIST digit, 1.5 s, and the NIST measurements of people on the digits the MNIST test set was drawn from (0.71% to 1.57% error), set out in `research/mnist/mnist.md#human-accuracy`.

**Score.** [Liberis et al. (2020)](https://arxiv.org/abs/2010.14246), Table 2, MNIST row "µNAS (1174 steps, 1 GPU-day)": 99.19% accuracy on the held-out test set, model size 480 bytes, 28.6 K MACs. Appendix A.2 says the models were quantized to 8-bit integers after training with no loss in accuracy. Match.

**Compute.** 2 × 28,600 = **57,200 FLOP**. The searched architecture is not published, so the paper's MAC figure cannot be rebuilt from a layer list.

**Input.** 28 × 28 × 8 = **6,272 bits**, the same as the file.

## perc-faceverif-shufflefacenet

Same task, human time and human baseline as the ArcFace row: one tightly cropped LFW face pair, 30 s, a pooled human figure of 97.53% from [Kumar et al. (2009)](https://www.cs.columbia.edu/CAVE/publications/pdfs/Kumar_ICCV09.pdf).

**Score.** [Martínez-Díaz et al. (2019)](https://openaccess.thecvf.com/content_ICCVW_2019/papers/LSR/Martindez-Diaz_ShuffleFaceNet_A_Lightweight_Face_Architecture_for_Efficient_and_Highly-Accurate_Face_ICCVW_2019_paper.pdf), Table 2: ShuffleFaceNet 0.5× with CosFace loss, 99.23 ± 0.5% on the standard 6,000-pair, ten-fold LFW protocol. The same network reaches 99.07% with ArcFace loss and 96.87% with softmax, so the label does not depend on picking the best loss. LFW, CFP and AgeDB serve as validation sets during training, as in the ArcFace row. Above: 0.77% errors against the people's 2.47%.

**Compute.** Table 2 gives 66.9M FLOPs per 112 × 112 face. This is 2 × MAC: ShuffleNetV2 0.5× costs 41M MAC at 224, and ShuffleFaceNet keeps its body at 56 × 56 after a stride-2 first convolution on a 112 input and replaces the 1,000-way classifier with a small embedding head, which comes to about 34M MAC, half of 66.9M. Two faces per pair give 2 × 66.9M = **1.338e8 FLOP**. Whether embeddings were averaged with a flipped copy is not stated; doing so would double the figure.

**Input.** Two aligned crops of 112 × 112 × 3 at 8 bits: **602,112 bits**, from LFW's 250 × 250 files (3,000,000 bits for the pair).

## perc-ocr-tesseract-fast

Same image, gold text, human time and criterion as the `tessdata_best` row: the 60-word `phototest.tif`, transcribed exactly, against 80 s for a person producing checked text.

**Run.** Tesseract 5.5.1 was built with the dataset's existing OCR instrumentation (`research/ocr/instrument.py`) plus an extension that adds the same counters to the integer matrix path, which the `tessdata_fast` models use and the float `tessdata_best` model does not (`tesseract-fast/tesseract_fast_instrument_int.py`). The run used the English `tessdata_fast` weights from the [single 2017-09-14 commit](https://github.com/tesseract-ocr/tessdata_fast/commit/923915d4ced2a7235221788285785a29c4a42d4a), with `--oem 1 --psm 3`. The loaded network is `[1,36,0,1Ct3,3,16Mp3,3Lfys48Lfx96Lrx96Lfx192O1c1]`, the specification [Tesseract's documentation lists](https://tesseract-ocr.github.io/tessdoc/Data-Files-in-tessdata_fast) for `eng` in `tessdata_fast`, with 385,807 weights. Its output matches [the gold text](https://github.com/tesseract-ocr/test/blob/232ff181c66516116ec0e84c4963f70de15050fd/testing/phototest.gold.txt) byte for byte. The run script and the SHA-256 hashes of the weights, image and gold text are in `tesseract-fast/`. The counters the run printed were 670,874,112 weight MACs, 7,131,753 bias additions, 51,354,752 operations of tanh and logistic arithmetic, 4,819,200 of recurrent elementwise arithmetic, 417,915 of softmax arithmetic and 139,305 exponentials.

**Compute.** On the existing row's recipe:

$$
2 \times 670{,}874{,}112 + 7{,}131{,}753 + 51{,}354{,}752 + 4{,}819{,}200 + 417{,}915 + 139{,}305 = 1{,}405{,}611{,}149\ \text{FLOP},
$$

the terms being weight MACs, bias additions, tanh and logistic arithmetic, recurrent elementwise arithmetic, softmax arithmetic and exponentials. Counting the weight MACs from the specification over the page's 1,255 output columns gives 670,832,640, within 0.01% of the measured count.

**Input.** Both models take text lines rescaled to 36 pixels high, and both runs segment the page the same way, so the input is the existing row's measured **1,086,624 bits** (307,200 bits in the 1-bit 640 × 480 file).

## perc-geolocation-fairlocator-llama32-11b

Same 100-image subset, three-label answer, student baseline and 45 s human time as the GPT-4o row.

**Score.** FairLocator ([EMNLP 2025](https://aclanthology.org/2025.emnlp-main.910.pdf)), Table 6: Llama-3.2-11B-Vision 76.7 / 59.0 / 32.3% continent, country and city accuracy, against university students at 33.7 / 9.5 / 1.7%. Above.

**Workload.** [`Query.py`](https://github.com/limenlp/FairLocator/blob/f9722e9a3315882933b4414a3567256777c48168/Query.py) sends each image to `meta-llama/Llama-3.2-11B-Vision-Instruct` on DeepInfra's hosted endpoint and passes every answer to `GPT4oExtract`, a GPT-4o call that pulls out the location fields and decides whether to retry. Token counts, output length and the retry rate are taken from the GPT-4o row's note so the two rows are comparable: 390 prompt and 400 output tokens for the primary call, 543 input and 40 output tokens for the helper, and a 5% chance of an invalid answer per pair, which gives 1 + 0.05 + … + 0.05⁴ = 1.0526 expected pairs.

**Llama compute.** From the published [configuration](https://huggingface.co/unsloth/Llama-3.2-11B-Vision-Instruct/blob/main/config.json): a 40-layer, 1,280-wide vision tower (MLP 5,120) on 560 × 560 tiles of 14-pixel patches, 1,601 positions per tile, up to four tiles; a 40-layer text decoder of width 4,096 (MLP 14,336, 8 key-value heads), eight of whose layers cross-attend to the image tokens. The text side has 9,774,858,240 weight-matrix and embedding parameters; per text position the active count leaves out the input embedding and the cross-attention key and value projections, which act on image tokens, giving 9,182,380,032.

The image is 640 × 537. Llama's tiling picks the canvas with the smallest upscaling, 560 × 1,120, two tiles side by side (`get_optimal_tiled_canvas` in Hugging Face Transformers 4.46). The same implementation zero-pads every image to four tile slots (`pack_images`) and its vision model reshapes all four into the batch, so four slots are assumed; the hosted endpoint's implementation is not known, and two slots would lower the total by 6.1e12.

| Component | FLOP per call |
|---|---:|
| Vision tower weights, 2 × 786.4M × 1,601 × 4 | 1.007e13 |
| Vision tower attention, 4 × 40 × 1,280 × 1,601² × 4 | 2.10e12 |
| Projector 7,680 → 4,096 over 6,404 image tokens | 4.03e11 |
| Cross-attention keys and values over image tokens | 8.60e11 |
| Text weights, 2 × 9.182e9 × 790 positions | 1.451e13 |
| Text self-attention, 4 × 32 × 4,096 × 395 × 790 | 1.64e11 |
| Text cross-attention, 4 × 8 × 4,096 × 6,404 × 790 | 6.63e11 |
| Llama total | 2.877e13 |

The mean attended text context of 395 is the length-weighted mean over 390 prompt positions (each attending to half the prompt on average) and 400 output positions (attending to the prompt plus half the output).

**Helper.** At the GPT-4o row's assumed 50B active parameters (1e11 FLOP per token) and its attention shape of 41 layers by 8,064: 583 × 1e11 plus 4 × 41 × 8,064 × 291.5 × 583 of attention gives 5.852e13 per call.

**Total.** (2.877e13 + 5.852e13) × 1.0526 = **9.19e13 FLOP**, of which 67% is the GPT-4o helper. The helper is part of the benchmark's own pipeline and is counted as in the GPT-4o row. The text-token workload is (390 + 400 + 543 + 40) × 1.0526 = 1,445.26 tokens. The `attention_ratio` of 0.0113 is 2 × 32 × 4,096 × 395 / 9.182e9 for the self-attention alone; the cross-attention and vision-tower attention are in the table.

**Input.** The image as the model receives it, 640 × 537 scaled to 668 × 560 inside a two-tile canvas: 668 × 560 × 3 × 8 = 8,977,920 bits, plus the 2,321 characters of prompt text counted in the GPT-4o row, **8,980,241 bits**. The file is 640 × 537 × 3 × 8 = 8,248,320 bits, 8,250,641 with the prompt.

## perc-skin-mclassd-inceptionv3

**Task.** MClass-D ([Brinker et al. (2019)](https://doi.org/10.1016/j.ejca.2018.12.016)) is 100 dermoscopic images from the ISIC archive, 20 histology-confirmed melanomas and 80 nevi. Dermatologists at 12 German university hospitals answered an online questionnaire, choosing for each image "biopsy/further treatment" or "reassure the patient", on desktop screens with digital zoom. This is a different image set and reader group from the existing Esteva et al. row, so it is a separate task.

**Score.** [Pham et al. (2021)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8410796/), Table 1, "Performance of original InceptionV3":

| Loss | Test-10 AUC | Test-10 sens. | Test-10 spec. | MClass-D AUC | MClass-D sens. | MClass-D spec. |
|---|---:|---:|---:|---:|---:|---:|
| Binary cross-entropy | 90.6 | 61.8 | 96.1 | 84.0 | 55.0 | 95.0 |
| Focal loss | 89.7 | 46.2 | 98.6 | 85.4 | 35.0 | 98.8 |
| Mean squared error | 87.5 | 73.1 | 84.2 | 89.8 | 80.0 | 83.8 |

The paper trains these as baselines and moves on to DenseNet169, describing InceptionV3 as underfitting and saying it "does not always converge during training". It does not select among the three losses; this row takes the mean-squared-error version because it is the one that beats the dermatologists on both sensitivity and specificity. That choice is made on MClass-D itself, and on the paper's own test split (Test-10) the same version is the worst of the three. The paper removes the MClass-D images from its training data.

**Human level.** Brinker et al., Table 1: all 157 dermatologists, sensitivity 74.11%, specificity 60.02%, "ROC" 0.671, which the paper defines for yes-or-no answers as the mean of sensitivity and specificity. It is one operating point, not an area under a curve. The best dermatologist reaches 0.769. On the same measure the mean-squared-error InceptionV3 at its default threshold scores (80.0 + 83.8)/2 = 81.9%, above every dermatologist; the binary cross-entropy version scores 75.0%, still above the mean dermatologist. Above.

**Compute.** Images are "center cropped, resized to the size of 256 × 192 px". InceptionV3 at 192 × 256 with a 2,048-1,024-512-1 classifier head counts 2,770,125,440 MAC, **5.540e9 FLOP**. The head is an assumption (the cited code repository is no longer available); it is 2.6M MAC, under 0.1% of the total.

**Input.** 256 × 192 × 3 × 8 = **1,179,648 bits**.

**Human time.** The MClass-D readers were 56.1% residents and 43.9% board-certified dermatologists (Brinker et al., section 3.1.1.1). Mapping residents to the mean of the little- and intermediate-expertise groups in the [dermoscopy timing study](#dermoscopy-diagnosis-timing), (6.61 + 6.19)/2 = 6.40 s, and board-certified dermatologists to the experts' 3.17 s:

$$
0.561 \times 6.40 + 0.439 \times 3.17 = 4.98 \approx 5\ \text{s}.
$$

The bounds are the two ends of the mapping: every reader as fast as the experts, 3.2 s, or as slow as the least expert group, 6.6 s. The donor sample is 16 physicians × 28 images = 448 diagnoses. The MClass-D readers also chose a management option in a web form, which the donor's "time until diagnosis" may not include.

## perc-mammo-nyu-gmic

**Task.** The NYU reader study ([Wu et al. (2019)](https://arxiv.org/abs/1903.08297)): 14 readers, 12 attending radiologists with 2 to 25 years of experience, a resident and a medical student, each gave a 0 to 100% probability of malignancy for each breast in 720 screening exams (1,440 breasts, 62 malignant, 356 benign), after 20 practice exams. Readers saw the images only, with no prior exams or clinical data. This is a different image set, reader group and metric from the existing McKinney et al. row, so it is a separate task.

**Score.** [Shen et al. (2020)](https://arxiv.org/abs/2002.07613), section 3.4: the average of the top five GMIC-ResNet-18 models reaches breast-level AUC 0.891 on the reader-study set; the readers' AUCs range from 0.705 to 0.860, mean 0.778. The readers' AUCs come from their probability estimates, so both sides are areas under ROC curves. The ensemble is above every reader, so the label does not depend on including the resident and the student. Above.

**Compute.** Section 3.2: "During test phase, we similarly apply data augmentation and average predictions over 10 random augmentations to compute the prediction for a given image." Table 1 gives GMIC-ResNet-18 122B "FLOPs" per exam of four images. These are MACs: ResNet-34 costs 3.6 GMAC at 224 × 224, and scaled to the 2,944 × 1,920 input and four views it gives 3.6e9 × (2,944 × 1,920 / 224²) × 4 = 1,622e9, the table's figure for ResNet-34. Five models, ten augmentations each:

$$
5 \times 10 \times 122 \times 10^{9} \times 2 = 1.22 \times 10^{13}\ \text{FLOP per exam}.
$$

The public GMIC code runs one pass per model, which would give 1.22e12; the 0.891 is reported under the paper's test protocol, so the row uses ten passes.

**Input.** Four views cropped to 2,944 × 1,920; the [GMIC repository](https://github.com/nyukat/GMIC) says the original mammograms are 12-bit and stored rescaled in 16-bit PNG files. 4 × 2,944 × 1,920 × 12 = **271,319,040 bits**. The augmentations are copies of the same images and count once.

**Human time.** No reading time is published for the reader study. [Haygood et al. (2009)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4124527/) timed four attending radiologists reading clinical screening mammograms, from opening the case to entering the report. Table 3 gives a mean of 167 s for four-view digital exams; the paper also cites about 11 s per case for mechanical transitions between cases, which a reader-study participant scoring a queue of exams does not repeat in the same way. Central 167 − 11 = **156 s**. The four radiologists' mean digital reading times run from 171 to 300 s against the overall mean of 240 s; applying that spread to the four-view figure gives 167 × 171/240 − 11 = 108 s and 167 × 300/240 − 11 = 198 s. The clinical time includes report entry and, for some exams, comparison with prior images, which the reader study did not have; the reader-study case mix was enriched with biopsied cases, which takes longer per exam. Neither is timed separately.

## perc-coco-det-yolo26s

**Task.** One COCO val2017 photograph: find every instance of the 80 categories and box it with its label. Metric: box AP averaged over IoU 0.50 to 0.95.

**Human level.** Sama re-annotated all COCO images with trained annotators whose work was checked by QA specialists ([Zimmermann et al. (2023)](https://arxiv.org/abs/2311.02709), section 2). Annotators started from COCO's labels and could keep, modify or discard them; their instructions asked for polygons as tight as possible, split large crowds into individuals and ignored objects under 10 × 10 pixels. Table 2 scores Sama-COCO as predictions against the MS-COCO val annotations: box AP 48.298. A person's labels carry no confidence ranking, so every instance is scored at equal confidence. Of 36,335 non-crowd COCO instances, none has an identical Sama polygon and 2.5% have a same-class Sama box at IoU above 0.99, so the outlines were redrawn; the pre-loaded labels may still have helped the annotators find objects.

**Network.** The cheapest network at or above 48.3 is YOLO26s. The [Ultralytics detection table](https://docs.ultralytics.com/tasks/detect/) gives YOLO26s, at 640 pixels, mAP 50–95 of 48.6 with its non-maximum-suppression head and 47.8 with its end-to-end head, single-model single-scale on COCO val2017, with 9.5M parameters and 20.9 GFLOPs. Match.

**Compute.** Ultralytics computes GFLOPs as thop's MAC count × 2 (`ultralytics.utils.torch_utils.get_flops`), and building `yolo26s.yaml` with ultralytics 8.4.234 gives 20.93 GFLOP fused. The figure is for a 640 × 640 input. Validation letterboxes each image to a long side of 640 and pads the short side only to a multiple of 32; over the 5,000 val2017 images the mean padded input is 300,655 pixels, 0.734 of 640². Scaling: 20.933e9 × 0.734 = **1.537e10 FLOP**. Non-maximum suppression is not neural arithmetic and is left out.

**Input.** The mean resized content of a val2017 image is 293,277 pixels (long side 640): 293,277 × 3 × 8 = **7,038,655 bits**.

**Human time.** One person doing all stages for one image, from the [COCO stage timings](#coco-annotation-stages): category labeling 27.4 s, instance spotting 13.7 s, then a box for each of 7.36 instances.

| Box time per instance | Source | Total (s) |
|---|---|---:|
| 25.5 s, drawing one box | ILSVRC protocol median | 229 |
| 7.0 s, extreme clicking | Papadopoulos et al. | 93 |
| 34.5 s, drawing plus verification | ILSVRC protocol medians | 295 |

The central value, 27.4 + 13.7 + 7.36 × 25.5 = 229 s, uses the conventional drawing time; the bounds use the fastest method of equal quality and the full draw-and-verify protocol. The timing populations are Amazon Mechanical Turk workers, and the human level comes from professional annotators drawing polygons, which take longer than boxes.

## perc-coco-seg-yolo26m

**Task.** One COCO val2017 photograph: find every instance of the 80 categories and outline it with its label. Metric: mask AP over IoU 0.50 to 0.95.

**Human level.** The same Sama-COCO comparison as the detection row, scored on masks: Zimmermann et al., Table 2, mask AP 41.744.

**Network.** The [Ultralytics segmentation table](https://docs.ultralytics.com/tasks/segment/) reports end-to-end scores only. YOLO26s-seg scores mask AP 40.0, below the person; YOLO26m-seg scores 44.1 with 23.6M parameters and 121.7 GFLOPs. Match.

**Compute.** Building `yolo26m-seg.yaml` gives 121.74 GFLOP fused at 640 × 640; scaled by the same 0.734 rectangular-input ratio as the detection row, **8.936e10 FLOP**.

**Input.** As the detection row, **7,038,655 bits**.

**Human time.** Category labeling 27.4 s and instance spotting 13.7 s, then an outline for each of 7.36 instances at 79.2 s:

$$
27.4 + 13.7 + 7.36 \times 79.2 = 624\ \text{s}.
$$

COCO's "over 22 worker hours per 1,000 segmentations" is itself a floor, and no second timing of whole-image outlining was found, so no range is given.

## perc-coco-keypoints-rtmpose-s

**Task.** One COCO val2017 photograph: mark the 17 body keypoints of every person. Metric: keypoint AP over object keypoint similarity (OKS) 0.50 to 0.95.

**Human level.** COCO annotated 5,000 val images twice to set the OKS tolerances, and the [keypoint evaluation page](https://cocodataset.org/#keypoints-eval) plots the distribution of OKS between the two human annotations of each person ([figure](https://cocodataset.org/images/keypoints-oks-person.png)). The page states that human performance is nearly perfect at OKS 0.50 (95%), that median human OKS is about 0.91, and that 1 to 2% of annotations are outliers such as left-right swaps. `keypoints_human_ap.py` digitizes the green curve (the read-off heights sum to 0.999, the fraction at 0.50 or above comes out 0.949 and the median 0.905) and gives the fraction F(t) of people at or above each threshold:

| OKS threshold | 0.50 | 0.55 | 0.60 | 0.65 | 0.70 | 0.75 | 0.80 | 0.85 | 0.90 | 0.95 |
|---|---|---|---|---|---|---|---|---|---|---|
| F(t) | 0.949 | 0.942 | 0.933 | 0.921 | 0.899 | 0.868 | 0.815 | 0.719 | 0.542 | 0.189 |

The second annotator labelled the same people, so precision and recall at each threshold are both F(t) and AP is close to F(t)². The mean of F(t)² is 0.658; simulating COCO's 101-point AP with equal confidence on 6,352 people gives **66.0**. This leaves out finding the people, which the network's score includes.

**Network.** [Jiang et al. (2023)](https://arxiv.org/abs/2303.07399), Table 4: RTMPose-s with the RTMDet-nano person detector at 320 × 320, 68.5 AP on COCO val2017, no flip test. RTMPose-t with the same detector scores 64.4. Match.

**Compute.** Table 4 gives 0.68 GFLOPs for the RTMPose-s pose network per 256 × 192 crop; Table 12 lists the RTMDet-nano detector at 320 × 320 as 0.31. Table 5, which sums detector and pose network, implies 0.31, 0.30 and 0.31 for the detector under RTMPose-t, -m and -l (0.67 − 0.36, 2.23 − 1.93, 4.47 − 4.16); its RTMPose-s row implies 0.23 and is the odd one out. These are MACs, from the OpenMMLab counter: the RTMDet paper's comparison table ([Lyu et al. (2022)](https://arxiv.org/abs/2212.07784), Table 2), from the same counter, lists YOLOX-s at 13.4 G, half the 26.8 GFLOPs the [YOLOX paper](https://arxiv.org/abs/2107.08430) itself reports for it. The pose network runs once per detected person; the detections are not published, so the row assumes one per annotated person, 11,004 person instances / 5,000 images = 2.2:

$$
2 \times (0.31 + 2.2 \times 0.68) \times 10^{9} = 3.61 \times 10^{9}\ \text{FLOP}.
$$

**Input.** The detector sees the image at a long side of 320, 293,277 / 4 = 73,319 content pixels; the crops are resampled at higher resolution, 2.2 × 256 × 192 = 108,134 pixels. (73,319 + 108,134) × 3 × 8 = **4,355,830 bits**.

**Human time.** [Cormier et al. (2021)](https://openaccess.thecvf.com/content/ICCV2021W/ILDAV/papers/Cormier_Interactive_Labeling_for_Human_Pose_Estimation_in_Surveillance_Videos_ICCVW_2021_paper.pdf), section 4.1.2: 27 annotators annotating football players in PoseTrack18 frames took a mean of 44.1 s per bounding box and 15-keypoint pose manually (participants' means 32.2 to 57.7 s), and 34.4 s when occluded keypoints were left out. [Yang et al. (2023)](https://arxiv.org/abs/2308.10174), Table 1, report 230 ± 56 s for manual-only annotation of one person with 17 keypoints on COCO, without describing who was timed or how many. COCO val2017 has 6,352 people with keypoints on 5,000 images, 1.27 per image. Scaling the PoseTrack figure to 17 keypoints:

$$
1.27 \times 44.1 \times \tfrac{17}{15} = 63\ \text{s}.
$$

The low end uses the no-occluded-keypoints group, 1.27 × 34.4 × 17/15 = 50 s; the high end uses the Click-Pose manual baseline, 1.27 × 230 = 292 s. The PoseTrack annotators followed the same players across consecutive frames, which probably made them faster than on unrelated photographs.

## perc-crowd-shanghaitech-asfnet-s

**Task.** One ShanghaiTech Part A photograph: estimate how many people are in it. Part A has 482 images, mean count 501, maximum 3,139, mean resolution 589 × 868 ([Idrees et al. (2018)](https://arxiv.org/abs/1808.01050), Table 1). Metric: mean absolute error (MAE) of the count.

**Human level.** No second count of ShanghaiTech images was found. In [Annadi et al. (2020)](https://arxiv.org/abs/2009.06502), 10 university students each counted the people in 30 UCF-QNRF images, 30 seconds per image, after which the image disappeared and they typed a number. Table 1 gives, for each image, the median normalized absolute error across the 10 subjects. `crowd_30s_conversion.py` takes the 23 images with at most 3,139 people (ShanghaiTech's maximum): the mean of their per-image medians is 0.500, so MAE ≈ 0.500 × 501 = **250**. Across subjects, the median normalized error over all 30 images runs from 0.36 to 0.79, so 180 to 396. People counted part of the crowd and extrapolated, and undercounted on every image.

**Network.** [Chaudhuri et al. (2024)](https://arxiv.org/abs/2401.05968), Table 1: ASFNet-S, MAE 61.09 on ShanghaiTech Part A, 2.58M parameters, 2.185 GFLOPs for a 3 × 768 × 1,024 input. Above.

**Compute.** The table's FLOPs are 2 × MAC: its CSRNet row gives 649.8 G at 768 × 1,024, and CSRNet's VGG-16 front end and dilated back end come to about 300 GMAC at that size. Scaling to the mean image, assuming cost proportional to pixels for this fully convolutional network: 2.185e9 × (589 × 868)/(768 × 1,024) = **1.420e9 FLOP**.

**Input.** 589 × 868 × 3 × 8 = **12,270,048 bits**.

**Human time.** The person's level is that of a 30-second count, so the human time is the study's fixed **30 s**. A careful dot count, the way the answer key was made, would take far longer, but its accuracy has no published measurement, and the network's MAE of 61 sits well below the 30-second figure and above an exact count.

## perc-mvtec-uniad

**Task.** One MVTec AD test image, a high-resolution close-up of one of 15 object or texture categories: decide whether it is defective. Metric: image-level AUROC.

**Human level.** The MMAD benchmark's human evaluation ([Jiang et al. (2025)](https://arxiv.org/abs/2410.09453), Tables 2 and 8) used 177 questions sampled across seven tasks, answered by three industrial anomaly-detection researchers and five lay participants. On anomaly discrimination, scored as the mean of the accuracy on normal and on defective items, the researchers score 95.24% and the lay participants 86.90%. Participants saw one normal reference image beside each query. The images are pooled from MVTec AD, MVTec LOCO, VisA and GoodsAD, results are not split by source, and the number of the 177 questions that were anomaly discrimination is not given. For one person answering yes or no, image-level AUROC equals this balanced accuracy.

**Network.** The ADer benchmark ([Zhang et al. (2024)](https://arxiv.org/abs/2406.03262), Table 3) trains one model for all MVTec AD categories at 256 × 256: UniAD scores image-level AUROC 92.5 after 100 epochs and 96.8 after 300. At 96.8 against 95.2, match.

**Compute.** Table 1 gives UniAD 24.5M parameters and 3.4 G, from the repository's fvcore counter, which skips `baddbmm`, the operation PyTorch's multi-head attention uses for its attention scores. `count_still_images.py` builds UniAD from the ADer configuration at [commit 902937a](https://github.com/zhangzjn/ADer/tree/902937a7ed7fa7689674a4ac9b8fe9a72a40c402) and adds a handler for it: 3,565,440,352 MAC, **7.131e9 FLOP**.

**Input.** 256 × 256 × 3 × 8 = **1,572,864 bits**.

**Human time.** No timing of people inspecting these images was found. The judgment is a single defective-or-normal call on one close-up, beside a reference, and the nearest measured timing is the [dermoscopy study](#dermoscopy-diagnosis-timing)'s single-lesion benign-or-malignant call. Central 5 s, the mixed-expertise figure derived in the MClass-D section; bounds 3.2 s (experts) and 6.6 s (least expert group). This is a transfer across domains.

## perc-visa-invad-lite

**Task.** One VisA test image (12 categories, including printed circuit boards and images holding several capsules, candles or pasta pieces): decide whether it is defective. Metric: image-level AUROC.

**Human level.** The same MMAD figures as the MVTec AD row, 95.2% for researchers and 86.9% for lay participants; VisA images are part of MMAD's pool.

**Network.** ADer, Table 4: InvAD-lite reaches image-level AUROC 95.3 after 300 epochs (94.9 after 100). Cheaper networks fall short: UniAD 91.4, MambaAD 94.5. Match.

**Compute.** Table 1 gives InvAD-lite 17.1M parameters and 9.3 G from the repository's fvcore counter. InvAD-lite is convolutional, with no attention products for that counter to miss, so the figure is taken as 9.3 GMAC: **1.86e10 FLOP**. It was not recounted here because the model needs compiled GPU operators.

**Input.** 256 × 256 × 3 × 8 = **1,572,864 bits**.

**Human time.** As the MVTec AD row, 5 s (3.2 to 6.6 s). Several VisA categories show many items per image, which would make a careful inspection longer; the transfer does not adjust for it.

## perc-cub-metaformer0

**Task.** One CUB-200-2011 test photograph: name which of 200 bird species it shows. Metric: top-1 accuracy.

**Human level.** [Van Horn et al. (2015)](https://openaccess.thecvf.com/content_cvpr_2015/papers/Horn_Building_a_Bird_2015_CVPR_paper.pdf) gave bird-identification quizzes of 10 images from one hard group, sparrows (37 species) or shorebirds (32), with galleries of the candidate species to browse, to citizen scientists recruited through the eBird Facebook page and to Mechanical Turk workers. Read from Figure 5, birders average 7.47 of 10 on sparrows and 8.39 on shorebirds, 79.3% per image on average; Mechanical Turk workers average 42.8% and 53.5%. The quizzes are harder than CUB in their choice of birds and easier in their shortlist and galleries. The same paper reports that Cornell Lab of Ornithology experts found 494 label errors in CUB, 4.4% of the images, so a perfect identifier would score about 95.6%.

**Network.** The [MetaFormer repository](https://github.com/dqshuai/MetaFormer/blob/669bf18c35fdb51e35b0a79fa86224a18cd38ac5/README.md) lists MetaFormer-0 pretrained on ImageNet-1k at 89.6% on CUB, fine-tuned and tested at 384 × 384 on images only ([Diao et al. (2022)](https://arxiv.org/abs/2203.02751) describe the architecture). Above.

**Compute.** `count_still_images.py` builds `MetaFG_0` from the repository with a 200-class head at 384 × 384: 14,801,187,968 MAC, **2.960e10 FLOP**. The paper's 13.4 G for MetaFormer-0 on ImageNet at 384 comes from a counter that does not see attention products; the extra 10% here is mostly those.

**Input.** 384 × 384 × 3 × 8 = **3,538,944 bits**.

**Human time.** Van Horn et al., section 5 and Figure 6a: citizen scientists have a median time of about 8 s per image (Mechanical Turk workers 19 s). These are the same birders whose accuracy sets the level, on the quiz images. **8 s**, a median; the number of timed responses is not given.

## perc-serengeti-resnet152

**Task.** One Snapshot Serengeti camera-trap image containing an animal: name which of 48 species it shows. Metric: top-1 accuracy against expert labels.

**Network.** [Norouzzadeh et al. (2018)](https://arxiv.org/abs/1703.05830v5): on the expert-labelled test set of 3,800 capture events, the best single model, ResNet-152, reaches 93.8% top-1 for species (the nine-network ensemble 94.9%). The networks classify individual images, downscaled to 256 × 256 and cropped to 224 × 224; capture events containing more than one species are excluded. The 93.8% first appears in version 5 of the paper (2017-11-15).

**Human level.** [Swanson et al. (2016)](https://doi.org/10.1111/cobi.12695), Figure 6a, bootstrap the plurality answer of n randomly drawn volunteer classifications per image and score it against the experts. At n = 1 this is the accuracy of one volunteer's classification, about 84.5%, read off the figure (the 20 bootstrap points lie between 83 and 86%). The median volunteer, averaging each logged-in volunteer over their own classifications, is 88.8% (supplement, Appendix 5); the plurality of 10 or more volunteers is 97.9%. Above.

**Compute.** ResNet-152 at 224 × 224 with a 48-class output: 11,556,885,504 MAC, **2.311e10 FLOP**. The paper's network also predicts counts and behaviours from the same backbone; those output layers are small.

**Input.** 224 × 224 × 3 × 8 = **1,204,224 bits**.

**Human time.** From the [Zooniverse timings](#zooniverse-classification-timing), a Snapshot Serengeti volunteer spends a mean of 27.6 s on a subject containing one species. That covers the whole volunteer task: looking at a capture event of one to three images, naming the species, counting the animals and marking their behaviours. Naming the species alone takes part of that, so 27.6 s is a ceiling, and the central value sits there. The low end is the 8.3 s mean for blank subjects, which is the time to look at the images and answer without counting or describing anything. The timings come from 2017 to 2019 seasons, after the period the accuracy figures cover, with the slowest 5% of classifications removed.

## perc-bloodmnist-resnet18-28

**Task.** One BloodMNIST test image of a single blood cell from a peripheral smear of a healthy donor: name which of 8 cell types it is (neutrophil, eosinophil, basophil, lymphocyte, monocyte, immature granulocyte, erythroblast or platelet). Metric: accuracy.

**Network.** MedMNIST v2 ([Yang et al. (2021)](https://arxiv.org/abs/2110.14795)), Table 3: ResNet-18 at the native 28 × 28 resolution, trained from scratch, accuracy 0.958 on the BloodMNIST test set. The [experiments repository](https://github.com/MedMNIST/experiments/blob/70b6b3a7ad7afddff1df2a3b735235830fbdb142/MedMNIST2D/models.py), adapted from pytorch-cifar, builds it with a 3 × 3 stride-1 stem and no max-pool, so its four stages run at 28, 14, 7 and 4 pixels; the training script uses this model when images are not resized to 224. At 95.8% against the cytologist's 94.6% the label is match; against the strict 79.0% it would be above.

**Human level.** No re-labelling of BloodMNIST images exists. In the Munich AML Morphology Dataset ([Matek et al. (2019)](https://doi.org/10.7937/tcia.2019.36f5o9ld)), 18,365 single-cell images from peripheral blood smears, a second, independent cytologist re-labelled 1,905 images from the single-cell patch alone; the per-image labels are in the dataset's `annotations.dat`. `blood_agreement.py` maps the Munich classes to BloodMNIST's (segmented and band neutrophils to neutrophil, typical and atypical lymphocytes to lymphocyte, metamyelocytes, myelocytes and promyelocytes to immature granulocyte), keeps the 1,239 re-labelled images whose first label is in a BloodMNIST class, and weights per-class agreement by the BloodMNIST test set's class counts. Counting only answers inside BloodMNIST's label set, agreement is **94.6%**; counting the second cytologist's answers of blast, smudge cell or unclassifiable as wrong, 79.0%. Platelets have no Munich counterpart. The Munich patients had AML or were controls, against BloodMNIST's healthy donors.

**Compute.** Convolutions and the 8-class classifier, counted layer by layer: stem 3 → 64 at 28², four 64 → 64 convolutions at 28², then for each later stage one strided 3 × 3, three 3 × 3 and one 1 × 1 shortcut at 14², 7² and 4², come to 456,702,976 MAC, **9.134e8 FLOP**. fvcore gives 457,671,168, the difference being its count of batch-normalized values.

**Input.** 28 × 28 × 3 × 8 = **18,816 bits**.

**Human time.** [Ceelie et al. (2007)](https://pmc.ncbi.nlm.nih.gov/articles/PMC1860603/), time-efficiency study: a manual 100-cell differential took 33.3 min per set of eight slides, 4.2 min per slide (three sets, 24 slides); in eight days of routine work it averaged 3.3 min per slide. Per cell, 4.2 × 60 / 100 = **2.5 s** and 3.3 × 60 / 100 = 2.0 s. A manual differential includes finding cells by moving the microscope stage, which a person shown a centred single-cell image does not do, so 2.5 s is a ceiling and the central sits there; the low end is the routine-work rate.

## perc-galaxy10-vit-tiny

**Task.** One Galaxy10 DECaLS image: sort the galaxy into one of 10 shape classes. Metric: top-1 accuracy. The labels are thresholded vote fractions from Galaxy Zoo volunteers.

**Network.** [Dagli (2023)](https://arxiv.org/abs/2304.05350), Table 6: a ViT with 5.53M parameters and 1.26 G, trained from scratch on Galaxy10 at 224 × 224, 74.21%. The table prints only the family name; ViT-Tiny/16 with a 10-class head has exactly 5,526,346 parameters. Above.

**Human level.** Each Galaxy Zoo volunteer answers a decision tree, and the published vote counts at each node count the volunteers who reached it, so the fraction of volunteers who followed a whole path is the product of the vote fractions along it. `galaxy10_single_volunteer.py` maps each Galaxy10 class to the path a volunteer would take to give it, matches the Galaxy10 labels ([Zenodo 10845026](https://zenodo.org/records/10845026), read by `galaxy10_fetch_labels.py`) to the Galaxy Zoo DECaLS volunteer catalogues ([Walmsley et al. (2022)](https://zenodo.org/records/4573248)) within 1 arcsecond, and averages the path probabilities, reweighted to Galaxy10's class mix. 8,065 of the 17,736 galaxies match, with a median of 39 votes each. The merger question comes at the end of every path and its joint distribution with the path is not published; volunteers who call spiral winding "medium" have no Galaxy10 class.

| Variant | Accuracy (%) |
|---|---:|
| merger question ignored, medium winding counted right | 65.4 |
| merger question ignored, medium winding counted wrong | 59.5 |
| merger answer independent of path, medium counted right | 55.5 |
| merger answer independent of path, medium counted wrong | 51.1 |

The row takes **58%**, the midpoint, with the four variants as its spread. The key is the consensus of the very volunteers being scored, which inflates one volunteer's agreement slightly.

**Compute.** ViT-Tiny/16 at 224 × 224 with a 10-class head, attention products included: 1,258,221,120 MAC, **2.516e9 FLOP**, matching the table's 1.26 G.

**Input.** 224 × 224 × 3 × 8 = **1,204,224 bits**.

**Human time.** No Galaxy Zoo per-galaxy timing was found. The nearest published timing on the same platform and of the same kind, a volunteer answering a short sequence of multiple-choice questions about one subject, is the [Zooniverse camera-trap timing](#zooniverse-classification-timing): mean 17.1 s per subject, median 9 s. Central **17.1 s**, the mean over 2,224,936 classifications; low 9 s, the median.
