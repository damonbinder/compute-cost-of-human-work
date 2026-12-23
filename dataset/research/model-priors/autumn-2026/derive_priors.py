"""Active-parameter priors and attention shapes for the autumn-2026 models.

Reads nothing; every input below is transcribed from the sources cited in
research/model-priors/autumn-2026.md, retrieved 2026-11-25. Prints the
arithmetic for each closed model and writes the candidate registry rows to
agent-work/candidates/models-2026-autumn.csv (CRLF, models.csv header).

Method (research/model-priors/pricing-crosscheck.md, section 6): against an
anchor of known registry size, the price ratio is the high reading of the size
ratio and the inverse decode-speed ratio the low reading; the line's central is
their geometric mean. Price is the Artificial Analysis 7:2:1 blend; speed is
the median over the effort levels Artificial Analysis lists, all read on the
same day so that fleet changes hit anchor and model alike. Where a model has
two anchor lines, the central is the geometric mean of the lines.
"""
import csv
import math
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "agent-work", "candidates", "models-2026-autumn.csv")
NOTE = "research/model-priors/autumn-2026.md"
ATTN = "research/attention-correction.md#model-architectures"

# --- serving data: AA blended USD/Mtok (7:2:1) and median output tok/s -------
# Speeds are the per-effort figures on each Artificial Analysis model page.
S = {
    # OpenAI
    "gpt-6-astra": (7.70, [45, 46, 50, 47, 50]),
    "gpt-5-6-sol": (3.08, [106, 111, 101, 102, 98, 112]),
    "gpt-6-sol": (1.54, [120, 115, 107, 96, 102]),
    "gpt-6-1-sol": (1.47, [45, 52, 52, 52, 52]),
    "gpt-6-2-astra": (5.88, [46, 46, 47, 47, 42]),
    "gpt-6-2-sol": (1.47, [67, 65, 64, 65, 61]),
    "gpt-5-6-terra": (1.74, [101, 99, 96, 93, 87, 85]),
    "gpt-6-1-terra": (0.73, [69, 67, 65, 65, 65, 64]),
    "gpt-5-6-luna": (0.17, [90, 111, 112, 105, 97, 99]),
    "gpt-6-luna": (0.077, [120, 114, 114, 108, 99, 100]),
    # Anthropic
    "claude-opus-5": (3.85, [77, 76, 75, 77, 74]),
    "claude-fable-5-1": (7.17, [86, 85, 84, 84, 83]),
    "claude-sonnet-5": (1.54, [100, 96, 100, 101, 98, 97]),
    "claude-haiku-4-5": (0.77, [109, 92]),
    "claude-opus-5-5": (2.94, [117, 110, 109, 106, 105]),
    "claude-sonnet-5-5": (1.47, [155, 148, 139, 141, 132]),
    "claude-haiku-5-5": (0.077, [258, 235, 228, 218, 219]),
    "claude-fable-5-2": (5.74, [113, 112, 111, 110, 110]),
    # Google, standard (post-introductory) prices throughout
    "gemini-3.1-pro-preview": (1.74, [112]),
    "gemini-3-8-flash": (0.58 * 2, [103, 102, 91]),  # $0.75/$3.75 intro -> $1.50/$7.50
    "gemini-4-argon": (2.94, [81, 71]),
    "gemini-4-carbon": (2.94, [52, 65, 49]),
    "gemini-4-neon": (2.21, [90, 103, 96, 96]),
    "gemini-4-hydrogen": (1.10, [163, 177, 169, 158]),
    # xAI
    "grok-4-6": (1.35, [70, 71, 74, 69]),
    "grok-4-7": (1.35, [77, 77, 74]),
    # Meta (Glimmer blend computed from $0.30/$1.20 at an 87% cache discount)
    "muse-glimmer": (0.7 * 0.30 * 0.13 + 0.2 * 0.30 + 0.1 * 1.20, [91]),
    "muse-spark-1-3": (0.78, [109]),
    "muse-wonder": (2.94, [98, 95]),
    "muse-ember": (0.0728, [393, 401]),
}

# Registry centrals used as anchors (dataset/models.csv, ruled 2026-09-13).
REG = {
    "gpt-6-astra": 300e9, "gpt-5-6-sol": 150e9, "gpt-5-6-terra": 20e9,
    "gpt-5-6-luna": 8e9, "claude-opus-5": 100e9, "claude-fable-5-1": 150e9,
    "claude-sonnet-5": 100e9, "claude-haiku-4-5": 40e9,
    "gemini-3.1-pro-preview": 100e9, "gemini-3-8-flash": 40e9,
    "grok-4-6": 100e9, "muse-glimmer": 30e9, "muse-spark-1-3": 100e9,
}


def line(model, anchor, anchor_size):
    pm, sm = S[model][0], st.median(S[model][1])
    pa, sa = S[anchor][0], st.median(S[anchor][1])
    price_r = pm / pa
    speed_r = sa / sm
    g = math.sqrt(price_r * speed_r)
    print(f"  {model} vs {anchor} ({anchor_size/1e9:.0f}B): price {pm:.3f}/{pa:.3f}={price_r:.3f}, "
          f"speed {sa:.1f}/{sm:.1f}={speed_r:.3f} -> x{g:.3f} = {g*anchor_size/1e9:.1f}B "
          f"(price reading {price_r*anchor_size/1e9:.1f}B, speed reading {speed_r*anchor_size/1e9:.1f}B)")
    return g * anchor_size


def combine(name, *vals):
    c = math.exp(sum(math.log(v) for v in vals) / len(vals))
    print(f"  => {name}: geometric central {c/1e9:.1f}B")
    return c


print("OpenAI")
gpt6sol = combine("gpt-6-sol", line("gpt-6-sol", "gpt-6-astra", 300e9),
                  line("gpt-6-sol", "gpt-5-6-sol", 150e9))
S_6sol = 100e9  # rounded entry
gpt61sol = combine("gpt-6-1-sol", line("gpt-6-1-sol", "gpt-6-astra", 300e9),
                   line("gpt-6-1-sol", "gpt-6-sol", S_6sol))
gpt62astra = combine("gpt-6-2-astra", line("gpt-6-2-astra", "gpt-6-astra", 300e9))
gpt62sol = combine("gpt-6-2-sol", line("gpt-6-2-sol", "gpt-6-2-astra", 300e9),
                   line("gpt-6-2-sol", "gpt-6-1-sol", 130e9))
gpt61terra = combine("gpt-6-1-terra", line("gpt-6-1-terra", "gpt-5-6-terra", 20e9),
                     line("gpt-6-1-terra", "gpt-6-1-sol", 130e9))
gpt6luna = combine("gpt-6-luna", line("gpt-6-luna", "gpt-5-6-luna", 8e9),
                   line("gpt-6-luna", "gpt-6-sol", S_6sol))

print("Anthropic")
opus55 = combine("claude-opus-5-5", line("claude-opus-5-5", "claude-opus-5", 100e9),
                 line("claude-opus-5-5", "claude-fable-5-1", 150e9))
sonnet55 = combine("claude-sonnet-5-5", line("claude-sonnet-5-5", "claude-sonnet-5", 100e9),
                   line("claude-sonnet-5-5", "claude-opus-5-5", 80e9))
haiku55 = combine("claude-haiku-5-5", line("claude-haiku-5-5", "claude-haiku-4-5", 40e9),
                  line("claude-haiku-5-5", "claude-sonnet-5-5", 65e9))
# Haiku 5.5's long-prompt tier ($0.50/$2.50 above 100k) is 5x the short tier.
# Weighting the tiers 90/10 by request share raises its price by 1.4x and the
# central by sqrt(1.4) = 1.18x: a sensitivity, not applied.
print(f"  Haiku 5.5 with 90/10 tier weighting: x{math.sqrt(1.4):.2f} -> {haiku55*math.sqrt(1.4)/1e9:.1f}B")
fable52 = combine("claude-fable-5-2", line("claude-fable-5-2", "claude-fable-5-1", 150e9),
                  line("claude-fable-5-2", "claude-opus-5-5", 80e9))

print("Google")
hyd = combine("gemini-4-hydrogen", line("gemini-4-hydrogen", "gemini-3-8-flash", 40e9))
argon = combine("gemini-4-argon", line("gemini-4-argon", "gemini-3.1-pro-preview", 100e9),
                line("gemini-4-argon", "gemini-4-hydrogen", 40e9))
carbon = combine("gemini-4-carbon", line("gemini-4-carbon", "gemini-3.1-pro-preview", 100e9),
                 line("gemini-4-carbon", "gemini-4-hydrogen", 40e9))
neon = combine("gemini-4-neon", line("gemini-4-neon", "gemini-3.1-pro-preview", 100e9),
               line("gemini-4-neon", "gemini-4-hydrogen", 40e9))

print("xAI")
g47_serv = line("grok-4-7", "grok-4-6", 100e9)
g47_total = 2.1e12 / 15  # Epoch's 2.1e12 total at the ruled Grok 4 sparsity of 15x
print(f"  grok-4-7 total route: 2.1e12 / 15 = {g47_total/1e9:.1f}B")
grok47 = combine("grok-4-7", g47_serv, g47_total)

print("Meta")
wonder = combine("muse-wonder", line("muse-wonder", "muse-spark-1-3", 100e9))
ember = combine("muse-ember", line("muse-ember", "muse-glimmer", 30e9),
                line("muse-ember", "muse-spark-1-3", 100e9))

print("DeepSeek V4.1 Flash representative active count")
# 8B per prompt position (encoder half), 16B per generated position; an agentic
# run processes roughly three fresh input positions per output position.
for mix in (1, 3, 5):
    print(f"  input:output {mix}:1 -> {(mix*8 + 16)/(mix+1):.1f}B")


# --- attention shapes --------------------------------------------------------
def est_shape(n, share):
    ld = round((n / 196608) ** (1 / 3))  # the registry rounds L_dense first
    return round(share * ld), 128 * ld


SHARE = {"OpenAI": 0.65, "Anthropic": 0.70, "Google DeepMind": 0.25, "xAI": 1.00}

# --- the entries -------------------------------------------------------------
# (model_id, model, company, date, date_source, active, basis, low, high,
#  parameter_source_urls, notes, attention (L, d, basis) or None for the rule)
AA = "https://artificialanalysis.ai/models/"
R = []


def add(mid, name, co, date, dsrc, act, basis, lo, hi, psrc, notes, attn=None):
    R.append((mid, name, co, date, dsrc, act, basis, lo, hi, psrc, notes, attn))


add("gpt-6-sol", "GPT-6 Sol", "OpenAI", "2026-09-22", "https://openai.com/index/introducing-gpt-6-sol-and-luna",
    100e9, "estimated", 40e9, 270e9, AA + "gpt-6-sol",
    "100B is the geometric mean of two same-day price-and-speed lines: 89B against GPT-6 Astra at 300B and 105B against GPT-5.6 Sol at 150B. OpenAI attributes the 50% cut from GPT-5.6 Sol to caching and inference improvements, so the GPT-5.6 Sol line may read low. Range 40-270B, grade C.")
add("gpt-6-1-sol", "GPT-6.1 Sol", "OpenAI", "2026-09-29", "https://openai.com/index/introducing-gpt-6-1-sol/",
    130e9, "estimated", 50e9, 350e9, AA + "gpt-6-1-sol",
    "130B from two lines: 124B against GPT-6 Astra (one fifth the price, 0.9x its speed) and 140B against GPT-6 Sol (same price, half the speed). OpenAI sells an Ultrafast tier up to 8x faster on the same model, so speed is partly a serving choice. Range 50-350B, grade C.")
add("gpt-6-2-astra", "GPT-6.2 Astra", "OpenAI", "2026-11-17", "https://openai.com/index/introducing-gpt-6-2-astra-sol",
    300e9, "estimated", 100e9, 600e9, AA + "gpt-6-2-astra",
    "300B holds GPT-6 Astra's ruled prior. Against it the price-and-speed line gives 265B (0.76x the blended price, 1.02x slower), a 1.13x move below the evidence's resolution; OpenAI states no size or architecture change. Recurrent depth, if used as reported for GPT-6 Astra, is absorbed by the serving ladder. Range 100-600B, grade C.")
add("gpt-6-2-sol", "GPT-6.2 Sol", "OpenAI", "2026-11-17", "https://openai.com/index/introducing-gpt-6-2-astra-sol",
    130e9, "estimated", 50e9, 350e9, AA + "gpt-6-2-sol",
    "130B holds GPT-6.1 Sol's prior: the lines give 126B against GPT-6.2 Astra and 116B against GPT-6.1 Sol (same price, 1.25x faster), a move below resolution. Range 50-350B, grade C.")
add("gpt-6-1-terra", "GPT-6.1 Terra", "OpenAI", "2026-10-26", AA + "gpt-6-1-terra",
    20e9, "estimated", 8e9, 80e9, AA + "gpt-6-1-terra",
    "20B transfers the Terra-tier prior of GPT-5.6 Terra, which OpenAI tied to the mini tier. The ladder disagrees with itself: 16B against GPT-5.6 Terra, 82B against GPT-6.1 Sol at half its price. The high bound carries the Sol line. Grade C.")
add("gpt-6-luna", "GPT-6 Luna", "OpenAI", "2026-09-22", "https://openai.com/index/introducing-gpt-6-sol-and-luna",
    8e9, "estimated", 3e9, 20e9, AA + "gpt-6-luna",
    "8B holds GPT-5.6 Luna's nano-tier prior: the lines give 5B against GPT-5.6 Luna (half the price, same speed, cut attributed to inference improvements) and 22B against GPT-6 Sol, geometric mean 11B, below resolution. Range 3-20B, grade C.")
add("claude-opus-5-5", "Claude Opus 5.5", "Anthropic", "2026-09-22", "https://www.anthropic.com/news/claude-opus-5-5",
    80e9, "estimated", 35e9, 210e9, AA + "claude-opus-5-5",
    "80B: Anthropic says Opus 5.5 'requires less compute to serve than Opus 5, and its pricing reflects that' ($4/$20 against $5/$25). Lines give 73B against Opus 5 and 84B against Fable 5.1, geometric mean 78B. Fast mode shows speed is partly a serving choice. Range 35-210B, grade C.")
add("claude-sonnet-5-5", "Claude Sonnet 5.5", "Anthropic", "2026-09-28", AA + "claude-sonnet-5-5",
    65e9, "estimated", 30e9, 160e9, AA + "claude-sonnet-5-5",
    "65B from two lines: 82B against Sonnet 5 (same $2/$10, 1.4x faster) and 50B against Opus 5.5 (half its price, 1.3x faster). The Sonnet tier's 100B was a held transfer the price ladder never fit. Range 30-160B, grade C.")
add("claude-haiku-5-5", "Claude Haiku 5.5", "Anthropic", "2026-10-07", "https://www.anthropic.com/news/claude-haiku-5-5",
    10e9, "estimated", 4e9, 30e9, AA + "claude-haiku-5-5",
    "10B from two lines: 8B against Haiku 4.5 (a tenth of its short-prompt price, 2.3x faster) and 12B against Sonnet 5.5. Prompts over 100k tokens pay 5x the short-prompt rate; weighting the tiers 90/10 would give 12B. Range 4-30B, grade C.")
add("claude-fable-5-2", "Claude Fable 5.2", "Anthropic", "2026-11-09", "https://www.anthropic.com/news/claude-fable-and-mythos-5-2",
    110e9, "estimated", 45e9, 300e9, AA + "claude-fable-5-2",
    "110B from two lines: 117B against Fable 5.1 (0.8x price, 1.3x faster, the Opus 5.5 pattern Anthropic attributed to lower serving compute) and 111B against Opus 5.5 (twice its price, same speed). Fable and Mythos 5.2 share weights. Range 45-300B, grade C.")
add("gemini-4-argon", "Gemini 4 Argon", "Google DeepMind", "2026-09-30", "https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-argon/",
    120e9, "estimated", 50e9, 320e9, AA + "gemini-4-argon",
    "120B from two lines at standard ($4/$20) prices: 158B against Gemini 3.1 Pro at 100B (cross-generation, so it may read capability pricing as size) and 97B against Gemini 4 Hydrogen held at the 40B Flash prior. Google discloses no size. Range 50-320B, grade C.")
add("gemini-4-carbon", "Gemini 4 Carbon", "Google DeepMind", "2026-10-28", AA + "gemini-4-carbon",
    150e9, "estimated", 60e9, 400e9, AA + "gemini-4-carbon",
    "150B from two lines: 191B against Gemini 3.1 Pro and 117B against Gemini 4 Hydrogen. Same price as Argon and 1.5x slower. Google calls it its most capable reasoning model and discloses no size. Range 60-400B, grade C.")
add("gemini-4-neon", "Gemini 4 Neon", "Google DeepMind", "2026-11-18", AA + "gemini-4-neon",
    100e9, "estimated", 40e9, 260e9, AA + "gemini-4-neon",
    "100B from two lines: 122B against Gemini 3.1 Pro and 75B against Gemini 4 Hydrogen ($3/$15, 0.75x Argon's price, 1.3x faster). Google discloses no size. Range 40-260B, grade C.")
add("gemini-4-hydrogen", "Gemini 4 Hydrogen", "Google DeepMind", "2026-11-12", AA + "gemini-4-hydrogen",
    40e9, "estimated", 15e9, 90e9, AA + "gemini-4-hydrogen",
    "40B holds the 3.x Flash prior Hydrogen replaces: at Gemini 3.8 Flash's standard $1.50/$7.50 and 1.6x its speed the line gives 31B, below resolution. Range 15-90B, grade C.")
add("gemini-3-6-flash", "Gemini 3.6 Flash", "Google DeepMind", "2026-07-21", AA + "gemini-3-6-flash",
    40e9, "estimated", 15e9, 90e9, AA + "gemini-3-6-flash",
    "40B transfers the 3.x Flash prior held for Gemini 3.5, 3.7 and 3.8 Flash; 3.6 Flash carries 3.8 Flash's price exactly. Google discloses no size. Range 15-90B, grade C.")
add("grok-4-7", "Grok 4.7", "xAI", "2026-09-21", "https://decrypt.co/378824/xai-launches-grok-4-7",
    120e9, "estimated", 50e9, 250e9, "https://epoch.ai/models/grok-4-7; " + AA + "grok-4-7",
    "120B from two lines: Epoch's 2.1e12 total at the ruled Grok 4 sparsity of 15x gives 140B; same price as Grok 4.6 and 1.07x its speed gives 97B. xAI states 'the same price and speed' as Grok 4.6; the 2.1T traces to no xAI document. Range 50-250B, grade C.")
add("muse-wonder", "Muse Wonder", "Meta", "2026-10-12", "https://research.meta.ai/blog/muse-wonder",
    200e9, "estimated", 80e9, 500e9, AA + "muse-wonder",
    "200B: $4/$20 against Muse Spark 1.3's $1.25/$4.25 is 3.8x on the blend at 0.9x its speed, giving 206B on Spark 1.3's 100B, itself a price transfer from Muse Glimmer. Meta says Wonder builds on 'larger, stronger base models'. Range 80-500B, grade C.")
add("muse-wonder-full", "Muse Wonder Full", "Meta", "2026-10-12", "https://research.meta.ai/blog/muse-wonder",
    200e9, "estimated", 80e9, 800e9, "https://research.meta.ai/blog/muse-wonder",
    "No price or speed exists: Full is sold only inside Muse Code subscriptions. 200B ties it to Muse Wonder, as the registry ties internal models to their stated peer, with the high bound widened because Meta presents Full as the stronger model. Grade C.")
add("muse-ember", "Muse Ember", "Meta", "2026-11-09", AA + "muse-ember",
    12e9, "estimated", 4e9, 30e9, AA + "muse-ember",
    "12B from two lines: 8B against Muse Glimmer (0.35x its blended price, 4.4x its speed) and 16B against Muse Spark 1.3. Meta discloses no size. Range 4-30B, grade C.")
add("qwen3.8-max-0902", "Qwen3.8-Max-0902", "Alibaba", "2026-09-02", "https://www.tbench.ai/leaderboard",
    95e9, "estimated", 76e9, 114e9, "https://home.alibabagroup.com/document-2021044032125272064; https://huggingface.co/Qwen/Qwen3.8-2.4T-A95B",
    "Alibaba states Qwen3.8-Max activates 95B of 2.4T and builds the hosted model on the open Qwen3.8-2.4T-A95B checkpoint. Estimated only because the 0902 snapshot cannot be tied to released weights; the 0.8-1.2x band is the registry's identity-gap convention.",
    (55, 9984, "estimated"))
add("kimi-k3-1-pro", "Kimi K3.1 Pro", "Moonshot AI", "2026-10-23", AA + "kimi-k3-1-pro",
    104e9, "estimated", 85e9, 165e9, "https://huggingface.co/moonshotai/Kimi-K3.1-Pro; " + AA + "kimi-k3-1-pro",
    "Open weights with Kimi K3's architecture plus a 2,048-token sparse indexer. 104B active is the aggregator figure the registry carries for K3; Moonshot states none. Attention: 24 full MLA layers, 96 heads at (192+128)/2, an upper bound under the indexer.",
    (24, 15360, "reported"))
add("fireworks-ember-1", "Ember-1", "Fireworks AI", "2026-09-24", "https://openrouter.ai/fireworks/ember-1",
    104e9, "estimated", 85e9, 165e9, "https://fireworks.ai/models/fireworks/ember-1; https://huggingface.co/moonshotai/Kimi-K3",
    "Fireworks' post-trained Kimi K3 (2.78T, same architecture), so it takes K3's 104B and range. Attention from K3's public config: 24 full MLA layers, 96 heads at (192+128)/2.",
    (24, 15360, "reported"))
add("deepseek-v4-flash-0731", "DeepSeek V4 Flash 0731", "DeepSeek", "2026-07-31", "https://huggingface.co/blog/ResterChed/deepseek-v4-flash-official-release",
    13e9, "reported", None, None, "https://deepseek.com/en/news/v4-preview/; https://build.nvidia.com/deepseek-ai/deepseek-v4-flash-0731.md",
    "284B total, 13B active, the V4-Flash architecture re-post-trained. Attention follows the registry's V4 treatment: compressed attention does not map onto the dense recipe, so the shape is the estimated rule.",
    None)
add("deepseek-v4-1-flash-1017", "DeepSeek V4.1 Flash 1017", "DeepSeek", "2026-10-17", "https://recipes.vllm.ai/deepseek-ai/DeepSeek-V4.1-Flash",
    10e9, "estimated", 8e9, 16e9, "https://recipes.vllm.ai/deepseek-ai/DeepSeek-V4.1-Flash; https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017",
    "Causal encoder-decoder: 8B active per prompt position, 16B per generated position, 552B backbone plus 196B Engram tables. 10B is the average at three processed input positions per output; the range is the two published counts. Launch weights 0909; 1017 is a weight update.",
    None)
add("mimo-v2-6-pro", "MiMo-V2.6-Pro", "Xiaomi", "2026-09-21", AA + "mimo-v2-6-pro",
    42e9, "reported", None, None, "https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL",
    "Model card: 1.02T total, 42B activated. 10 of 70 layers are global attention, the rest a 128-token sliding window; 128 heads at q/k 192 and v 128.",
    (10, 20480, "reported"))
add("mimo-v2-6-flash", "MiMo-V2.6-Flash", "Xiaomi", "2026-09-21", AA + "mimo-v2-6-flash",
    15e9, "reported", None, None, "https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Flash-RL",
    "Model card: 309B total, 15B activated. 9 of 48 layers are global attention, the rest a 128-token sliding window; 64 heads at q/k 192 and v 128.",
    (9, 10240, "reported"))
add("step-5-preview", "Step 5 Preview", "StepFun", "2026-09-18", AA + "step-5-preview",
    27e9, "reported", None, None, "https://huggingface.co/stepfun-ai/Step-5-Preview",
    "Model card: 600B total, 27B active. Full attention every fourth of 92 layers (23), sparse top-512, the rest a 512-token window; 64 heads of 192. The sparse selection makes the full-layer count an upper bound.",
    (23, 12288, "reported"))
add("mistral-large-4", "Mistral Large 4", "Mistral AI", "2026-10-06", "https://docs.mistral.ai/resources/changelogs",
    49e9, "reported", None, None, "https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B",
    "Model card: 1T total, 49B active per token, 52B including embeddings and output layers. 72 layers of MLA with a 2,048-token indexer, 64 heads of 128; the indexer makes the count an upper bound. Public API preview 2026-10-06; weights later in October.",
    (72, 8192, "reported"))
add("hy4", "Hy4", "Tencent", "2026-11-03", AA + "tencent-hy4",
    49e9, "reported", None, None, "https://huggingface.co/tencent/Hy4-preview; https://tech-insider.org/tencent-hy4-open-source-770b-parameters-1m-token-context-2026/",
    "Tencent states 770B total, 49B activated per token; Artificial Analysis lists 774B and 50.2B. Shape from the Hy4 preview config: 78 sparse-attention layers, top-2,048, 64 heads at q/k 256 and v 256, an upper bound.",
    (78, 16384, "reported"))
add("hy4-preview", "Hy4 Preview", "Tencent", "2026-08-28", "https://huggingface.co/tencent/Hy4-preview",
    49e9, "reported", None, None, "https://huggingface.co/tencent/Hy4-preview",
    "Model card: 770B total, 49B activated, plus a 10B MTP layer (0.7B active) used only for drafting. 78 sparse-attention layers, top-2,048, 64 heads at 256; an upper bound.",
    (78, 16384, "reported"))
add("hy4-flash", "Hy4 Flash", "Tencent", "2026-11-16", "https://technode.com/2026/11/19/tencent-releases-hy4-flash-model-weights-for-local-deployment/",
    11.3e9, "reported", None, None, "https://huggingface.co/tencent/Hy4-flash",
    "Model card: 11.3B activated text parameters (12B rounded), 155.5B excluding 63.5B Engram tables. 12 sparse-attention layers of 42, 32 heads at 256, the rest a 512-token window.",
    (12, 8192, "reported"))
add("inkling-2-small", "Inkling 2 Small", "Thinking Machines", "2026-11-05", AA + "inkling-2-small",
    17e9, "reported", None, None, "https://huggingface.co/thinkingmachines/Inkling-2-Small",
    "Model card: 594B total, 17B active. 8 of 48 layers are full attention, the rest a 1,024-token window; 48 heads of 128.",
    (8, 6144, "reported"))
add("inkling-small", "Inkling Small", "Thinking Machines", "2026-07-30", "https://openrouter.ai/thinkingmachines/inkling-small",
    12e9, "reported", None, None, "https://huggingface.co/thinkingmachines/Inkling-Small",
    "Model card: 276B total, 12B active. 7 of 42 layers are full attention, the rest a 512-token window; 32 heads of 128.",
    (7, 4096, "reported"))
add("nvidia-nemotron-3-5-super-vl-120b-a12b", "Nemotron 3.5 Super VL 120B-A12B", "NVIDIA", "2026-10-15", AA + "nemotron-3-5-super-vl",
    12e9, "reported", None, None, "https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16",
    "12B active as named in the release; 120B total. Hybrid: 7 attention layers among 36 Mamba and 36 MoE blocks; 32 heads of 128. Mamba layers carry no context-growing attention.",
    (7, 4096, "reported"))
add("beam-1-0", "Beam 1.0", "Reflection AI", "2026-10-16", "https://recipes.vllm.ai/reflection/Beam-1.0-501B-A23B",
    23e9, "reported", None, None, "https://huggingface.co/reflection/Beam-1.0-501B-A23B",
    "501B total, 23B active as named in the release. 9 of 52 layers are full NoPE attention, the rest a 512-token window; 48 heads of 128.",
    (9, 6144, "reported"))
add("gpt-5-4-mini", "GPT-5.4 mini", "OpenAI", "2026-03-17", AA + "gpt-5-4-mini",
    20e9, "estimated", 8e9, 60e9, "https://developers.openai.com/api/docs/pricing",
    "20B transfers the registry's mini-tier prior (o4-mini, gpt-5-mini, GPT-5.6 Terra). Not an autumn release; included because it is on the Terminal-Bench 4.1 board. Range 8-60B, grade C.")

HEADER = ["model_id", "model", "company", "model_release_date", "model_release_source", "flops_per_token",
          "flops_per_token_method", "active_parameters", "active_parameters_basis", "active_parameters_low",
          "active_parameters_high", "encoder_parameters", "encoder_parameters_basis", "decoder_parameters",
          "decoder_parameters_basis", "parameter_source", "notes", "attention_layers", "attention_width",
          "attention_basis"]


def i(x):
    return str(int(round(x)))


rows = []
for mid, name, co, date, dsrc, act, basis, lo, hi, psrc, notes, attn in R:
    assert len(notes) <= 365, (mid, len(notes))
    if attn is None:
        share = SHARE.get(co, 0.70)
        L, d = est_shape(act, share)
        ab = "estimated"
    else:
        L, d, ab = attn
    src = f"{psrc}; {NOTE}#{mid}; {ATTN}"
    rows.append([mid, name, co, date, dsrc, i(2 * act), "two_active_parameters", i(act), basis,
                 i(lo) if lo else "", i(hi) if hi else "", "not_applicable", "not_applicable",
                 "not_applicable", "not_applicable", src, notes, str(L), str(d), ab])

rows.append(["copilot-fusion", "GitHub Copilot Fusion", "GitHub", "2026-10-28",
             "https://github.blog/changelog/2026-11-17-github-copilot-fusion-updates-more-availability-benchmarks-and-models",
             "not_applicable", "not_applicable", "not_applicable", "not_applicable", "", "", "not_applicable",
             "not_applicable", "not_applicable", "not_applicable",
             f"https://github.blog/ai-and-ml/github-copilot/project-hydrafusion-frontier-quality-via-multi-model-orchestration/; {NOTE}#copilot-fusion",
             "A product that routes each task across several Anthropic, OpenAI and Microsoft models (Max tier adds Sonnet 5.5; High adds GPT-6.1 Terra), so no single per-token coefficient applies; a row needs per-model token counts.",
             "not_applicable", "not_applicable", "not_applicable"])

with open(OUT, "w", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(HEADER)
    w.writerows(rows)
print(f"\nwrote {len(rows)} rows to {OUT}")
for r in rows:
    print(f"  {r[0]:42s} {r[7]:>14s} {r[8]:10s} {r[9]:>13s} {r[10]:>13s}  L={r[17]} d={r[18]} {r[19]}")
