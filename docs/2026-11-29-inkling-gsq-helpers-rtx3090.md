# Inkling IQ3_S and helper follow-up on RTX 3090

Measured on 29 November 2026 using the same three short coding prompts as the earlier Strata baseline, with a 384-token cap and low reasoning effort. The SQ-15 row is the previously published 128K baseline. The two IQ3_S solo rows used a 72K context limit. These requests measure streaming speed, without grading the resulting code.

| Profile | Requests | Median decode (tok/s) | Median time to first token (s) |
| --- | ---: | ---: | ---: |
| Strata SQ-15 + DFlash2 Mix | 6 | 121.99 | — |
| Strata ISTA IQ3_S + DFlash2 Mix | 6 | 107.97 | 0.179 |
| llama.cpp CUDA b12823, ISTA IQ3_S + ISTA DSpark Q8_0 | 6 | 85.91 | 0.233 |
| llama.cpp CUDA, same IQ3_S with Nano requests overlapping | 3 | 72.03 | 0.217 |

The IQ3_S target GGUF was 11.43 GB, versus 14.35 GB for the SQ-15 native target pack. Strata 0.1.71 accepted the GGUF target. It rejected the ISTA Q8_0 drafter tensor layout, reporting a missing `fuse_weight`. The explicit Strata DFlash2 Mix sidecar loaded and was active. The CUDA llama.cpp backend accepted the ISTA Q8_0 drafter and reported accepted proposals. BF16 was not tested.

Nano and llama.cpp IQ3_S both served requests on the same GPU. Nano passed all six exact-match probes in that run. System-wide free VRAM snapshots were 4,762 MiB solo and 4,699 MiB with Nano. These are two snapshots and do not establish the peak at a full 72K prompt. Native Strata IQ3_S plus Nano was not measured in this run. No production model was replaced.

## LM Studio helper screen

Each row used one run of the same three synthetic probes at an 8,192-token context limit. This is a screen for exact structured behavior. Checkpoint labels identify the actual local variants. Speculative decoding was not explicitly configured for the LM Studio runs.

| Model | Exact code locator | Exact Romanian quote | Tool call | Total |
| --- | --- | --- | --- | ---: |
| Mellum 2.1 Thinking MTP i1 | Yes | Yes | Yes | 3/3 |
| Spark X2.6 Paretrix | Yes | No | Yes | 2/3 |
| LFM-3 Coder Claude Distill | No | Yes | Yes | 2/3 |
| Nanbeige4 3B Thinking distill | Yes | No | No | 1/3 |
| LFM2.5 Fable5 coding agent | No | No | Yes | 1/3 |
| Codepilot local 1.5B | No | No | No | 0/3 |

Nano previously scored 9/9 on three repetitions of these short inputs via its KRAFTON runtime, and 6/6 in the overlapping run above. In the Mellum LM Studio run, the code and tool requests took 3.340 s and 0.891 s. Spark took 1.381 s and 0.451 s on those same requests. LFM-3 Coder returned the correct path and line but the symbol value was `def`.

## How this relates to the separate Mercury-run LM Studio report

The reported 11-model order is reproduced from the eight records in its primary CSV plus the five Qwen run CSVs, with six and five measured records respectively. Recomputed top scores are LFM-3 Coder 0.875, Qwen2.5-Coder 3B 0.823 and Qwen2.5-Coder 7B 0.816. Small rounding differences do not change the order. The composite weights favor a specific mix of triage, legal extraction, estimated speed, and a repetition heuristic. The harness estimates decode using the time difference between two separate requests. The code grader accepts file and symbol mentions anywhere in the concatenated answer and reasoning. Patch lengths are recorded without executing the patches. Treat these data as a shortlist for a larger evaluation of file localization, tool calls, and patch correctness.
