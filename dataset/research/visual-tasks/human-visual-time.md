# Human visual time for the single-image tasks

*Created 2026-12-15 17:15.*

`human_visual_time` is the time in seconds a person has to look at the image to have the answer. It leaves out the rest of `human_time`, which covers finding or choosing among labels and reporting the answer by typing, clicking or drawing. Where a brief glance gives a lower score than unhurried viewing, the value is the longer viewing time at which the human level stated in the row's `performance_evidence` is reached, not the glance. Every row sharing a `task_id` carries the same value, and no value is above the row's `human_time`.

Three rules set a value. Where an experiment measured viewing time on the task or a close one, the value is that viewing time. Where the answer is large (a passage of text, every object in a scene), the value is the number of items times a published rate: the reading rate for text, and one scene fixation per object for boxes and outlines. For the remaining single-label tasks the value is a stated number of fixations at the published scene-fixation duration, enough for the unhurried answer to be available. The low and high values are the ends of the argued range in each section.

Of the 24 values, one is measured on the task's own images (the corrupted digit), and one is the fixed viewing time of the study that sets the task's human level (the crowd count). Eight rest on a viewing-time measurement of a similar task (ImageNet, the two face tasks, the chest radiograph, the two dermoscopy tasks, diabetic retinopathy in part, and CUB), and the two mammography tasks rest on similar tasks plus an assumed search time. Three are items times a rate (the 60-word transcription and the two COCO tasks), and nine are a stated number of fixations with no viewing-time measurement behind the count.

| task_id | Visual time (s) | Low (s) | High (s) | Basis |
|---|---:|---:|---:|---|
| classify-an-imagenet-image | 0.5 | 0.2 | 1.5 | similar task, plus fixations |
| mnist-digit-classification | 0.3 | 0.1 | 0.5 | fixation count |
| recognize-one-corrupted-handwritten-digit | 0.8 | 0.3 | 1.1 | measured on this task |
| lfw-cropped-face-verification | 20 | 10 | 30 | similar task, ten raters |
| verify-a-face-image-pair | 20 | 10 | 30 | similar task, ten raters |
| transcribe-a-clear-60-word-printed-image | 13 | 9 | 16 | items times reading rate |
| guess-a-geoguessr-location | 5 | 1 | 20 | fixation count |
| fairlocator-street-view-geolocation | 5 | 1 | 20 | fixation count |
| assess-pneumonia-on-one-chest-radiograph | 4 | 1 | 20 | similar task |
| dermoscopic-melanoma-recognition | 3 | 1 | 3.2 | similar task |
| dermoscopic-melanoma-recognition-mclass-d | 5 | 3.2 | 6.6 | similar task |
| referable-diabetic-retinopathy-recognition | 15 | 5 | 40 | similar task, partial |
| four-view-mammography-malignancy-assessment | 20 | 5 | 60 | similar task, plus search allowance |
| four-view-mammography-nyu-reader-study | 20 | 5 | 60 | similar task, plus search allowance |
| coco-object-detection | 2.5 | 1.5 | 5 | items times fixation rate |
| coco-instance-segmentation | 3 | 1.5 | 8 | items times fixation rate |
| coco-person-keypoints | 1 | 0.3 | 3 | fixation count |
| shanghaitech-a-crowd-count | 30 | — | — | fixed viewing time of the human-level study |
| mvtec-ad-defect-detection | 1 | 0.3 | 3 | fixation count |
| visa-defect-detection | 2 | 0.5 | 5 | fixation count |
| cub-bird-species | 1.5 | 0.5 | 3 | similar task |
| snapshot-serengeti-species | 2 | 0.5 | 8 | fixation count |
| bloodmnist-cell-type | 0.5 | 0.25 | 2 | fixation count |
| galaxy10-decals-morphology | 1 | 0.3 | 3 | fixation count |

## Shared evidence

### Fixation duration and reading rate

[Rayner (2009)](https://pages.ucsd.edu/~bkbergen/cogs200/Rayner-Bartlett.pdf), Table 1, gives the range of mean fixation durations as 225 to 250 ms in silent reading, 260 to 330 ms in scene perception and 180 to 275 ms in visual search. In silent reading the mean saccade covers 7 to 9 letters, and regressions (saccades back to earlier text) occur on about 10% to 15% of saccades in skilled readers. Throughout this note one scene fixation is taken as 0.3 s.

[Brysbaert (2019)](https://osf.io/preprints/psyarxiv/xynwg), a meta-analysis of 190 studies, puts the average silent reading rate of English-speaking adults at 238 words per minute for non-fiction and 260 for fiction, and reading aloud at 183. At 238 words per minute a word takes 0.25 s.

### Counting rate

[Trick and Pylyshyn (1994)](https://pubmed.ncbi.nlm.nih.gov/8121961/) state in the abstract that enumerating up to about four items runs at 40 to 100 ms per item and counting larger numbers at 250 to 350 ms per item, slowly and with errors.

### Glance studies

[Greene and Oliva (2009)](https://pmc.ncbi.nlm.nih.gov/articles/PMC2742770/) set image exposure by a staircase, with each image followed by a mask, and found that observers reach 75% correct on yes-or-no scene judgments (is this a mountain, is this scene natural) at exposures of 19 to 67 ms, with performance reaching its maximum at about 100 ms (range 63 to 123 ms). Global properties such as naturalness or openness need less exposure than the basic-level category.

[Geirhos et al. (2017)](https://arxiv.org/abs/1706.06969) showed ImageNet photographs for 200 ms followed by a 200 ms noise mask, and people chose among 16 entry-level categories (dog, cat, chair, and so on). With no added noise people scored 80.5%.

[Grill-Spector and Kanwisher (2005)](https://pubmed.ncbi.nlm.nih.gov/15686582/) varied masked exposure from 17 to 167 ms. At every exposure, accuracy was lower and reaction time longer for identification within a category (a pigeon among other birds) than for naming the category (bird or car).

[VanRullen and Koch (2003)](https://authors.library.caltech.edu/records/g36ap-fmy37) showed scenes containing 10 distinct objects for 250 ms, about one fixation, followed by a mask. Observers reported 2.28 objects with full confidence on average and picked out 2.28 more by forced choice from a list (Table 1), so one glance yields about half the objects in such a scene.

[Fabre-Thorpe (2011)](https://www.frontiersin.org/articles/10.3389/fpsyg.2011.00243), a review of the go/no-go animal-detection experiments, reports that people decide whether a photograph flashed for 20 ms contains an animal at about 94% correct, and that the minimum manual reaction time in such tasks is commonly 250 to 290 ms.

### Face matching against exposure time

[Özbek and Bindemann (2011)](https://pubmed.ncbi.nlm.nih.gov/21864559/) showed pairs of unfamiliar faces for 200, 500, 1,000 or 2,000 ms or without limit, and observers decided whether the two photographs showed the same person. From the abstract, peak accuracy was reached within 2,000 ms and two fixations to each face. [Bindemann et al. (2016)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5051631/) describe the same result as accuracy highest at 2 s and comparable to unlimited viewing, and in their own experiments mean response times stayed below 2 s even when up to 10 s per pair was allowed. [Fysh and Bindemann (2017)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5493919/), with harder pairs (student ID photographs against portraits) and rare mismatches, found that accuracy fell under time targets of 4 s and below.

## classify-an-imagenet-image

The value rests on a similar task. The closest measurement is the 80.5% of [Geirhos et al. (2017)](#glance-studies) on 16 entry-level categories from a 200 ms masked view of ImageNet photographs. ImageNet's 1,000 classes include over a hundred dog breeds and other fine distinctions, and identification within a category is less accurate than naming the category at every brief exposure tested by [Grill-Spector and Kanwisher (2005)](#glance-studies). The value allows about two fixations, 0.5 s. The low end is the 200 ms of the Geirhos experiment and the high end five fixations, 1.5 s. No study limits viewing on the 1,000-way task, so the score at 0.5 s is not measured. Looking up the class name among 1,000 labels, which takes most of the 26 s human time, is left out.

## mnist-digit-classification

The value is a fixation count. A clean, centered digit is taken to need one fixation, 0.3 s ([Rayner 2009](#fixation-duration-and-reading-rate)). The low end is 0.1 s, about where judgments of a scene's category stop improving with exposure ([Greene and Oliva 2009](#glance-studies)); the high end is 0.5 s. The human level comes from people classifying NIST digits ([`research/mnist/mnist.md#human-accuracy`](../mnist/mnist.md#human-accuracy)), one of whom worked at about one digit per second including the time to press a key, which bounds looking time below 1 s.

## recognize-one-corrupted-handwritten-digit

The value is measured on this task's images. [Ahn, Adeli and Zelinsky (2024)](https://pmc.ncbi.nlm.nih.gov/articles/PMC11175536/) had 146 online participants view 480 MNIST-C digits, each shown until the participant pressed the spacebar on recognizing it and then masked, after which they typed the digit. On correct trials the mean time from onset to key press was 1,130 ms (SD 530), and 985, 1,170 and 1,265 ms on the images the paper rates easy, medium and difficult. The press itself takes part of that time. Removing roughly the 250 to 290 ms minimum manual reaction time ([Fabre-Thorpe 2011](#glance-studies)) gives the value of 0.8 s. The high end, 1.1 s, is the whole mean response time, an upper bound on looking. The low end, 0.3 s, is one fixation for the easiest images.

## lfw-cropped-face-verification

The value rests on similar tasks. Unfamiliar-face matching reaches its peak accuracy within 2 s of viewing, comparable to unlimited viewing ([Özbek and Bindemann 2011; Bindemann et al. 2016](#face-matching-against-exposure-time)), so one person's look at one pair is 2 s. The row's human level pools the confidence ratings of ten people per pair ([`research/facenet/facenet.md#human-time`](../facenet/facenet.md#human-time)), and its 30 s human time counts all ten, so the value counts all ten as well: 10 × 2 = 20 s. The low end, 10 s, is ten looks of 1 s, the exposure at which those studies still find accuracy below its peak. Ten looks of 4 s, where accuracy on harder pairs stops falling under time pressure ([Fysh and Bindemann 2017](#face-matching-against-exposure-time)), would be 40 s, so the high end is the row's 30 s human time. The studies used controlled photographs of unfamiliar people, not LFW's web images.

## verify-a-face-image-pair

The same task, evidence and value as [lfw-cropped-face-verification](#lfw-cropped-face-verification): ten raters at 2 s each, 20 s (10 to 30 s).

## transcribe-a-clear-60-word-printed-image

The value is items times a rate. Seeing the answer means reading the 60 words once. At the silent reading rate of 238 words per minute ([Brysbaert 2019](#fixation-duration-and-reading-rate)) that takes 60 / 238 × 60 = 15.1 s. Counting fixations gives less: the image's 286 characters at 7 to 9 letters per saccade are 32 to 41 fixations, which at 225 to 250 ms is 7.2 to 10.2 s, or 8 to 12 s with 10% to 15% added for regressions ([Rayner 2009](#fixation-duration-and-reading-rate)). The value, 13 s, sits between the two. The low end, 9 s, is the fixation count; the high end, 16 s, is the reading rate rounded up. Typing the text is left out.

## guess-a-geoguessr-location

The value is a fixation count. No timed or eye-tracked study of geolocation from images was found. The scene's broad type is available within about 0.1 s ([Greene and Oliva 2009](#glance-studies)), but placing it on a map rests on finding clues such as signs, road markings, poles and vegetation. The value assumes 10 to 20 fixations of 0.3 s, 3 to 6 s, and takes 5 s. The low end is a few fixations, 1 s, and the high end a full search of the views, 20 s. The rest of the 30 s human time is reasoning about the clues and placing the guess.

## fairlocator-street-view-geolocation

The value is a fixation count, on the same reasoning as [guess-a-geoguessr-location](#guess-a-geoguessr-location): 5 s (1 to 20 s) to find the clues in one street-view photograph. Nothing is measured.

## assess-pneumonia-on-one-chest-radiograph

The value rests on a similar task. [Oestmann et al. (1988)](https://pubmed.ncbi.nlm.nih.gov/3336720/), from the abstract: four observers read frontal chest radiographs of 40 patients with subtle lung cancers, 40 with obvious ones and 40 healthy controls at viewing times of 0.25 s, 1 s, 4 s and unlimited. At a false-positive fraction of 20%, they detected 30% of subtle and 70% of obvious cancers at 0.25 s against 74% and 98% with unlimited viewing, and detectability decreased considerably as viewing time fell below 4 s. The value is 4 s, the shortest tested viewing time without that loss. The low end, 1 s, is the next shorter condition, at which detection is lower; the high end, 20 s, allows a full search of the film. Pneumonia is a diffuse finding, not a nodule, and no viewing-time study of pneumonia was found.

## dermoscopic-melanoma-recognition

The value rests on a similar task. [Dreiseitl, Pivec and Binder (2012)](https://pubmed.ncbi.nlm.nih.gov/22209476/), from the abstract: 16 physicians diagnosed 28 dermoscopy images of pigmented lesions while an eye tracker recorded their gaze. Experts took 3.17 s to diagnosis, with 9.9 fixations and 1.74 s in fixations; physicians with little or intermediate expertise took 6.61 and 6.19 s. Time to diagnosis is looking time, since the diagnosis is reached while the image is on screen. The value is the experts' 3 s, matching the row's dermatologist readers. The high end is the row's human time, 3.2 s, the same study's unrounded figure. The low end is the 1 s exposure of [Jaimes et al. (2013)](https://pubmed.ncbi.nlm.nih.gov/23190378/): from the abstract, 15 dermoscopy-experienced dermatologists and seven residents saw 100 dermoscopic images first for 1 s and then without limit, rarely changed their diagnosis of benign lesions, and improved on malignant ones with more time. So 1 s gives a lower score on melanomas than unhurried viewing.

## dermoscopic-melanoma-recognition-mclass-d

The same eye-tracking study as [dermoscopic-melanoma-recognition](#dermoscopic-melanoma-recognition), read for this task's readers. The MClass-D readers were 56% residents and 44% board-certified dermatologists, and the row's human time maps them onto the study's groups to get 5 s, with a range of 3.2 to 6.6 s ([`still-images.md#perc-skin-mclassd-inceptionv3`](still-images.md#perc-skin-mclassd-inceptionv3)). Time to diagnosis is looking time, so the value and its range are the same as the human time.

## referable-diabetic-retinopathy-recognition

The value rests in part on a similar task. [Murphy et al. (2025)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12073068/) recorded the gaze of optometrists and ophthalmologists grading fundus photographs for diabetic retinopathy with no time limit. Graders followed a search through the optic disc, the macula and the superior and inferior arcades, and spent about a third of their time zoomed in to about 3×. For correct grades, Table 3 gives the mean total time spent in each region as 4.2 and 4.1 s in the two arcades, 3.0 s on the optic disc and 10.2 s in the macula for ophthalmologists (5.1, 5.1, 3.2 and 12.3 s for optometrists); total time per image is in the paper's supplement, which was not read. Grading means searching the whole retina for small lesions, not a glance, and no exposure-limited study of fundus photographs was found. The value is 15 s, with 5 s at the low end for an image with obvious findings and 40 s at the high end for a slow, zoomed search.

## four-view-mammography-malignancy-assessment

The value rests on similar tasks plus an allowance for search. A glance gives a real but lower score. [Gandomkar et al. (2021)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8505651/) had 19 breast radiologists rate the same 60 cases (19 cancers) twice, once from half-second presentations of the craniocaudal views and once in usual viewing, with mean AUC 0.771 (SD 0.056) from the flashes against 0.895 (SD 0.047) in usual viewing. [Evans et al. (2013)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3851597/) found radiologists' AUC 0.64 at 250 ms rising to 0.72 at 2,000 ms. Reaching the unhurried level needs search. In a gaze-tracking study of nine readers, [Kundel et al. (2007)](https://pubmed.ncbi.nlm.nih.gov/17255410/) report from the abstract a median time to first fixate a cancer of 1.13 s (range 0.68 to 3.06 s). Pooling 400 eye-tracking records, [Kundel et al. (2008)](https://pubmed.ncbi.nlm.nih.gov/18572124/) report from the abstract that about 57% of cancers were fixated within the first second and the rest took 1.0 to 15.2 s. The value allows about 5 s of search per view over four views, 20 s. The low end, 5 s, is about the median time to first fixate a cancer in each of four views; the high end, 60 s, allows up to 15 s per view. The per-view search time is assumed, not measured.

## four-view-mammography-nyu-reader-study

The same judgment, evidence and value as [four-view-mammography-malignancy-assessment](#four-view-mammography-malignancy-assessment): 20 s (5 to 60 s) for four views.

## coco-object-detection

The value is items times a rate. COCO val2017 has 7.36 annotated instances per image ([`still-images.md#coco-annotation-stages`](still-images.md#coco-annotation-stages)). One glance yields about half the objects of a 10-object scene ([VanRullen and Koch 2003](#glance-studies)), short of an annotation of every instance. Looking at each instance once, at a scene fixation of 260 to 330 ms ([Rayner 2009](#fixation-duration-and-reading-rate)), takes 7.36 × 0.26 to 0.33 = 1.9 to 2.4 s. The value is 2.5 s. The low end, 1.5 s, allows the largest objects to come with the first glance; the high end, 5 s, allows about two fixations per instance for small or occluded ones. Drawing the boxes is left out.

## coco-instance-segmentation

The value is items times a rate, on the same 7.36 instances per image as [coco-object-detection](#coco-object-detection). An outline needs the object's boundary as well as its presence, so the value allows slightly more than one fixation per instance, 3 s. The low end is 1.5 s as for detection; the high end, 8 s, is about one second per instance. Tracing the outlines, which takes almost all of the 624 s human time, is left out.

## coco-person-keypoints

The value is a fixation count. COCO val2017 has 1.27 people with keypoints per image ([`still-images.md#perc-coco-keypoints-rtmpose-s`](still-images.md#perc-coco-keypoints-rtmpose-s)). A person's posture is taken to be seen in a few fixations (head, torso, limbs): about three fixations of 0.3 s for 1.27 people gives 1 s. The low end is one fixation for the image, 0.3 s; the high end, 3 s, allows about eight fixations per person for precise joint locations. Clicking the 17 joints is left out. Nothing is measured.

## shanghaitech-a-crowd-count

The value is the fixed viewing time of the study that sets the task's human level. In [Annadi et al. (2020)](https://arxiv.org/abs/2009.06502), described in [`still-images.md#perc-crowd-shanghaitech-asfnet-s`](still-images.md#perc-crowd-shanghaitech-asfnet-s), ten people each viewed crowd photographs for 30 s per image, after which the image disappeared and they typed a count. The row's human level (a mean absolute error of about 250 on ShanghaiTech Part A's mean count of 501) is converted from that study, so the level is reached at 30 s, and the value is 30 s with no range. Counting all 501 people at 250 to 350 ms per item ([Trick and Pylyshyn 1994](#counting-rate)) would take about 125 to 175 s and give a more accurate count than the stated level; it is not the viewing time at which the stated level is reached.

## mvtec-ad-defect-detection

The value is a fixation count. Each image is a close-up of one object or texture, and the defects range from obvious to thin scratches. The value assumes about three fixations of 0.3 s, 1 s, with one fixation (0.3 s) at the low end and about ten (3 s) at the high end. The human level comes from participants who compared each image with a normal reference ([`still-images.md#perc-mvtec-uniad`](still-images.md#perc-mvtec-uniad)), which the fixations must also cover. No timed inspection of comparable images was found. The nearest measurement is from mammography, where the median time to first fixate a subtle cancer is 1.13 s ([Kundel et al. 2007](#four-view-mammography-malignancy-assessment)).

## visa-defect-detection

The value is a fixation count. VisA images include printed circuit boards and images holding several capsules, candles or pasta pieces, so the value assumes about one fixation per instance or board region: 2 s, with 0.5 s at the low end for a single simple item and 5 s at the high end for a crowded board. Nothing is measured.

## cub-bird-species

The value rests on a similar task. [Hagen et al. (2023)](https://doi.org/10.1038/s41598-023-37695-9) showed bird experts and novices a study photograph of a bird for 3 s and then a test photograph, and they decided whether the two showed the same species. In full view, the mean correct response time to the test image was 1,449 ms, including the key press. The value is 1.5 s. Telling bill, wing and head markings apart is identification within a category, which needs more than a glance ([Grill-Spector and Kanwisher 2005](#glance-studies)). The low end is about two fixations, 0.5 s, and the high end about ten, 3 s. The row's 8 s human time is the birders' median whole-quiz time per image, which includes browsing reference galleries for the answer ([`still-images.md#perc-cub-metaformer0`](still-images.md#perc-cub-metaformer0)).

## snapshot-serengeti-species

The value is a fixation count. Whether a photograph contains an animal is available from a 20 ms flash at about 94% correct ([Fabre-Thorpe 2011](#glance-studies)), but naming one of 48 species in a camera-trap frame, where the animal may be small, partly hidden or photographed at night, needs a look at the animal itself. The value assumes several fixations, 2 s. The low end, 0.5 s, is a clear animal in daylight. The high end, 8 s, is about the 8.3 s mean that volunteers spend on a blank subject, which covers looking at the capture event's images and answering, with no species, count or behavior to report ([`still-images.md#zooniverse-classification-timing`](still-images.md#zooniverse-classification-timing)).

## bloodmnist-cell-type

The value is a fixation count. Each image is one centered, stained blood cell, and the value assumes one to two fixations, 0.5 s, with 0.25 s at the low end. The high end, 2 s, is the routine rate per cell of a manual 100-cell differential, which also includes moving the microscope stage to find each cell ([`still-images.md#perc-bloodmnist-resnet18-28`](still-images.md#perc-bloodmnist-resnet18-28)).

## galaxy10-decals-morphology

The value is a fixation count. Each image is one centered galaxy. Overall shape is a global property of the kind judged from under 0.1 s of exposure in natural scenes ([Greene and Oliva 2009](#glance-studies)), while bars, spiral arms and their winding need a closer look. The value assumes about three fixations, 1 s, with one fixation (0.3 s) at the low end and about ten (3 s) at the high end for faint features. Nothing is measured.
