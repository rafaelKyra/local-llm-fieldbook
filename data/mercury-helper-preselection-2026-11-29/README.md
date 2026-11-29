# Mercury-run local helper screening

Mercury ran the benchmark on 29 November 2026 through LM Studio on an RTX 3090. The scores apply to the local checkpoints listed in the CSVs. Mercury orchestrated the tests.

Run `python3 reproduce.py` to recompute the ranking from all six CSVs. The first battery contains eight rows, with six scored. The five separate Qwen files add five scored rows. We publish the measured columns and omit response text and raw runtime error messages. The original inference harness is included as `local_bench.py`. The script needs a running LM Studio API and the selected models for a new inference run.

The original composite weights are 35% coding locator, 25% Romanian field extraction, 25% estimated decode speed, and 15% inverse repetition. Speed and repetition are min–max normalized across the scored rows. Missing legal scores contribute zero. A failed or unmeasured row stays in the dataset without a rank. Full-precision recomputation preserves the original order with small differences in rounded scores.

The coding check accepts a file and symbol mentioned anywhere in the returned text. The legal check uses one synthetic clause and field-level substring matching. The decode rate compares the timings of two separate requests. The patch probe records answer length, with no executable correctness score. The results are intended for shortlist selection.

See the [subsequent exact-response and executable repair benchmark](../../docs/2026-11-29-local-helper-shortlist-rtx3090.md) for the follow-up test.
