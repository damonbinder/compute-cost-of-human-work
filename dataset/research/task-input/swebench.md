# Task input size: SWE-bench Verified rows

*Created 2026-11-25 15:38.*

`input_bits` counts the text that reached the model from outside during each issue, at one bit per character. For the 92 Epoch AI SWE-bench Verified rows that text is in Epoch's published Inspect logs: every issue's sample holds the full message list the agent worked through. `swebench_input.py` reads those message lists and produces every number below, writing per-issue counts and the row values. `input_type` is `variable` on every row, because the agent's own commands decide how much file content and command output it receives.

## What is counted

Each issue is one ZIP member, `samples/<instance_id>_epoch_1.json`, inside the run's `.eval` log on Epoch's public S3 bucket (log URLs are in [epoch-swebench-bins.md](../epoch-swebench-bins.md#logs-read-and-logs-not-read)). The script range-reads only that member, decompresses it as a stream, and stops once the top-level `messages` list has parsed, so the much larger event record after it is never fetched. Over the 31 runs that is 15,004 members and 2.6 GB of compressed reads; nothing is saved but the counts.

Within the message list:

- every system message counts (the harness prompt; two on the Codex CLI run, the CLI's own 24,046-character prompt and its permissions block),
- every user message counts: the issue text and the harness's own messages, which on the bash-agent runs are the token-budget notices after each turn, and on the Codex CLI run also the `AGENTS.md` and environment-context blocks,
- every tool-result message counts, as its text parts; when a tool call fails on the bash-agent runs, Inspect stores the result with empty content and the error text in a separate `error` field, and that error text is what the model was sent as the result, so it counts too (it occurs in 4,914 of the 15,004 issues and is 0.36% of all counted input; the table's last column gives it per row, and on the two CLI-harness runs the error text is already inside the content),
- assistant messages (text, reasoning, tool-call arguments) do not count, and neither do tool definitions, which are sent outside the message list.

No message in any of the 15,004 samples holds an image or other non-text part, an `attachment://` reference, or a compaction marker. Every sample's message count equals the `message_count` in the run's `summaries.json`.

The script reproduces the hand-counted example for run `agen-epoch-swebench-dsv4promax`, issue `astropy__astropy-12907`: system message 1,411 characters, 11 user messages 3,823 (the issue is 2,663), 11 tool results 20,769, total 26,003.

## Averaging

Each row's input uses the same issues and statistic as its `tokens`: the sum over every issue in the row's difficulty bin, including ones whose grading did not return, divided by the completed evaluations in that bin ([epoch-swebench-bins.md](../epoch-swebench-bins.md#denominator)). The script rebuilds each row's `tokens` from the per-instance counters by that rule and asserts agreement with `points.csv` to one part in 10⁹ before writing anything. `issues_included` is the number of issues in the bin.

## Claude Code sub-agents

The `agen-epoch-swebench-opus46cc` run is the Claude Code harness, which launched `Task` sub-agents 302 times in 273 of its 484 issues. Each sub-agent's own prompt and tool output went to the model in a separate conversation that is not in the sample's message list; only the sub-agent's returned result is. Its four rows are blank. The table gives their main-conversation figure, which is a lower bound. The Codex CLI run launched no sub-agents.

## Per-row values

Means per completed evaluation, in characters. `input_bits` equals the input characters, and `input_evidence` is `exact` on the 88 filled rows.

| Point | Issues | Completed | System | User | Tool | Input characters | Of which tool-error text |
|---|---:|---:|---:|---:|---:|---:|---:|
| agen-epoch-swebench-dsv4promax-15m1h | 254 | 254 | 1411 | 9614 | 96187 | 107252 | 40 |
| agen-epoch-swebench-dsv4promax-lt15m | 185 | 185 | 1411 | 7002 | 65888 | 74354 | 52 |
| agen-epoch-swebench-gemini25pro-15m1h | 254 | 254 | 1411 | 5407 | 38691 | 46669 | 1160 |
| agen-epoch-swebench-gemini25pro-lt15m | 185 | 184 | 1419 | 4170 | 27273 | 33310 | 448 |
| agen-epoch-swebench-gemini31pro-ct-15m1h | 254 | 254 | 1411 | 12069 | 87135 | 100762 | 147 |
| agen-epoch-swebench-gemini31pro-ct-gt4h | 3 | 3 | 1411 | 18630 | 228261 | 248610 | 308 |
| agen-epoch-swebench-gemini31pro-ct-lt15m | 185 | 185 | 1411 | 8353 | 61417 | 71264 | 84 |
| agen-epoch-swebench-gemini35flash-15m1h | 254 | 254 | 1411 | 7736 | 59046 | 68308 | 115 |
| agen-epoch-swebench-gemini35flash-1h4h | 42 | 42 | 1411 | 9586 | 79372 | 90463 | 94 |
| agen-epoch-swebench-gemini35flash-gt4h | 3 | 3 | 1411 | 10087 | 90452 | 102118 | 168 |
| agen-epoch-swebench-gemini35flash-lt15m | 185 | 185 | 1411 | 6380 | 47032 | 54874 | 52 |
| agen-epoch-swebench-gemini3flash-15m1h | 254 | 254 | 1411 | 9161 | 50894 | 62225 | 759 |
| agen-epoch-swebench-gemini3flash-gt4h | 3 | 3 | 1411 | 11473 | 60716 | 74456 | 856 |
| agen-epoch-swebench-gemini3flash-lt15m | 185 | 185 | 1411 | 6962 | 36593 | 45080 | 114 |
| agen-epoch-swebench-gemini3pro-15m1h | 254 | 254 | 1411 | 12863 | 104235 | 119262 | 754 |
| agen-epoch-swebench-gemini3pro-gt4h | 3 | 3 | 1411 | 12291 | 168584 | 182881 | 594 |
| agen-epoch-swebench-gemini3pro-lt15m | 185 | 185 | 1411 | 9937 | 67992 | 79728 | 388 |
| agen-epoch-swebench-glm5-15m1h | 254 | 238 | 1506 | 14031 | 102118 | 118128 | 473 |
| agen-epoch-swebench-glm5-gt4h | 3 | 3 | 1411 | 13440 | 103677 | 118832 | 304 |
| agen-epoch-swebench-glm5-lt15m | 185 | 180 | 1450 | 11254 | 79489 | 92587 | 393 |
| agen-epoch-swebench-glm52max-15m1h | 254 | 254 | 1411 | 11892 | 91346 | 104748 | 99 |
| agen-epoch-swebench-glm52max-1h4h | 42 | 42 | 1411 | 18065 | 152834 | 172596 | 286 |
| agen-epoch-swebench-glm52max-gt4h | 3 | 3 | 1411 | 16143 | 97162 | 114740 | 24 |
| agen-epoch-swebench-glm52max-lt15m | 185 | 184 | 1419 | 8410 | 60730 | 70651 | 92 |
| agen-epoch-swebench-gpt41-lt15m | 185 | 184 | 1419 | 5876 | 55410 | 62889 | 185 |
| agen-epoch-swebench-gpt4o1120-lt15m | 185 | 185 | 1411 | 5729 | 46565 | 54265 | 560 |
| agen-epoch-swebench-gpt51codex-15m1h | 254 | 254 | 24408 | 6396 | 95365 | 126169 | 0 |
| agen-epoch-swebench-gpt51codex-gt4h | 3 | 3 | 24408 | 6288 | 115794 | 146490 | 0 |
| agen-epoch-swebench-gpt51codex-lt15m | 185 | 185 | 24408 | 5876 | 63772 | 94056 | 0 |
| agen-epoch-swebench-gpt51high-15m1h | 254 | 254 | 1411 | 8593 | 173222 | 184173 | 947 |
| agen-epoch-swebench-gpt51high-lt15m | 185 | 185 | 1411 | 7006 | 138440 | 147671 | 813 |
| agen-epoch-swebench-gpt52high-15m1h | 254 | 254 | 1411 | 9595 | 85831 | 96940 | 103 |
| agen-epoch-swebench-gpt52high-gt4h | 3 | 3 | 1411 | 12059 | 140124 | 153790 | 196 |
| agen-epoch-swebench-gpt52high-lt15m | 185 | 185 | 1411 | 7224 | 64338 | 73158 | 186 |
| agen-epoch-swebench-gpt53codex-15m1h | 254 | 254 | 1411 | 6413 | 76721 | 84551 | 6 |
| agen-epoch-swebench-gpt53codex-1h4h | 42 | 42 | 1411 | 8277 | 125602 | 135298 | 8 |
| agen-epoch-swebench-gpt53codex-gt4h | 3 | 3 | 1411 | 6713 | 104539 | 112675 | 12 |
| agen-epoch-swebench-gpt53codex-lt15m | 185 | 185 | 1411 | 5073 | 53097 | 59583 | 2 |
| agen-epoch-swebench-gpt54high-15m1h | 254 | 254 | 1411 | 5098 | 141610 | 148233 | 115 |
| agen-epoch-swebench-gpt54high-1h4h | 42 | 42 | 1411 | 6595 | 219708 | 227929 | 214 |
| agen-epoch-swebench-gpt54high-gt4h | 3 | 3 | 1411 | 6480 | 238937 | 246827 | 0 |
| agen-epoch-swebench-gpt54high-lt15m | 185 | 185 | 1411 | 3998 | 88027 | 93529 | 93 |
| agen-epoch-swebench-gpt5high-15m1h | 254 | 254 | 1411 | 9691 | 139970 | 151230 | 158 |
| agen-epoch-swebench-gpt5high-gt4h | 3 | 3 | 1411 | 7921 | 142208 | 151581 | 41 |
| agen-epoch-swebench-gpt5high-lt15m | 185 | 185 | 1411 | 7969 | 113483 | 122955 | 92 |
| agen-epoch-swebench-gpt5med-15m1h | 254 | 254 | 1411 | 7247 | 93613 | 102507 | 237 |
| agen-epoch-swebench-gpt5med-lt15m | 185 | 185 | 1411 | 5718 | 76697 | 83860 | 34 |
| agen-epoch-swebench-gpt5mini-15m1h | 254 | 254 | 985 | 6514 | 97044 | 104762 | 219 |
| agen-epoch-swebench-gpt5mini-lt15m | 185 | 185 | 985 | 5387 | 75706 | 82319 | 240 |
| agen-epoch-swebench-kimik25-15m1h | 254 | 254 | 1411 | 9043 | 79264 | 89771 | 53 |
| agen-epoch-swebench-kimik25-gt4h | 3 | 3 | 1411 | 10056 | 85496 | 96963 | 0 |
| agen-epoch-swebench-kimik25-lt15m | 185 | 185 | 1411 | 6631 | 55382 | 63461 | 36 |
| agen-epoch-swebench-kimik26-15m1h | 254 | 254 | 1411 | 9710 | 66286 | 77502 | 95 |
| agen-epoch-swebench-kimik26-1h4h | 42 | 42 | 1411 | 13592 | 102982 | 118154 | 169 |
| agen-epoch-swebench-kimik26-lt15m | 185 | 185 | 1411 | 6856 | 42835 | 51120 | 18 |
| agen-epoch-swebench-o3med-15m1h | 254 | 254 | 1411 | 17995 | 71313 | 92798 | 2078 |
| agen-epoch-swebench-o3med-lt15m | 185 | 184 | 1419 | 15527 | 73540 | 90748 | 262 |
| agen-epoch-swebench-opus4-15m1h | 254 | 254 | 1411 | 8704 | 56143 | 66301 | 43 |
| agen-epoch-swebench-opus4-gt4h | 3 | 3 | 1411 | 9184 | 51579 | 62198 | 24 |
| agen-epoch-swebench-opus4-lt15m | 185 | 185 | 1411 | 7046 | 46718 | 55209 | 34 |
| agen-epoch-swebench-opus41-15m1h | 254 | 254 | 1411 | 9572 | 59565 | 70585 | 37 |
| agen-epoch-swebench-opus41-1h4h | 42 | 42 | 1411 | 10899 | 75179 | 87569 | 81 |
| agen-epoch-swebench-opus41-gt4h | 3 | 3 | 1411 | 10929 | 61810 | 74150 | 0 |
| agen-epoch-swebench-opus41-lt15m | 185 | 185 | 1411 | 7871 | 48251 | 57554 | 20 |
| agen-epoch-swebench-opus45-15m1h | 254 | 254 | 1411 | 6219 | 38334 | 45972 | 8 |
| agen-epoch-swebench-opus45-1h4h | 42 | 42 | 1411 | 8564 | 71681 | 81702 | 46 |
| agen-epoch-swebench-opus45-gt4h | 3 | 3 | 1411 | 7208 | 44180 | 52799 | 0 |
| agen-epoch-swebench-opus45-lt15m | 185 | 185 | 1411 | 4558 | 25375 | 31347 | 3 |
| agen-epoch-swebench-opus46-15m1h | 254 | 254 | 1411 | 5553 | 18119 | 25124 | 41 |
| agen-epoch-swebench-opus46-1h4h | 42 | 42 | 1411 | 7405 | 39877 | 48766 | 73 |
| agen-epoch-swebench-opus46-gt4h | 3 | 3 | 1411 | 5927 | 28500 | 35851 | 12 |
| agen-epoch-swebench-opus46-lt15m | 185 | 185 | 1411 | 4098 | 9697 | 15227 | 22 |
| agen-epoch-swebench-opus46cc-15m1h | 254 | 254 | 13083 | 3339 | 36791 | 53214 | 0 |
| agen-epoch-swebench-opus46cc-1h4h | 42 | 42 | 13086 | 3567 | 84358 | 101011 | 0 |
| agen-epoch-swebench-opus46cc-gt4h | 3 | 3 | 13062 | 3222 | 59596 | 75879 | 0 |
| agen-epoch-swebench-opus46cc-lt15m | 185 | 185 | 13081 | 2814 | 23645 | 39540 | 0 |
| agen-epoch-swebench-opus47max-15m1h | 254 | 254 | 1411 | 10001 | 71141 | 82633 | 80 |
| agen-epoch-swebench-opus47max-1h4h | 42 | 42 | 1411 | 15421 | 136288 | 153166 | 45 |
| agen-epoch-swebench-opus47max-gt4h | 3 | 3 | 1411 | 11210 | 86599 | 99221 | 0 |
| agen-epoch-swebench-opus47max-lt15m | 185 | 185 | 1411 | 6760 | 42350 | 50551 | 30 |
| agen-epoch-swebench-qwen37max-15m1h | 254 | 254 | 1411 | 7662 | 45646 | 55009 | 290 |
| agen-epoch-swebench-qwen37max-gt4h | 3 | 3 | 1411 | 8226 | 42447 | 52311 | 227 |
| agen-epoch-swebench-qwen37max-lt15m | 185 | 185 | 1411 | 5577 | 29169 | 36379 | 222 |
| agen-epoch-swebench-sonnet37-15m1h | 254 | 254 | 1411 | 7136 | 51907 | 61027 | 573 |
| agen-epoch-swebench-sonnet37-gt4h | 3 | 3 | 1411 | 8434 | 54236 | 64206 | 125 |
| agen-epoch-swebench-sonnet37-lt15m | 185 | 185 | 1411 | 5701 | 42132 | 49500 | 257 |
| agen-epoch-swebench-sonnet45-15m1h | 254 | 254 | 1411 | 12285 | 92368 | 106082 | 18 |
| agen-epoch-swebench-sonnet45-lt15m | 185 | 185 | 1411 | 10483 | 77570 | 89471 | 7 |
| agen-epoch-swebench-sonnet46-15m1h | 254 | 254 | 1411 | 6459 | 32832 | 40744 | 42 |
| agen-epoch-swebench-sonnet46-1h4h | 42 | 42 | 1411 | 10044 | 72685 | 84175 | 35 |
| agen-epoch-swebench-sonnet46-gt4h | 3 | 3 | 1411 | 7803 | 53202 | 62416 | 0 |
| agen-epoch-swebench-sonnet46-lt15m | 185 | 185 | 1411 | 4614 | 18757 | 24788 | 6 |
