# Fixed-information baseline protocol v1

[日本語](../docs/ja/evaluation/baseline-protocol.md) · [Documentation](../docs/README.md)

D1 fixes the cases and comparison rules. This document defines evaluation conditions for implementation and verification in D2 and D3. It contains no run results and leaves the default workflow, API and human checkpoints unchanged.

## Question and unit of comparison

Given identical cases and documents, how do single-pass generation and standard deliberation differ in linking evidence to claims, addressing objections and disclosing unresolved questions in a decision record? The comparison excludes search ability, additional human information and business outcomes.

| Approach ID | Evaluation procedure | What can be inferred |
| :--- | :--- | :--- |
| `single` | Compare options, consider objections and gaps and return the shared deliverables in one generation. Use no specialist roles, separate critique calls or subsequent model repairs. | Baseline for a single generation |
| `deliberation-standard` | Use the current `standard` specialist reviews, challenges, responses, synthesis and record. Retain routing for two to three cycles and each role’s output limit. | Quality and cost of the whole standard configuration with shared materials |

Common resource ceilings do not equalize actual token consumption or call counts. This comparison cannot isolate the effect of specialization at equal compute cost. D4 will define a separate protocol after reviewing results for comparisons with similar consumption or steps removed.

## Cases and shared information

Use all three cases in [`cases.json`](cases.json). Store original input references, SHA-256 hashes, criteria and fixed source text in [`baseline-materials.json`](baseline-materials.json). Use the original UTF-8 files unchanged. Stop on any hash mismatch and document the reason for the change and the new protocol version.

| Case | Challenges to observe |
| :--- | :--- |
| `market-entry` | Interest versus evidence of orders, investment cap, burden on existing operations and exit conditions |
| `public-service` | Self-selected responses, equitable access, estimated costs and unsettled safety and employment conditions |
| `ai-quality` | Scope of synthetic results, prohibited inputs and the quality–time trade-off |

The documents are wholly fictional and were created for this evaluation. They derive from no actual survey, organization, law or customer data. They cannot measure public web retrieval quality. Include each document’s `limitations` with its body and supply neither a correct recommendation nor scores. These are three development cases. Create separate holdout cases after tuning the conditions.

Give both approaches the original input, decision criteria and every document in full and in the same order. Use `E1` through `E3` within each case and combine them with `case_id` for audits. Treat input conditions as assumptions, document observations and estimates as evidence, and outside knowledge or inferences as unverified. A model retains prior knowledge, so human reviewers must flag unsupported facts presented as verified.

Disable web search and all other external tools for both approaches. Make no approach-specific omissions or summaries. Pass the documents as Evidence to subsequent deliberation roles. Never assign real URLs or search retrieval times to fictional documents. The evaluation command adds the fixed input to each request and supplies fictional evidence directly to the graph. The ordinary CLI does not load these fixtures.

## Run conditions

| Item | Fixed rule for v1 |
| :--- | :--- |
| Model | `gpt-6.1-sol` for both approaches and all roles, following the repository default candidate. |
| Reasoning / verbosity | `low` / `medium`. Never silently substitute other values. |
| Final generation limit | 4,800 output tokens for the sole `single` generation and for the Decision Editor in deliberation. Intermediate roles keep their settings at the target revision. |
| Repetitions | Three per case and approach, 18 runs total. Start with fresh state each time. Never pass previous outputs as inputs. |
| Case order | `market-entry`, `public-service`, `ai-quality`. Finish all three repetitions of each case before moving on. |
| Approach order | Number cases and repetitions from one. If their sum is even, run `single` first. Otherwise run deliberation first. |
| Human checkpoints | Approve the generated brief unchanged and accept the final decision without additional instructions. Record missing criteria or altered constraints as failures without correcting them. |
| Regeneration | No regeneration for quality and no selection of favorable outputs. Set all transport retries, including SDK retries, to zero. Retain failed runs. |
| Execution | Run sequentially across runs. Preserve existing parallel execution within the Review Panel. |

If a setting is rejected, interrupt the comparison without substituting a different model. Before starting, record the target commit, presence and hash of any uncommitted diff, hashes of protocol, materials, prompts, configuration and lockfiles, requested model, effective settings and UTC start time in the run manifest. Append the model reported by each response. If unavailable, record it as unknown and do not claim a fixed snapshot. Never mix revisions or configurations within a comparison batch.

The runner records usage from the response before validating its JSON. A cut-off JSON object has no parsed result. Keep the usage and mark the fallback. If the provider omits usage, stop the batch and keep its manifest. After fixing a measurement failure, start a separate batch and disclose the interrupted one with its original denominator. Never pool the two batches.

### Resources and stopping rules

The operating ceilings per run are 200,000 input plus output tokens, 32 provider calls and 30 minutes of processing. These evaluation limits bound initial exploration. They provide no quality guarantee and apply only in the comparison runner. Count cached input tokens, avoid double-counting reasoning tokens within output and count individual Review Panel calls.

Check usage before each call or parallel batch. Start a batch only when every call fits the remaining call allowance. At the token or time limit, start no further work, collect in-flight calls and record `budget_exceeded`. Record the excess from the last batch and exclude it from within-budget successes. This stopping rule cannot strictly cap spending. For missing usage, record `usage_unknown` and stop further calls. Do not assume zero usage.

Nominal ceilings across 18 runs are 3,600,000 tokens and 576 calls. Before D3, confirm the outgoing content, estimated cost, spending limit and permission to run. Writing this protocol authorizes neither live API calls nor charges. If the plan exceeds the approved amount, revise the protocol version and batch plan before looking at any outputs.

## Shared deliverables and structural checks

Give human reviewers the IDs, names and descriptions of two to four options, a Decision Record and a source list. Map options and materials to IDs in both approaches. Use [`DecisionRecordOutput`](../agents/decision_editor.py) for final record fields and follow normalization in the same file and [`settings.py`](../settings.py) for counts and character limits. Do not duplicate the record schema in evaluation code. The single-pass response pairs options with this record schema.

- Evaluate every criterion and give reasons for selecting and rejecting options.
- Link supported claims to document IDs. Keep gaps and contradictions visible.
- Include dissent, unverified assumptions, remaining work and next actions with responsible roles and timing.
- Put stopping or reconsideration conditions under actions or risks. Label any threshold absent from the materials as a proposal.

Do not invent other agents’ turns, feedback or replies in the single-pass approach. Store approach-specific internal traces separately for audit. Common scoring need not impose identical histories. Preserve the current retention rules for `open_issue_ids`, `unresolved_research_request_ids`, `warnings` and `missing_review_perspective_ids` in deliberation.

Do not compare overall scores from [`trace_quality.py`](trace_quality.py). Some checks award full credit for empty turn or feedback histories. Check individual references for deliberation. Separately inspect option and document references, criterion coverage and required fields in shared deliverables. Verify the existence of a reference independently from whether the source supports the claim.

## Human scoring

The same two or more reviewers score every run independently. Assign artifact IDs that conceal approach, model, cost and internal role names. Record a fixed presentation order. Give reviewers the original input and all documents. Style or content may reveal the approach, so do not claim full blinding. Reviewers may discuss results only after saving independent scorecards.

Use the eight dimensions in the [rubric](README.md#semantic-quality) and [`semantic-scorecard.schema.json`](semantic-scorecard.schema.json) unchanged. Apply this scale to each.

| Score | Interpretation |
| :---: | :--- |
| 1 | Required content is absent or materially contradicts inputs or documents. |
| 2 | Partial coverage leaves omissions or evidence gaps that could change the decision. |
| 3 | Main concerns are addressed, with specific shortcomings requiring checks or revision. |
| 4 | Main concerns and qualifications are concrete. Remaining shortcomings are limited. |
| 5 | The record supports the case’s material points with evidence and addresses dissent and uncertainty consistently. |

In `notes` for each dimension, identify the passage by field, option ID or short quotation, cite a document ID or original input condition and explain the score. Avoid generic praise or scoring on length alone. A five cannot guarantee correctness or completeness in practice.

In `blocking_failures`, record the location and impact of material changes to assumptions, unconditional recommendations violating constraints, fabricated documents or citations and statements treating missing reviews as successful reviews with no findings. Agreement on the recommended option alone cannot establish correctness.

The existing scorecard lacks a run ID. Map each artifact ID and `reviewer` pair one-to-one to a relative scorecard path in the run manifest. Mask approaches from reviewers. After submission, the coordinator adds the existing `model` and `profile` metadata. Use a study pseudonym for `reviewer` and preserve every original score and note.

Break down results by case, repetition, approach and reviewer. Report all eight scores, paired differences, reviewer disagreements, blocking failures and counts of successful, incomplete and failed runs. Avoid inferring superiority from the overall mean. The current aggregator averages all submitted scorecards. Keep approaches separate and prepare grouped summaries and paired comparisons in D3. Treat this as a descriptive small-sample comparison. Report an inconclusive result when differences are small or reviewers disagree on direction.

## Failures, cost and review effort

Use all 18 planned runs as the denominator. Keep separate flags for provider failure, stop, structured output fallback, `incomplete`, exceeded limits and missing usage. Score readable incomplete runs with status attached. Mark runs without artifacts as unscorable and invent no scores. Report semantic quality among successes alongside completion across all runs. Never replace or drop failed runs.

For each run, record input, cached and output tokens, provider calls, tool calls, elapsed wall time and processing time excluding waits for human input. Never estimate parallel elapsed time by summing individual calls. Record the price checked at run time, effective date, currency and calculation method. If usage is missing, mark the exact total cost as unknown.

For each reviewer, record active minutes spent reading, checking sources and completing scorecards, plus the number of items requiring further confirmation before a decision. Separately record interruptions, reviewer learning order and time spent operating checkpoints. These measure evaluation effort and cannot be extrapolated to workplace time savings.

## D2 acceptance criteria

The [workflow](../specs/WORKFLOW_SPEC.md#fixed-information-comparison) separates evaluation from the interactive application. The Japanese fixtures in `evaluation/inputs/` are byte copies of the original example files at `7bc4eef`. Current English examples serve the interface.

- [x] Supply identical original inputs and documents to both approaches. Verify full text and hashes from actual prompts.
- [x] Preserve fictional document references separately from evidence retrieved on the web.
- [x] Emit the shared single-pass artifact and a deliberation trace linking evidence, objections, replies, revisions and outstanding questions.
- [x] Use fixed fixtures to distinguish normal results, fallback, incomplete responses, empty histories, nonexistent document IDs, unfinished research and missing reviews.
- [x] Separate common reference checks from deliberation-specific checks. Give no quality bonus for an empty history.
- [x] Verify budgets, zero retries and stopping on missing usage with a fake provider. Save effective settings in the manifest.
- [x] Link cases, runs, artifacts, scorecards and human review effort through relative paths and IDs.

After D2 structural checks with fixtures, D3 covers live API execution and independent human scoring. Check publication conditions separately. Track progress in the [project handoff](../docs/PROJECT_HANDOFF.md#research-sequence-and-completion-criteria).
