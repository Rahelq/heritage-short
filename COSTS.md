# Resource and cost measurements

## Measured local build (26 November 2026)
| Stage | Wall time (s) | GPU minutes |
|---|---:|---|
| Radio cut and subtitles | 17.63 | 0 (CPU workflow) |
| Music integration | 5.29 | 0 |
| Cached motion | 0.27 | 0 |
| Final assembly | 136.12 | 0 |
| Entire build | 159.32 | 0 |
| Individual cached S03 motion request | 0.22 | 0 |

Final timeline: 79.63 seconds. Source soundtrack: 90 seconds. No additional AI calls in this build.

## Generation resources
- Cloudflare: landscape smoke test 45.57 seconds, 1024×576. 18 successful images reported (1 test, 6 anchors, 11 keyframes); earlier anchors and test calls may not all be logged. Per-keyframe latency in `runs.jsonl`. Remote GPU allocation unknown.
- Gemini: 11 final narration clips, multiple tests and retries; provider latency in `runs.jsonl` where recorded. Remote GPU minutes unknown. Daily quota exhausted for initial model; alternate model used.
- ACE-Step: six candidates on Kaggle Tesla T4 x2 environment; last original candidate measured 8.04 seconds. The exact summed inference wall times should be extracted from `original_music_runs.jsonl` and `ethiopian_music_runs.jsonl`. The session had two GPUs available, but actual device utilization and total allocation minutes were not measured; inference time is not total GPU session time.

## Costs and gaps
Free-tier resources were chosen; actual billed amount has not been checked against provider dashboards. Local FFmpeg operations incur no model API charge, but electricity and hardware costs are not measured. Cloudflare bills by model-specific neuron usage; a list-price equivalent requires actual usage and verified tariff. Gemini list-price equivalent requires recorded token/audio usage and model tariffs; these are not fully available. Kaggle allocation is not a paid cloud GPU purchase. Do not report unknown costs as zero or fabricate a frontier comparison. No controlled frontier benchmark was completed.
