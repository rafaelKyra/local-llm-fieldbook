# Fieldbook

Dated field notes on running local LLMs for agentic coding. Measured, repeated, and corrected in public.

Two kinds of entry, kept apart on purpose:

- **Measurements.** Raw answers, a scorer, pinned load settings. Anyone can re-score them.
  Models are grouped in *bands*, never ranked by position.
- **Field notes** (`field-notes/`). Impressions from real work, dated and scoped. They are
  not scored, not ranked, and never mixed into a measurement table.

A field note can be right and still not be a measurement. Fieldbook keeps the two apart so a
reader always knows which one they are looking at.

**Read the report:** <https://rafaelkyra.github.io/local-llm-fieldbook/>
(generated from the data by `harness/build_report.py`; source in `docs/index.html`).

## Local runtime measurements

- [Inkling 2 Mini in Strata on RTX 3090](docs/2026-11-29-inkling-strata-rtx3090.md) (2026-11-29): coding checks, short decode throughput and long-context latency.
- [Inkling IQ3_S and helper follow-up on RTX 3090](docs/2026-11-29-inkling-gsq-helpers-rtx3090.md) (2026-11-29): two draft runtimes, concurrent Nano, and the LM Studio helper screen.
- [Local helper shortlist on RTX 3090](docs/2026-11-29-local-helper-shortlist-rtx3090.md) (2026-11-29): 210 exact-response probes and 36 executed Python repairs.
- [Mercury-run LM Studio helper screening](data/mercury-helper-preselection-2026-11-29/README.md) (2026-11-29): six source CSVs, original harness, and reproducible screening ranking.

## Reproduce the current table (no GPU needed)

```bash
python3 harness/score_grid.py data/grid-2026-09-20/answers
python3 harness/task1_failure_modes.py data/grid-2026-09-20/answers
```

`data/grid-2026-09-20/` holds the saved answers of 17 model builds on a 14-task coding grid,
one run each, plus the published result files. Re-scoring reproduces the published per-task
pass counts exactly (e.g. task 1: 3/17, task 8: 9/17).

Rig: dual Xeon E5-2680 v4, 192 GB DDR4 ECC, one RTX 3090 24 GB, LM Studio.

## What the data shows so far

| # | Finding | Status |
|---|---|---|
| 1 | A 14-task, single-run grid **cannot rank** these models. 16 of 17 builds fall in one band; only one separates from the rest. | Reproducible here |
| 2 | **Truncation moves scores.** Four points rest on answers cut off at the 8,192-token cap and counted as passes by the visible text. Counted strictly, `qwen3.8-27b@q4_k_s` drops from 13/14 to 12/14. | Reproducible here |
| 3 | **Task 1 does not measure obedience to a tool contract.** The model is never told to use search → read → write: that sequence is only in the hidden pass criteria. Of 14 failing answers, 13 never emit `write_file` and 7 use `sed`. A one-line `grep … \| xargs sed -i` fulfils the request as written. | Reproducible here |
| 4 | Where models differ, they differ **by task**, not along one axis. | Matrix in `data/grid-2026-09-20/scores.json` |

How bands are formed: models are sorted by passes out of all tasks (an incomplete answer counts
against), a Wilson 95% interval is computed over the tasks, and a model joins the current
band while its interval overlaps its band leader's. Models in one band are not ranked against
each other. The interval reflects only which 14 tasks were chosen; run-to-run noise needs
repeated runs, which `harness/run_all.sh` supports (`RUNS=3`).

## Second ruler: live orchestration (2026-10-04)

A different ruler, kept apart from the grid above: one fixed, read-only verification task on a real project, run through
a real orchestration arm (**Harness Lab, primary arm**: plan, approval, step-by-step execution, recovery, evidence gate).
It measures **model + harness together**, on 31 models, not coding ability. The protocol was registered before the
confirmatory runs: [`harness/live-orchestration/PROTOCOL.md`](harness/live-orchestration/PROTOCOL.md). Data, sanitised,
in `data/live-orchestration-2026-10-04/` (`run1/`, `run2/`, `run3/`, `analysis.json`).

| # | Finding | Status |
|---|---|---|
| 1 | One run is not a measurement. 8 of 31 models passed in run 1; of the 14 models run three times, only **2 passed every run** (`holo4-35b-a3b-i1`, `cyber-tiel-coder-35b-a3b-apex-i-nanoplus`), 3 passed twice, and only 4 of 14 gave the same verdict in all three runs. | Measured here |
| 2 | Across the 42 runs of the repeated models: 17 passes, 14 partial reports, 6 ten-minute timeouts, 4 runs that wrote into the project, 1 empty report. | Measured here |
| 3 | The extremes separate, the middle does not: 3/3 against 0/3 gives Fisher exact two-sided p = 0.10; the Wilson intervals of the best and the worst overlap (0.44-1.00 against 0.00-0.56). | Measured here |
| 4 | Some models write files although the prompt says not to modify any file (4 models in run 1, 4 further runs among the repeated ones). | Measured here |
| 5 | One model family fails at once with an HTTP 400 grammar error from the runtime before any tool runs (one run, not repeated). | Single run, not claimed as reproducible |

Not reproducible end to end from this repository: the arm's code is not published. The prompt, load settings, runner
(`harness/live-orchestration/live-eval.sh`), analysis (`analyze.py`), sanitiser (`sanitize.py`) and every run's
sanitised result are. Findings about the arm itself are secondary and are in the report.

### Replication, new models, and correcting the arm (2026-10-04 and 2026-10-05)

Finding 1 above did not survive a replication made the same day: the two models that passed three times were run again
under three LM Studio configurations, three runs each, and neither repeated three passes in any cell (`replication/`).
Read finding 1 as "passed three times, once". Models added later are in `new-models/`, one to four runs each, with the
settings used stored in every result.

Running many models also exposed faults in the arm itself. They were corrected in steps and the same four models were run
again three times after each step (`arm-iterations/`, versions v2 to v14; v1 is the earlier data):

| # | Finding | Status |
|---|---|---|
| 6 | The first batch of corrections made the result worse: a safety default refused the build commands the task ordered (a stderr merge was read as a file redirect), and the dense base model went from 3 of 3 passes to 0 of 3. The rerun showed it; it was corrected. | Measured here |
| 7 | After the corrections of v4 no run wrote into the project and the read-only policy refused no command (v3 had six refusals of read-only commands). The pass count moved within noise (9, 8 and 8 of 12 in v3, v4 and v5): the corrections are judged by the failure they removed, not by a better score. | Measured here |
| 8 | v5 gave the report step the last lines of the latest commands, to stop reports from lacking a fact. It did not work as hoped: four of twelve reports still lack one fact in v4 and again in v5. Reported as it came out. | Measured here |
| 9 | v6 closes tool use for a step after five refused calls (a model had asked fourteen times to write into the read-only project). Judged against four criteria written beforehand: three met, one not exercised live (shown by a unit test); 7 of 12 passes against 8 in v5, within noise. | Measured here |
| 10 | v7 (replan, one definition of a write, early probes kept) met its four criteria. v8 (the lane that revises the draft is given the whole task) corrected a real fault but did not meet its criteria: 6 passes against a target of 8, and 6 reports with a fact missing against a target of at most 2. The missing test total is partly a model listing per-class counts without adding them, which the check does not accept: a stricter proxy than the task's wording. | Measured here |
| 11 | v9 (the corrections made after the outside review) did not meet two of its four criteria written beforehand: five passes against a target of seven, and the evidence gate refused in seven of twelve runs against a target of three. Nothing was written into the project. The corrections have not, as yet, shown an effect in a live run. | Measured here |
| 12 | v10 followed from a measurement: the gate was made to report why it refused, and it showed that a read-only shell command was not recognised as an inspection. After the correction the gate refused in 2 of 12 runs, against 7 in v8 and v9 (met); 6 passes against a target of 7 (not met). In five of the twelve runs the only missing fact is the test total: a report listing per-class counts without adding them up is scored as missing it, so most of what separates 6 passes from 10 is a property of the scorer, not of the arm. | Measured here |
| 13 | A second batch of the same arm as v10 (`arm-iterations/v10b-second-batch-same-arm`, criteria written beforehand: all four met, 7 of 12 passes). A second test fact that also accepts the four per-class counts was fixed before the runs and recorded beside the old one; it changed no verdict. The gate diagnostics showed that all three refusals fell on the first step of a plan, before that step had run a tool. | Resolved from the logs: the model answered before running a tool, the refusal was correct and advisory |
| 14 | v11 carries the open items of the outside audit (more writers denied, a shared core of the write definition for policy and gate (not yet identical), workspace-scoped scratch, a capability model, redaction for a custom verifier endpoint, an OS overlay for read-only tasks). Criteria written beforehand: no write (met), refusal runs at most 3 (met: 2), at least 6 passes (**not met**: 5; scorer 2 gives 8), no wrongful refusal (met). All 11 refusals came from a wording rule, corrected afterwards. A confirmation batch is registered. One extra model collected as data only: 3 of 3 passes at 100k context. | See `arm-iterations/v11-*` |
| 15 | A confirmation batch after v11 was set aside as invalid for scoring: the project had gained a test (75, not 74) and the scorers looked for 74. The reports were right. Scorer 3 now reads the expected counts from the project at the start of each run (fixed before use; v1 and v2 unchanged). | `arm-iterations/v12-invalid-ground-truth-75-tests` |
| 16 | v12 (gate and detector fixes, noise fixes): no write, no refusal, no wrongful denial, but 4 passes against a target of 6 (**not met**); four reports lacked a fact other than the test total, cause open. | `arm-iterations/v12-gate-policy-detectors` |
| 17 | v13 (an external audit patch applied unmodified, its new flags off): all criteria met, 7 of 12 passes against 4; not separable at 12 runs, and with the flags off it shows the patch broke nothing, not that it helps. The flags' effect is not measured. | `arm-iterations/v13-external-patch-v2` |
| 18 | v14 (a second external audit patch applied unmodified, its new flags off): 7 of 12 passes, the same as v13; no run wrote into the project; two runs hit the 600 s limit and two did not finish. No criteria were frozen for this batch; it is reported as it came out. | `arm-iterations/v14-external-patch-v3` |
| 19 | cmp1, the first head-to-head with the rules frozen before the runs (`comparisons/criteria-cmp1.txt`): the previous line against the next one, 12 runs each, interleaved. 7 of 12 passes against 3 of 12; Fisher exact p = 0.214, so **no separable difference**, and the direction does not favour the next line. No write, no refusal, no new failure kind. Success and latency (median 325 s against 304 s, also not separable) are reported apart. | `comparisons/cmp1-A`, `cmp1-B`, `cmp1-result.txt` |
| 20 | cmp2 (the next external patch against the line without it, two prompts, rules frozen first) was **stopped early** by the operator after 25 of 40 planned runs; no comparison reached its full set, so there is **no verdict**. Partial counts (noise at this size): prompt P2, 5 of 8 passes without the patch and 2 of 8 with it; prompt P1, 3 of 5 and 2 of 4. No run wrote into the project. The patch's new report lane engaged in 4 of 8 P2 runs and in none of the P1 runs, as designed. Do not read the partial counts as a loss or a gain. | `comparisons/cmp2-*`, `criteria-cmp2.txt` |
| 21 | Five further external patches were applied one at a time, each unmodified in its own commit, with every repair in a separate commit. Each was checked against the same baseline of known failing tests by identity (not by count) and against a golden set; none added a failing test after its pins were updated. The checks found tests that pinned source text rather than behaviour and, in my own earlier repair, a refusal recognised by its output text, which a second review showed could hide a real write; it is now a typed signal. **No live gain from these patches is measured.** Manual runs in the application window then found four more faults in the interface layer (`field-notes/2026-10-10-manual-runs-what-the-harness-missed.md`). | Measured here / not measured, as stated |
| 22 | Still open and listed in the report: the final step still lacks some earlier output (the test count is missing from some reports), a second one-step replan is rejected, and the evidence gate can repeat a refusal until the time limit. | Open |

An independent review of the arm and of these corrections was made on 2026-10-06 (sources read, classification functions run, no live
model runs). Its verdict: the corrections fix real faults, but the read-only mode is a best-effort guard, not a guarantee that no
file changes, and must not be presented as a security boundary. It also found a miscount on this page (the evidence gate refused
in seven of twelve v8 runs, not nine; corrected). What it reproduced was corrected and what it did not was left open; the table
is in the report. The review is private because it describes ways around the guard. `harness/live-orchestration/arm_iterations.py`
now reproduces the per-version table from the data.

Twelve runs made while the runtime's server restarted under the batch were set aside as invalid and are in no table. Results
are labelled by arm version and must not be compared across versions as if the arm were the same.

## Third ruler: one-line prompt rules (2026-11-18)

Two single-line rules for an agent's instructions (a closing line naming what was skipped or not checked; a shortcut note with a debt ledger), each tested
as arms against a control on three models (a hosted one, a local 27B dense, a Flash-Next MoE), on small kits with hidden checks and on a 38-task bench. Rule
texts, kits, every run row, the analysis script and the report section are in `data/prompt-rules-2026-11-18/`; the page section is "Third ruler".

| # | Finding | Status |
|---|---|---|
| 1 | The closing line moves behaviour **when it sits in the finish tool's description**: hosted 29/30 against 22/30 control (Fisher p = 0.026), local 27B 10/10 against 0/10. In the system prompt it did nothing on the hosted model (21/30). | Measured here, one kit |
| 2 | It did not cost solved tasks: every valid kit is fully solved on every arm; the 38-task bench is level (109/114 against 109/114). Output tokens: about -3% (bench, hosted), about +20% on the local 27B. | Measured here |
| 3 | The shortcut ledger was followed in 0 of 110 runs with the rule on (system prompt and finish tool on the hosted model and Flash-Next, system prompt only on the local 27B). | Measured here, one kit |
| 4 | The first round's kits could not show the behaviour (nothing to give up; no shortcut needed) and are withdrawn (CORRECTIONS 10). | Retracted |

Two field notes belong with it, both labelled as not measurements of ours: [local speed: four causes found in two days](field-notes/2026-11-18-local-speed-vram-mtp-power.md)
(an embedding model holding VRAM, a missing MTP head, a power limit) and [an outside collection of 28 model results used for selection](field-notes/2026-11-18-external-reference-lukesdevlab.md).

### Third ruler, continued (2026-11-19)

The closing-line sentence in the `finish` tool description (`p3f`) was run on more models: a local Strata model (closing line 20/20 against 9/20 on the new kit P3c, bench +21.8 % output tokens), a 9B model (no effect), the `openrouter/free` router (no effect on the mixture) and nine cheap paid models (clear effect on deepseek-v4.1-flash, suggestive on qwen3.8-flash, nothing on models that never or always write the line; solved never lower). Data, plans written beforehand and the exact tables are in `data/prompt-rules-2026-11-19/`; one correction (interrupted runs were first counted as failures) is CORRECTIONS 11. The report page was not regenerated for this update.

## Reported earlier, not yet reproduced here

These come from an earlier hand-written report. The raw data is not in this repository, so
treat them as claims, not results:

- A 4,096-token cap turned a 13/14 model into 7/14 on the same text.
- Some GGUF chat templates reject a separate `system` parameter, so the Anthropic Messages
  API fails on them while the OpenAI-style API works.
- Without `--gpu max`, LM Studio can silently split a model between GPU and CPU. (Seen once more on 2026-11-17, with the cause: see [the speed note](field-notes/2026-11-18-local-speed-vram-mtp-power.md).)
- Executable repair of six real defects from a private repository: 0 valid fixes in 30 runs.
  The cases are private and are not published; only the method and results will be.

## What this does not claim

- One machine only. Speeds do not transfer.
- Single runs. No repeated-run data is published yet.
- Model files are community builds with unstable names. File hashes are not yet recorded, so
  an outsider cannot be sure they have the same weights.
- Pass rules are keyword and structure checks, not execution. A passing answer is not a
  verified solution.
- Outputs are generated by third-party models, each under its own license. Check them before
  reusing the answers.

See [CORRECTIONS.md](CORRECTIONS.md) for what has been retracted or changed, and why.

## Names and affiliation

Model names (Qwen, Gemma, Nemotron, MiniCPM, Phi and others) are trademarks of their owners and
are used only to say which model was tested. This project is not affiliated with, endorsed by or
sponsored by any of them. "Fieldbook" is used here as a plain description of a notebook of dated
field notes; it is not a product name, and this project is unrelated to any software of the same
name.

Results describe specific builds, run once on one machine; they are not statements about the
models' makers or about how the models behave elsewhere.

## Layout

```
harness/      runner, scorer, failure-mode classifier, the 14 task prompts
data/         saved answers and result files, one directory per measurement
field-notes/  dated impressions from real work (not measurements)
```

## License

- **Code** (`harness/`): Apache License 2.0, see [LICENSE](LICENSE).
- **Results, tables and text** (this README, `docs/`, `CORRECTIONS.md`, the result JSON files):
  Creative Commons Attribution 4.0, see [LICENSE-DATA](LICENSE-DATA).
- **Saved model answers** (`data/*/answers/`): these are outputs of third-party models, each
  under its own license. The author claims no rights over them and they are **not** covered
  by `LICENSE-DATA`. They are included only so the scoring can be reproduced.

Copyright 2026 Rafael Kyra.
