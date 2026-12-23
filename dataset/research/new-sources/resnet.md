# ImageNet recognition

Original sources: [He et al., ResNet](https://arxiv.org/pdf/1512.03385), section 3.4, Tables 1/3; [Karpathy's first-person human study account](https://karpathy.github.io/2014/09/02/what-i-learned-from-competing-against-a-convnet-on-imagenet/). The human account includes concrete examples of difficult fine-grained dog labels; this is a 1000-class taxonomy task, not merely spotting an everyday object.

Human evidence: after 500 practice images, the expert labeled 1500 test images at 5.1% top-five error. Annotation proceeded at about one image/minute, decreasing over time, with some images requiring several minutes. This is a rough reported pace, not a logged mean, and the blog does not identify which timings establish it. The whole `classify-an-imagenet-image` task takes one human-time estimate, and the better-supported one is Shankar et al.'s 26-second median over 10,000 timed judgments ([imagenet-cnn.md](../imagenet-cnn/imagenet-cnn.md#human-baseline)), so these rows use that duration and count its 10,000 judgments as human_attempts. Karpathy's pace is the competing evidence, not the recorded duration. Karpathy's interface allows class reference lookup, and his test images differ from the model validation images.

## FLOP convention

Table 1 reports 3.8G and 11.3G for ResNet50/152 at 224×224. Those magnitudes count a multiply-accumulate once: for example, the first 7×7 convolution has 112×112×64×7×7×3 products, and summing the bottleneck convolutions reproduces the reported magnitudes. We use two FLOPs per multiply-add. Table 3 performance is ten crops. Therefore multiply table complexity by 20, not 2. Table 4's better errors use multiscale fully convolutional evaluation and are not paired with these costs. Costs include the image classifier, not prior training.

## resnet50_imagenet_10crop

`3.8e9 × 2 × 10 = 7.6e10` FLOPs. Error 6.71% versus human 5.1%: below. Human time is Shankar et al.'s 26s median.

## resnet152_imagenet_10crop

`11.3e9 × 2 × 10 = 2.26e11` FLOPs. Error 5.71% versus human 5.1%: match as a broad comparison, not a statistical-equivalence claim. Human time is Shankar et al.'s 26s median.
