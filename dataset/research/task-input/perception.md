# Task input size: perception rows

*Created 2026-11-25 15:12.*

`input_bits` counts what the AI system read per unit of work. Images are pixels × channels × bits per channel, audio is samples × bits per sample, and text is one bit per character of the exact text sent. Each thing counts once, so ten crops of one image, a ten-network ensemble reading one image, overlapping audio windows, and a retried API call each count their input once. Where fixed preprocessing sits between the file or sensor and the network, `network_input_bits` is what the network is given (at the bit depth of the data before float conversion) and `sensor_bits` is what the file provides for the same unit of work, where the source states it. `input_bits` holds the network figure. Every row has a fixed input, so `input_type` is `fixed` throughout. `perception_input.py` produces every number. It reads the fm-vision-evals, OmniDocBench and FairLocator source files in memory at pinned revisions.

Bit depths not stated by a paper are taken from the file format the source names: ImageNet, LFW, OmniDocBench and Street View images are 8-bit-per-channel JPEG or PNG, and MNIST and MNIST-C are 8-bit greyscale. Where the bit depth is not documented at all (BirdNET's WAV files, mammograms), the row is blank.

## ImageNet CNNs

[He et al. (2015)](https://arxiv.org/pdf/1512.03385), section 3.4, evaluates ResNet with "standard 10-crop testing", the [Krizhevsky et al. (2012)](https://papers.nips.cc/paper/2012/hash/c399862d3b9d6b76c8436e924a68c45b-Abstract.html) recipe: rescale and centre-crop to 256 × 256, then take the four corner and centre 224 × 224 crops and their mirror images. The ten crops together cover the 256 × 256 image, so the input is 256 × 256 × 3 × 8 = 1,572,864 bits. EfficientNet-B7 reads one 600 × 600 crop ([Tan and Le (2019)](https://arxiv.org/abs/1905.11946), Table 2): 8,640,000 bits. MobileNetV3-Large reads one 224 × 224 crop ([release README](https://github.com/tensorflow/models/blob/0ba83cf02114/research/slim/nets/mobilenet/README.md)): 1,204,224 bits. The original ImageNet validation JPEGs vary in size and none of the sources states it, so `sensor_bits` is blank.

## GPT-4o on ImageNet

The [fm-vision-evals harness](https://github.com/EPFL-VILAB/fm-vision-evals/tree/a63f9f817972e2123f2c74e0b71a246a783ae987) sends batches of 100 images. Each batch has one system prompt containing the 1,000-label list (13,480 characters as the Python list the f-string renders). Each image gets one user text, 169.9 characters averaged over the 100 JSON keys, and one 224 × 224 PNG made by `crop_img` (short side to 224, centre crop). The image is 1,204,224 bits. The [paper](https://arxiv.org/html/2507.01955v1) chooses the best of several prompt candidates per model on a validation set and does not say which of the five `system_prompts_cls` variants GPT-4o used. They run from 13,887 to 15,455 characters, or 139 to 155 per image. The OpenAI structured-output schema (`response_format`, one property per image) is 7,099 characters serialized, 71 per image. Whether the model reads it as text is not disclosed, so it is in the high end only. The row is therefore `bounded`: 1,204,533 to 1,204,619 bits, the text being 309 to 395 bits per image. `input_bits` is blank under the bounded convention, though the spread is under 0.01%.

## Whisper

Whisper's `load_audio` ([v20230314 audio.py](https://github.com/openai/whisper/blob/v20230314/whisper/audio.py)) decodes to 16 kHz mono 16-bit PCM before converting to float. Thirty seconds is 30 × 16,000 × 16 = 7,680,000 bits. The encoder is given an 80-bin log-mel spectrogram at 100 frames a second in float32, which is 80 × 100 × 32 = 256,000 bits a second, the same rate as the PCM, so `network_input_bits` and `sensor_bits` agree whichever is taken. The decoder prompt is special tokens only, so no text is counted. The five-second clip of the two-worker comparison row is 1,280,000 bits. Its audio is padded to 30 seconds with zeros before the encoder, and the padding is not counted.

## GPT-4o native audio

Neither the instruction text nor the audio format the API received is published. The [source study](https://arxiv.org/html/2502.09940v1) states neither, and the compute note's 20 instruction tokens are an assumption. The row is blank.

## LipNet

[Assael et al. (2016)](https://arxiv.org/html/1611.01599), section 4.1: GRID clips are 3 s at 25 fps, and the network reads a 100 × 50 RGB mouth crop per frame, 75 frames (Table 3). That is 75 × 100 × 50 × 3 × 8 = 9,000,000 bits. The paper does not state which GRID video resolution it started from, so `sensor_bits` is blank. Face detection and cropping are outside the work unit, as in the compute note.

## MNIST digits

LeNet-5 reads one 28 × 28 MNIST digit centred in a 32 × 32 field ([LeCun et al. (1998)](https://leon.bottou.org/publications/pdf/ieee-1998.pdf)). The digit is 28 × 28 × 8 = 6,272 bits. The border is constant padding added by the pipeline and is not counted. ORA reads one 28 × 28 MNIST-C test image (`image_dims (1, 28, 28)` in ORA's `params.txt`; the notebook loads `test_images.npy` and applies `ToTensor`). It is 6,272 bits. ORA's five glimpses re-read the same image with self-generated masks, so it counts once.

## CheXNet

[Rajpurkar et al. (2017)](https://arxiv.org/html/1711.05225v1) resize each radiograph to 224 × 224 and normalize with ImageNet statistics, so the DenseNet-121 reads three channels: 224 × 224 × 3 × 8 = 1,204,224 bits. The three channels are copies of one greyscale image, and counted once they would be 401,408 bits. [Wang et al. (2017)](https://arxiv.org/abs/1705.02315), section 3, release the images resized to 1024 × 1024. At 8-bit greyscale, the released PNG format, the file is 8,388,608 bits.

## Face verification

Both rows read two face images per decision. FaceNet NN1's input is 220 × 220 × 3 ([Schroff et al. (2015)](https://arxiv.org/html/1503.03832v3), Table 1), taken as a fixed centre crop of the LFW thumbnail (section 5.6): 2 × 220 × 220 × 3 × 8 = 2,323,200 bits. ArcFace reads two aligned 112 × 112 crops ([Deng et al. (2019)](https://openaccess.thecvf.com/content_CVPR_2019/papers/Deng_ArcFace_Additive_Angular_Margin_Loss_for_Deep_Face_Recognition_CVPR_2019_paper.pdf), section 3.1): 602,112 bits. LFW distributes 250 × 250 RGB JPEG images ([LFW](https://vis-www.cs.umass.edu/lfw/)), so `sensor_bits` for both is 2 × 250 × 250 × 3 × 8 = 3,000,000. For ArcFace, detection and alignment from those images precede the work unit.

## Medical imaging

The skin-lesion network and each of the ten diabetic-retinopathy networks read one 299 × 299 RGB image ([Esteva et al. (2017)](https://cs.stanford.edu/people/esteva/home/assets/nature_skincancer.pdf), Methods; [Gulshan et al. (2016)](https://jamanetwork.com/journals/jama/fullarticle/2588763) with the 299-pixel input confirmed by the authors' [follow-up](https://www.cs.toronto.edu/~hinton/absps/WhoSaidWhat.pdf)). That is 2,145,624 bits. The ten-network ensemble reads the same image, counted once. Neither paper states the original image sizes, so `sensor_bits` is blank.

## Mammography

The [revised supplement](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41586-020-2679-9/MediaObjects/41586_2020_2679_MOESM1_ESM.pdf) of McKinney et al. states the geometry. The breast model crops each of the four views to 4096 × 3328, and the case and lesion models crop to 4096 × 4096 and downsample to 2048 × 2048. The lesion classifier also reads patient age. Neither the supplement nor the paper states the pixel bit depth of the mammograms, so the row is blank. Four 4096 × 3328 views are 54,525,952 pixels, and every other network input is derived from those crops.

## BirdNET

BirdNET-Analyzer v2.2.0 resamples each file to 48 kHz ([audio.py](https://raw.githubusercontent.com/birdnet-team/BirdNET-Analyzer/v2.2.0/birdnet_analyzer/audio.py)), and the 58 overlapping 3-second windows read one minute once: 2,880,000 samples. The occurrence model also reads latitude, longitude and week. The recordings come from WABAD, whose [data paper](https://cobra2.ic.ufmt.br/wp-content/uploads/2026/02/Prez-Granadosetal.2026WABADEcology.pdf) says the files are WAV at site-specific sampling rates (mostly 44.1 or 48 kHz, ranging from 22 to 192 kHz) and gives no bit depth. The analyzer loads straight to float32, so there is no integer representation at 48 kHz either. The row is blank.

## ECAPA-TDNN

VoxCeleb audio is stored as "16-bit streams at a 16kHz sampling rate" ([Nagrani et al. (2017)](https://arxiv.org/abs/1706.08612), section 3), and the compute note's work unit is two utterances at the corpus mean of 8.2 s (Table 1). That gives 2 × 8.2 × 16,000 × 16 = 4,198,400 bits. The network reads 80 MFCCs every 10 ms, which in float32 is again 256,000 bits a second, so the two figures agree. The evidence is `transferred` because the duration is the full-corpus mean, not the VoxCeleb1-H trial mean.

## Tesseract

`phototest.tif` at the [pinned commit](https://github.com/tesseract-ocr/test/blob/232ff181c66516116ec0e84c4963f70de15050fd/testing/phototest.tif) is 640 × 480 at 1 bit per pixel (read from its header), so `sensor_bits` is 307,200. The `eng` best LSTM reads text-line images normalized to height 36 at 8-bit greyscale. The instrumented run's counters ([ocr.md](../ocr/ocr.md)) give the pixel count. The first layer, a 3 × 3 convolution to 16 outputs implemented as a fully connected layer at every input pixel, made 2,173,248 output positions, so it read 2,173,248 / 16 = 135,828 pixels, which is 3,773 columns of height 36. The softmax's 139,305 outputs are 1,255 positions × 111 classes, consistent with 3,773 columns pooled by three. The network input is 135,828 × 8 = 1,086,624 bits, more than the file because the bilevel image is resampled to greyscale. If Tesseract re-recognized any word, those columns are in the count and could not be separated.

## OmniDocBench

The [author inference script](https://github.com/opendatalab/OmniDocBench/blob/337cc26965893db3ef53ddc119a6d6bb5bde096f/tools/model_infer/gpt_4o_inf.py) sends the page JPEG's raw bytes and the `PROMPT` literal in one user message. The evaluated literal is 1,405 characters (including the form feed its `\frac` becomes). The page sizes are the annotation's widths and heights for the 290 English pages ([v1.0 annotations](https://huggingface.co/datasets/opendatalab/OmniDocBench/tree/f5f559bddf50e36f7f9899d842d0006f13ce8afc)), as the [omnidocbench note](../omnidocbench/omnidocbench.md) records them. The mean page is 3,191,387 pixels, so `sensor_bits` is 3,191,387 × 24 + 1,405 = 76,594,700. GPT-4o in high detail fits the page within 2,048 × 2,048 and then scales the short side to 768 ([image guide](https://developers.openai.com/api/docs/guides/images-vision)). The script recomputes that rule from width and height and checks it against the note's per-page dimensions. The mean is 753,245 pixels, so `network_input_bits` is 753,245 × 24 + 1,405 = 18,079,283. The 512-pixel overview is a downscale of the same image and is not counted again. High detail is the compute note's assumption, since the request omits `detail`.

## FairLocator

`Query.py` at the [pinned commit](https://github.com/limenlp/FairLocator/blob/f9722e9a3315882933b4414a3567256777c48168/Query.py) sends the 1,740-character `Prefix` and one Street View JPEG to `gpt-4o-2024-05-13`. The `gpt-4o-2024-08-06` helper then reads 581 characters of extraction instructions followed by the first model's response. That response is the system's own output and is not counted. Invalid-output retries resend the same inputs, which count once. The code requests 936 × 537, but the four Street View images embedded in the [final paper](https://aclanthology.org/2025.emnlp-main.910.pdf) are 640 × 537, consistent with the Street View Static API's 640-pixel width limit. The compute note transfers that size to the unreleased study images, so the evidence is `transferred`. 640 × 537 fits high detail without rescaling. The image is 640 × 537 × 3 × 8 = 8,248,320 bits, plus 2,321 characters of text: 8,250,641 bits. The paper prints a shorter prompt than the code. The figure follows the code, as the compute note does.

## Per-row values

| point_id | input_bits | low | high | network_input_bits | sensor_bits | evidence |
|---|---:|---:|---:|---:|---:|---|
| resnet50_imagenet_10crop | 1572864 | — | — | 1572864 | — | stated_format |
| resnet152_imagenet_10crop | 1572864 | — | — | 1572864 | — | stated_format |
| perc-imagenet-parity-effnet | 8640000 | — | — | 8640000 | — | stated_format |
| perc-imagenet-parity-mnv3 | 1204224 | — | — | 1204224 | — | stated_format |
| perc-imagenet-gpt4o | — | 1204533 | 1204619 | — | — | bounded |
| whisper_tiny_en_clean30s | 7680000 | — | — | 7680000 | 7680000 | stated_format |
| whisper_large_v2_clean30s | 7680000 | — | — | 7680000 | 7680000 | stated_format |
| perc-asr-parity-whisper | 1280000 | — | — | 1280000 | 1280000 | stated_format |
| perc-asr-gpt4o | — | — | — | — | — | — |
| perc-lipread-lipnet | 9000000 | — | — | 9000000 | — | stated_format |
| perc-mnist-lenet5 | 6272 | — | — | 6272 | 6272 | stated_format |
| ora-mnist-c-recognition | 6272 | — | — | 6272 | 6272 | stated_format |
| perc-cxr-chexnet | 1204224 | — | — | 1204224 | 8388608 | stated_format |
| perc-faceverif-facenet | 2323200 | — | — | 2323200 | 3000000 | stated_format |
| perc-faceverif-arcface | 602112 | — | — | 602112 | 3000000 | stated_format |
| perc-skin-inceptionv3 | 2145624 | — | — | 2145624 | — | stated_format |
| perc-retina-dr-inceptionv3 | 2145624 | — | — | 2145624 | — | stated_format |
| perc-mammo-deepmind | — | — | — | — | — | — |
| perc-birdsong-birdnet | — | — | — | — | — | — |
| perc-speakerid-ecapa | 4198400 | — | — | 4198400 | 4198400 | transferred |
| perc-ocr-tesseract | 1086624 | — | — | 1086624 | 307200 | exact |
| perc-ocr-gpt4o-omnidocbench-en | 18079283 | — | — | 18079283 | 76594700 | counted_from_task_files |
| perc-geolocation-fairlocator-gpt4o | 8250641 | — | — | 8250641 | 8250641 | transferred |
