# Can both approaches finish a decision record?

[日本語](../ja/reports/fixed-information-v1.md) · [Evaluation](../../evaluation/README.md) · [Protocol v1](../../evaluation/baseline-protocol.md)

On December 28, 2026 (Japan time), the first market-entry case exposed a limit on the comparison. In the second batch, one generation produced a record in 57.4 seconds. Standard deliberation used 201,944 tokens over 522.8 seconds and stopped before producing a record. We have no pair to score for the quality of the recommendations.

The [market-entry case](../../evaluation/inputs/theme_01_market_entry.txt) asks which market to enter with a first-year investment limit of ¥80 million and at most eight dedicated staff. Both approaches received the same Japanese question, six criteria and three fictional documents, including their limitations. The question is whether the interest described in the documents justifies acting on a proposal. A valid document ID alone cannot answer that question.

## Planned comparison

Each batch had 18 slots, covering three cases, two approaches and three repetitions. We disabled web search, retries and human edits. The model request used `gpt-6.1-sol` with low reasoning effort and medium verbosity. Every response with usage reported the requested model name. That name does not identify an immutable snapshot.

Both approaches had a ceiling of 200,000 input plus output tokens, 32 calls and 30 minutes per trial. We checked the budget before starting more work and counted calls already in flight. This allows an overrun on the last step. The times below measure elapsed processing time, including parallel work, with no wait for a person. Tool calls were zero. Each table covers one batch. The same three slots ran in each. In each batch, the other three market-entry slots, all six public-service slots and all six AI-quality slots were unattempted.

## Second batch at `bb106fc`

| Approach and repeat | Calls with usage / attempted | Input | Cached within input | Output | Total tokens | Seconds | Est. USD | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Single 1 | 1/1 | 1,876 | 1,873 | 3,605 | 5,481 | 57.4 | 0.0362 | Record passed the common checks |
| Standard 1 | 15/15 | 163,764 | 10,503 | 38,180 | 201,944 | 522.8 | 0.6894 | Incomplete output, fallback, budget exceeded, no record |
| Standard 2 | 1/2 | 1,886† | 1,883† | 1,435† | Unknown | 24.0 | Unknown | Provider error, stopped, usage unknown, no record |

The first standard trial completed two cycles. The last strategy and synthesis responses reached their respective 5,200 and 4,400 output limits. Before the last call the meter read 177,745 tokens. The call added 24,199, leaving the trial 1,944 over the ceiling. No final record was available to check against the options and sources.

In the next trial the brief returned. The strategy request raised `OpenAIRateLimitError`. The saved error type does not establish whether credit ran out or a rate limit applied. The runner stopped because it could not account for usage. Subsequent code records `insufficient_quota` only when the provider supplies that code on a 429 response. Other 429 responses get `rate_limited`. This change cannot recover the original error code.

## Earlier batch at `9ed783d`

| Approach and repeat | Calls with usage / attempted | Input | Cached within input | Output | Total tokens | Seconds | Est. USD | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Single 1 | 1/1 | 1,876 | 0 | 3,714 | 5,590 | 57.8 | 0.0409 | Record passed the common checks |
| Standard 1 | 16/16 | 169,932 | 6,628 | 38,181 | 208,113 | 527.7 | 0.7091 | Budget exceeded by 8,113 tokens, no record |
| Standard 2 | 13/14 | 117,674† | 7,352† | 28,511† | Unknown | 458.9 | Unknown | Incomplete output, fallback, validation error, usage unknown, no record |

On the 14th call of the last trial, response validation raised `ValidationError` before the runner could save usage. The runner flagged a provider failure and stopped. We changed the measurement code to capture usage before validating the strict JSON response. A test with a simulated transport checks that the wire schema stays the same and that a truncated response is never repaired. We then started a new batch with no change to the limits. The tables must stay separate.

## What counts as a result

In **each** batch, one of 18 planned trials produced a structurally complete record, two were unscorable and 15 never started. The single-pass count was one complete and eight unattempted. Standard deliberation had two unscorable and seven unattempted. Every trial without a record failed structural checks. No incomplete but readable record was available. No independent reviewer has scored the eight dimensions or recorded review time. There are no paired scores or reviewer disagreements to report.

Daggers mark subtotals from calls that returned usage. Each affected trial has an unknown total. At the [model rates](https://developers.openai.com/api/docs/models/gpt-6.1-sol) checked on December 28, estimates in USD equal `(2 × (input − cached) + 0.10 × cached + 10 × output) / 1,000,000`. Reasoning tokens are already in output. Estimates exclude unreported charges and cannot establish the invoice total.

The [offline summary](../../evaluation/summarize_baseline.py) checks the planned order, artifact IDs, source digests and reported token totals. We also compared the saved trial rows with their local audit records. All 18 slots passed with scripted responses in a separate offline test. That exercise checks the runner and packet handling. It provides no evidence of live completion or decision quality.

Keep each interrupted batch intact. A new live measurement needs a fresh plan and working API credit. A different budget or a shorter deliberation workflow would answer a different question and needs a separate protocol. See the [run and scoring instructions](../../evaluation/README.md#run-the-fixed-comparison).
