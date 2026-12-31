# Evaluation

[日本語](../docs/ja/evaluation/README.md) · [Documentation](../docs/README.md)

Assess mechanical consistency and the substance of generated artifacts separately.

## Structural quality

`trace_quality.py` checks reply targets and references to feedback, issues and evidence in a saved trace, along with required fields in the Decision Record. It makes no further model calls.

```bash
uv run --locked python -m evaluation.trace_quality trace.json
```

## Semantic quality

`semantic_rubric.py` validates and aggregates scorecards completed by people. It cannot determine whether a recommendation is correct. Compare eight dimensions on a 1–5 scale.

| Dimension | What to look for |
| :--- | :--- |
| `framing_clarity` | Are the decision, scope and desired outcome clear? |
| `issue_mece` | Are there material omissions or overlapping issues? |
| `evidence_quality` | Does the evidence support the claims? Are gaps explicit? |
| `option_distinctness` | Are the options materially different and compared on the same criteria? |
| `counterargument_strength` | Does the record address strong objections, failure conditions and dissent? |
| `recommendation_traceability` | Can the reader trace the recommendation back to criteria, evidence and objections? |
| `actionability` | Are responsibilities, timing and conditions for stopping or reconsidering workable? |
| `uncertainty_calibration` | Does the record acknowledge uncertainty and risk without overstating confidence? |

Select a case from [`cases.json`](cases.json) and use [`semantic-scorecard.schema.json`](semantic-scorecard.schema.json). For each score, cite a specific passage in `notes`. Having at least two people score the same trace independently can reduce subjective bias in comparisons before and after prompt or model changes.

```bash
uv run --locked python -m evaluation.semantic_rubric scorecard-a.json scorecard-b.json
```

Generating traces through the live OpenAI API costs money and sends data externally. CI excludes these runs. Fix and record the model ID, profile, reasoning effort, search settings and run date for each comparison.

## Comparative study design

The study will examine when research, challenge and human intervention help answer the [research question](../specs/PROJECT_SPEC.md#research-question-and-sequence). The [18 live trials](../docs/reports/fixed-information-v1.md) show where the standard workflow exhausted its budget. The report also covers two earlier interruptions.

The [fixed-information baseline protocol v1](baseline-protocol.md) defines D1 conditions. The [materials](baseline-materials.json) contain the original input hashes and shared fictional documents. The design covers three cases, two approaches and three repetitions per pairing. All 18 trials ran. Only the single-pass approach produced records, and independent human scoring remains pending. The initial study compares whole configurations under common resource ceilings. Actual consumption can differ, so this cannot isolate the effect of dividing work at equal cost.

1. Select existing fictional cases and record inputs, criteria, requested output fields, model conditions, repetitions, stopping rules and budget in advance. Distinguish conditions tuned after seeing cases from later holdout cases.
2. First compare one agent with the current workflow using the same information. The comparison runner sends the same fixed sources to both approaches to exclude differences in web search.
3. Score structure and substance separately. Even if IDs match, people must verify whether evidence supports a claim and whether a reply addresses an objection. Longer answers, more turns or more roles alone do not establish improvement.
4. Use the eight existing dimensions. Mask approach names where feasible and have the same reviewers apply the same standards. Cite concrete passages for scores. Retain disagreements, failures and incomplete runs.
5. Report total tokens, external calls, processing time and human review effort. Separate comparisons at similar budgets from quality and cost comparisons across current profiles. Budget differences prevent attributing the entire effect to architecture.
6. After the baseline, vary challenge, extra human constraints and additional web information one at a time. Fix both the content and timing of human interventions. Specify any workflow changes before implementation.

Report inconclusive differences and improvements too small to justify additional cost. These fixed cases cannot establish real business outcomes after adoption or the correctness of consequential decisions. The [handoff](../docs/PROJECT_HANDOFF.md#research-sequence-and-completion-criteria) tracks the results and remaining scoring work.

## Run the fixed comparison

Read the [protocol](baseline-protocol.md) first. From a clean checkout, run `uv run --locked python -m evaluation.run_baseline` to verify the original questions, source bundle and plan offline. Add `--live` only to authorize 18 paid trials with `OPENAI_API_KEY`. This sends fictional cases, fixed source text, prompts and intermediate outputs to the OpenAI API. Web search and SDK retries are off. The standard graph still runs the expert panel in parallel. The evaluation accepts both checkpoints without edits.

Each batch gets a new `tmp/baseline-*/` directory. Keep it local. The manifest links pseudonymous reviewer files and effort records to the shuffled packets in `review/`. Share only that subdirectory with authorized reviewers. Keep missing records unscored. Inspect `audit/` for the unfiltered citations, graph history and usage. If reported usage is missing or the API rejects a setting, the batch stops. Never splice a second run into the first. The summary separates document IDs, exact criterion names and unresolved research from factual support and human ratings.

To summarize one saved batch offline, replace `BATCH` with its directory name and run `uv run --locked python -m evaluation.summarize_baseline tmp/BATCH`. The summary checks the order and source hashes and counts missing trials separately. A partial usage subtotal covers only calls that reported usage. The [December 28 results](../docs/reports/fixed-information-v1.md) cover the full schedule and two earlier interruptions.

## One-round comparison (v2)

The [results for both batches](../docs/reports/fixed-information-v2.md) include every trial and a separate check of the revised editor instructions.

Run `uv run --locked python -m evaluation.run_baseline --focused` from a clean checkout to check the plan offline. Adding `--live --max-usd AMOUNT` sends the same public fictional cases as v1 to the API. Choose a positive dollar amount for this batch. The estimate cannot enforce a provider-side spending limit.

Can the Quick workflow finish a traceable record within the original allowance? Keep the [v1 cases, order, three repetitions, model, checks and scoring rules](baseline-protocol.md). Compare a fresh single pass with `deliberation-focused` (two reviewers, one round). Keep the challenge, required replies and both unedited checkpoints. Pass compact JSON to the agents. Omit a category list only if its entries match the structured feedback exactly. Keep the full trace. Give each role the original materials and preserve objections, unresolved questions and missing reviews. Do not rerun resolved issues by starting another round.

Reserve one call and the editor's 4,800 output tokens before admitting intermediate work. This check cannot predict the next input size or how long a request will take. Count a reserve stop, an overrun, a fallback or a failed structural check as a failure to complete. Before each paid trial, allow for all 200,000 tokens at the output rate. Stop the batch if that estimate would exceed the remaining target or usage or cost is unknown. Record the target and profile in the manifest. A trial in progress can exceed the allowance.

Report all 18 slots, including failures. Compare the nine panel trials with the [v1 standard panel](../docs/reports/fixed-information-v1.md) on complete records, median token use and estimated cost. More completions and lower median token use and total panel cost count as an operational improvement. Report the number of complete pairs available for independent scoring. These are development cases. The profile and prompts change together, so the comparison cannot isolate a cause or establish decision quality. The application still defaults to Standard. Use revision `cba4180` to reproduce the original v1 prompts.

### Does lower verbosity prevent truncated records?

The first two medium-verbosity panel runs reached the output limits for the editor and the analyst respectively. Keep that batch intact. As a follow-up run `uv run --locked python -m evaluation.run_baseline --focused --verbosity low`. Add `--live --max-usd AMOUNT` only to start a new paid batch. The single pass and all panel roles use low verbosity. Keep reasoning at low in both batches and hold the prompts, cases, output limits, checks and schedule fixed. Report each batch separately. Compare completion, output-limit hits, median token use and estimated cost. Concurrent requests can affect elapsed times. A shorter answer may omit needed information, so the same record and trace checks still apply. This follow-up uses the same development cases.

### Isolate the final editor

A service case in both one-round batches included a reference to the original question in the field reserved for evidence IDs. Test the editor separately. Keep the 18 original panel outcomes, including all incomplete ones. For each panel attempt that reached the editor, reconstruct its input from the local audit and check the original message digest against the last call. Stop on a mismatch. Use the same brief, evidence, options, reviews, challenge, synthesis, human instructions, model settings and 4,800-token cap. Change only the editor instructions to list usable IDs, separate assumptions from cited evidence and avoid repeating text across fields.

Generate one new record per eligible attempt. Apply the original checks to the raw references and normalized record. Count a missing, truncated or fallback editor response as unsuccessful. Measure common record checks separately from earlier failures in the trace. Compare newly passing and newly failing cases, output usage and the cost of the additional calls. Keep the two verbosity settings separate. This follow-up cannot repair a missing analyst response or replace an end-to-end result.

## How much more does the panel use?

Append `--paired` to `uv run --locked python -m evaluation.summarize_baseline tmp/BATCH`. The report matches the same case and repeat within a validated batch. It subtracts the single pass from the panel for tokens, seconds and estimated USD. Both outcomes remain visible, including failures. Missing usage or cost leaves that difference null. An unmatched attempt contributes only to the unpaired count.

In the [36 published trials](../docs/reports/fixed-information-v2.md), Quick used more tokens in all 18 pairs. The median difference was 70,520 tokens at medium verbosity and 69,313 at low verbosity (nine pairs each). These are medians of individual differences, including incomplete attempts. The published table supports token differences only. A quality comparison still requires scoring the decisions.
