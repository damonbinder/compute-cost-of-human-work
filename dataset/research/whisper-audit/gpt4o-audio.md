# GPT-4o native-audio transcription

## perc-asr-gpt4o

Work unit: one 60-second recording of clear English speech, transcribed to plain text with one native-audio request and no previous conversation. Assume 150 spoken words and 200 output text tokens. The instruction asks for an English transcript only; allow 20 text tokens for its wording and message framing. The human target is comparable lexical accuracy, with replay and ordinary typing tools but no ASR assistance.

The [original empirical study](https://arxiv.org/html/2502.09940v1), footnote 1, tested `gpt-4o-audio-preview-2024-10-01`. Section 4.6/Figure 11 reports English speech recognition better than the Whisper-LLaMA baseline, supporting transcription capability; this is not a measured human comparison or an absolute WER for this constructed minute. Human performance matches by the stated target. [Rev's estimate](https://webflow.rev.com/blog/how-to-transcribe-an-interview) of four work hours per audio hour gives 240 seconds; a 3:1–6:1 scenario gives 180–360 seconds. This is an assumed rate, not recorded task timing.

The [provider changelog](https://developers.openai.com/api/docs/changelog) says the audio-preview Chat Completions model was released October 17, 2024, sharing the Realtime API's underlying model. That endpoint release day is used; the October 1 snapshot suffix is not itself proof of Chat Completions availability. This is distinct from the text-only GPT-4o snapshots and from the later `gpt-4o-transcribe` product.

## Compute

The [original October 2024 announcement](https://openai.com/index/introducing-the-realtime-api/), "Availability & pricing", gives audio input at $100 per million tokens and approximately $0.06 per audio minute, with the same prices for Chat Completions. Those two provider statements imply approximately 600 billed audio positions per minute. This reconstructs the original billing rate; it does not infer FLOPs from dollar cost.

**The central architecture proxy assumes one backbone position per billed audio position. That mapping is not disclosed.** Thus the backbone processes 600 audio positions plus 220 text positions. Applying the shared GPT-4o 50B-active-parameter assumption gives:

```
backbone = 2*50e9*(600 + 20 + 200) = 8.2e13 FLOPs
```

The consistent size prior is the central 200B total estimate in the original [Epoch analysis](https://epoch.ai/gradient-updates/how-much-energy-does-chatgpt-use), multiplied by its assumed one-quarter activation. Epoch's pessimistic energy example instead uses 400B total/100B active; neither is a provider disclosure. Transferring 50B active to this audio snapshot is an explicit family assumption.

**Audio feature extraction is additional to backbone arithmetic.** Two 30-second Whisper-large encoder passes serve as an acoustic-front-end proxy: 32 layers, width 1280, 80 mel channels and 1,500 encoder positions per pass, including convolutions and attention. The source-based operation recipe is in [whisper.md](whisper.md). It adds 4.5453312e12 FLOPs, for total 8.65453312e13, stored as 8.65e13. The actual GPT-4o acoustic front end is undisclosed; this does not claim that GPT-4o runs Whisper or first produces a transcript. Whisper supplies a concrete speech-encoder scale rather than a visual-encoder or hardware-utilization guess. No audio is generated, so no vocoder/output-audio work is counted. No separate moderation call is invented.

Sensitivity varies active size 25–100B, actual backbone audio positions 0.5–2 times the billing proxy, output text 150–300 tokens, and acoustic-front-end cost 0.5–2 times the proxy. The high case also adds 10% backbone attention overhead. Combined scenarios are 2.58e13–3.43e14 FLOPs, not confidence bounds. This architectural conversion dominates the uncertainty; the frontend central component is only 5.3% of total. Cache reuse is assumed within generation; the fresh audio/instruction context is processed once, and there are no repeated conversation turns or retries in this defined one-request work unit.

Only 220 text tokens enter the `tokens` field; audio positions are recorded separately in the calculation. The calculation ([calculate.py](calculate.py)) uses the Python 3 standard library only and accepts source/output directories.
