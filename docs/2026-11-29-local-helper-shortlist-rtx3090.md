# Local helper shortlist on RTX 3090

Measured on 29 November 2026. Seven checkpoints ran the same 30 synthetic requests, 210 in total. The suite checks ten exact file/line/symbol locators, ten single-call OpenAI tool payloads and ten Romanian quote-and-locator responses, including two cases with missing evidence. Five code-locator requests contain 160 unrelated lines. Requests are sequential, temperature 0, maximum 768 output tokens, with 8,192 tokens of configured context. Nano ran on KRAFTON llama.cpp Vulkan with MTP enabled. The other checkpoints used their LM Studio load settings. LM Studio reported MTP off and no external drafter for all six, and four slots for the two Qwen models versus one for the others. Only one benchmark request was sent at a time. Comparisons are between deployed profiles.

| Checkpoint | Locator /10 | Tool /10 | Quote /10 | Total /30 | Median request, s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mellum 2.1 Thinking MTP i1 Q5_K_M | 10 | 10 | 3 | 23 | 2.588 |
| Raon Nano Q4_K_M MTP | 10 | 10 | 2 | 22 | 2.048 |
| LFM-3 Coder Claude Distill Q4_K_M | 3 | 10 | 6 | 19 | 1.020 |
| Spark X2.6 Paretrix Fidelity | 8 | 10 | 1 | 19 | 3.458 |
| Qwen2.5-Coder 3B Instruct Q8_0 | 7 | 0 | 3 | 10 | 0.321 |
| Qwen2.5-Coder 7B Instruct Q8_0 | 2 | 0 | 5 | 7 | 0.580 |
| Nanbeige4 Thinking distill Q4_K_M | 5 | 0 | 0 | 5 | 5.603 |

The faster median for an inaccurate model includes fast failures. Among successful code locator requests, Nano had a 1.766 s median and Mellum 2.712 s. Successful tool calls had medians of 0.368 s and 1.260 s respectively. No HTTP errors occurred in the 210 requests. Length stops and exact mismatches are scored separately from confirmed loops.

## Executed Python repairs

Six checkpoints each generated six small single-function repairs. Each candidate function was checked on three fixed inputs in a restricted Python evaluator, with a memory and execution-time cap. Strict mode accepts a sole Python function, including an enclosing code fence and valid docstrings. A second pass allows deterministic extraction of one Python fence from surrounding prose. The latency column is the median among successful repairs after that extraction step. Nanbeige was excluded from this follow-up after its score in the initial screen.

| Checkpoint | Strict /6 | With one-fence extraction /6 | Median successful repair, s |
| --- | ---: | ---: | ---: |
| LFM-3 Coder | 5 | 6 | 0.285 |
| Raon Nano | 5 | 5 | 0.581 |
| Mellum Thinking | 5 | 5 | 2.125 |
| Spark Paretrix | 4 | 4 | 2.409 |
| Qwen2.5-Coder 3B | 1 | 6 | 1.046 |
| Qwen2.5-Coder 7B | 0 | 4 | 0.901 |

## Selection from this workload

1. **Raon Nano for read-only code localization and tool calls.** It had the highest accuracy for these two roles, tied with Mellum, and shorter median successful calls for both.
2. **LFM-3 Coder for fixed, small Python repairs with tests.** The 6/6 score includes one response that needed fence extraction. It can also propose quote candidates for source validation. At 6/10 on exact quotes, independent validation is required.
3. **Mellum Thinking as an optional backup reader.** It led the equal-weight 30-request count by one successful quote and was slower at the two exploration roles on this profile. Its MTP setting was off.

The Qwen 3B results support a code-only fallback with fence extraction when structured tool calls are unnecessary. The suite tests individual tool payloads, not complete tool-driven sessions. These results do not measure project-wide repairs, Romanian legal reasoning, or external API token savings. No production configurations were changed.
