# Whisper transcription audit

The [Whisper paper](https://cdn.openai.com/papers/whisper.pdf), Table 1 and Appendix D.1.1 Table 8, reports the architecture dimensions and greedy English recognition results. The original [model](https://github.com/openai/whisper/blob/v20230314/whisper/model.py), [decoder](https://github.com/openai/whisper/blob/v20230314/whisper/decoding.py), [tokenizer](https://github.com/openai/whisper/blob/v20230314/whisper/tokenizer.py) and [audio](https://github.com/openai/whisper/blob/v20230314/whisper/audio.py) code at v20230314 establish the inference recipe; that dated code, not a newer model.py, controls the calculation.

## Operations

Both observations use known English, greedy decoding, no timestamps, one audio window and no fallback. Audio is padded to 30 seconds: 3,000 mel frames, then 1,500 encoder positions. The tiny.en architecture has width 384, four encoder/decoder layers and vocabulary 51,864; large-v2 uses 1280, 32 and 51,865. Each attention layer has dense Q/K/V/output projections and a 4×width MLP.

Let S=1,500, d=width, L=layers, n=generated lexical tokens, p=prompt length and T=n+p. Counting two operations per multiply-add:

```
encoder = 2*(3000*3*80*d + 1500*3*d*d)
          + L*(24*S*d*d + 4*S*S*d)
pairs = p*p + sum(k for k in range(p+1, T+1))
decoder = L*(4*S*d*d + 28*T*d*d + 4*T*S*d + 4*d*pairs)
          + 2*T*d*vocabulary
```

The decoder projects audio keys/values once, then reuses them. Text keys/values are cached across generated tokens. The first prompt forward computes its full masked attention matrix; later forwards process one new position. Vocabulary projection is charged for every computed position, including the initial prompt. Biases, layer norms, nonlinearities, softmax and signal preprocessing are omitted; the estimate covers dominant neural matrix arithmetic. No multiply-add is removed because of half precision.

For tiny.en, the no-timestamp prompt is start-of-transcript plus no-timestamps: p=2. The multilingual model additionally uses English and transcribe: p=4. EOS is predicted from the final lexical position and is not then processed in another forward. Thus 100 lexical tokens require 102 or 104 processed positions.

[calculate.py](calculate.py), Python 3 standard library only, takes explicit source/output directories and reproduces the components from its input file.

## whisper_tiny_en_clean30s

Assume 75 spoken words and 100 lexical tokens in a clear 30-second English read-speech window. Compute: 47,196,340,224 FLOPs, including 36,937,728,000 encoder FLOPs. Human time is 120 seconds. Greedy test-clean WER 5.6% is a benchmark transfer; comparable lexical accuracy is the specified human target, not a measured human result. Sensitivity 75–140 lexical tokens gives 45.5–49.8 GFLOPs.

## whisper_large_v2_clean30s

Same work unit and content assumptions. Compute: 2,780,174,192,640 FLOPs, including 2,272,665,600,000 encoder FLOPs. Human time is 120 seconds. Greedy test-clean WER 2.7% is a benchmark transfer; the human target matches by construction. Sensitivity 75–140 lexical tokens gives 2.73–2.85 TFLOPs.

[Rev's manual-transcription guide](https://webflow.rev.com/blog/how-to-transcribe-an-interview) estimates four work hours per audio hour for an average person, including pausing, replaying and editing. This is a provider estimate, not a recorded timing study. Applying 4:1 to clear read speech is reasonable as a central work-rate assumption; 3:1–6:1 gives 90–180 seconds for these windows. Neither a human learning curve nor a quality-specific speed curve was measured. The assumed human and AI targets use the same input quantity and lexical criterion; benchmark transfers alone do not establish a different AI–human task or assessment.

## perc-asr-parity-whisper

The model is tiny.en. Work unit: one representative five-second clear English read-speech clip, about 12.5 words/17 lexical tokens, with the same greedy no-timestamp configuration. The input still pads to 30 seconds. Compute is 41,723,535,360 FLOPs and 19 processed text positions. This is not one-sixth of the 30-second point.

The original [Deep Speech 2 paper](https://proceedings.mlr.press/v48/amodei16.pdf), section 6.1 and Table 4, reports 5.83% LibriSpeech test-clean WER for a two-worker procedure. Each worker transcribes independently without automatic correction, replay is allowed, and the better transcript is chosen using the reference. Average effort is 27 seconds per transcription for clips averaging about 5 seconds across the study. Human effort for the two transcripts is therefore estimated at 54 person-seconds. This is a transfer from the study's mixed test-set timing to a representative clear read-speech clip; it is not a task-specific observed mean. Sensitivity 36–81 seconds allows the corpus/length transfer and short-clip handling overhead to vary. The two workers are a workflow count, not the unknown sample size underlying the reported 27-second mean, so the attempt count is blank; both transcripts contribute to the transferred timing, regardless of which is selected for accuracy.

Whisper tiny.en's 5.6% greedy test-clean WER is broadly comparable to the source's 5.83%, supporting `match`. These are separate studies: Whisper's normalizer differs from the original DS2 scoring pipeline. The human score also benefits from reference-informed best-of-two selection; it is not an individual worker's accuracy or an ordinary deliverable-selection process. The row records `different_assessment` for normalization and reference-based transcript selection. Workers themselves did not receive the reference, so this does not establish different inputs or tools. The row does not claim exact parity under one common re-scoring pipeline.
