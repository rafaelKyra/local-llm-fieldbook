# Inkling 2 Mini in Strata on an RTX 3090

Measured on 29 November 2026 on one RTX 3090 (24 GiB). Inkling used Strata's
CUDA engine 0.1.71 and the official packs with DFlash2 Mix. Qwen Flash Next
used the existing Strata IQ3_S profile with MTP and a 256K context limit.

| Profile | Short decode median, tok/s | Functional checks |
|---|---:|---:|
| Inkling 2 Mini SQ-15, FP16 KV, 128K | 121.99 (6 requests) | 8/9 |
| Inkling 2 Mini SQ-20 v2, default KV, 128K | 117.75 (3 requests) | 2/3 |
| Inkling 2 Mini SQ-20 v2, k8v8 KV, 128K | 114.76 (3 requests) | 8/9 |
| Qwen Flash Next IQ3_S + MTP | 70.53 (3 requests) | 2/3 |

The short requests asked for an LRU cache, a CSV parser and a range merge.
They ran sequentially with a 384-token cap. Decode rate uses server-reported
completion tokens and streaming time from first to last token. It includes
reasoning and excludes prefill. The installed SQ-15 ranged from 113.79 to
137.89 tok/s. Visible-answer decode had a median of 150.58 tok/s and a peak
of 172.52 tok/s on those six requests.

| Profile | Input tokens | Markers recovered | First token | Decode rate | Total |
|---|---:|---:|---:|---:|---:|
| SQ-15 FP16 | 90,563 | 3/3 | 64.30 s | 59.08 tok/s | 65.82 s |
| SQ-20 v2 k8v8 | 90,563 | 3/3 | 81.63 s | 5.81 tok/s | 96.96 s |
| SQ-15 FP16 | 128,963 | 3/3 | 108.74 s | 49.02 tok/s | 110.56 s |

The long inputs were synthetic Python text with three markers. The same
largest document tokenized to 158,209 input tokens with Qwen. Its round
took 83.84 s and returned one complete marker before the 120-token output
cap. Tokenization and effective reasoning budgets differed across models.

On SQ-15, explicitly logged DFlash2 beam widths 1, 2 and 4 yielded short
decode medians of 124.66, 125.09 and 125.04 tok/s (six requests each).
The first attempt did not propagate the beam flags. These figures come
from the rerun with the flags confirmed in the engine log.

The functional checks used hidden tests on frozen candidate patches for
synthetic recovery tasks. Both nine-case Inkling runs missed the case
that required a blocker report. These were direct inference checks and
do not establish RAFA Forge tool performance. The three-case arms used
the same subset of the nine-case suite.

[Per-request timings and per-case outcomes](2026-11-29-inkling-strata-rtx3090.json)
