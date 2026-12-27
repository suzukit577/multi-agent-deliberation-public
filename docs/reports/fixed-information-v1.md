# Can both approaches finish a decision record?

[日本語](../ja/reports/fixed-information-v1.md) · [Evaluation](../../evaluation/README.md) · [Protocol v1](../../evaluation/baseline-protocol.md)

On December 28, 2026 (Japan time), we ran all 18 planned trials at `cba4180`. **A single generation produced a record in 9 of 9 trials. Standard deliberation produced none in 9 trials.** It used the full 200,000-token allowance before the final editor could run. The experiment tells us whether each approach finished under this budget. It leaves the quality of the recommendations unresolved.

The [market-entry case](../../evaluation/inputs/theme_01_market_entry.txt) asks which market to enter with a first-year investment limit of ¥80 million and at most eight dedicated staff. Both approaches received the same Japanese question, six criteria and three fictional documents, including their limitations. The question is whether the interest described in the documents justifies acting on a proposal. A valid document ID alone cannot answer that question.

## Planned comparison

Each batch had 18 slots, covering three cases, two approaches and three repetitions. We disabled web search, retries and human edits. The model request used `gpt-6.1-sol` with low reasoning effort and medium verbosity. Every response with usage reported the requested model name. That name does not identify an immutable snapshot.

Both approaches had a ceiling of 200,000 input plus output tokens, 32 calls and 30 minutes per trial. We checked the budget before starting more work and counted calls already in flight. This allows an overrun on the last step. The times below measure elapsed processing time, including parallel work, with no wait for a person. Tool calls were zero. We report three separate batches. The first two stopped early. The third used a fresh manifest and retained all 18 results, including failures.

## All 18 trials at `cba4180`

The median elapsed time was 54.1 seconds for a single generation and 573.2 seconds for a stopped deliberation. Median consumption was 5,370 and 210,442 tokens respectively. The API reported usage on all 162 calls, for estimated costs of $0.33 and $6.64 across the nine trials per approach. All nine single-pass records passed the shared structural checks. We retained one masked review packet per readable record.

Every standard trial completed two cycles and exceeded the token ceiling by 2,380 to 22,687 tokens. Eight trials also had an incomplete intermediate response and used a fallback. The third AI quality trial exceeded the budget even though it had no such flag. The missing records failed the common checks. No pair was available for independent scoring.

### Where the tokens went

| Standard workflow step | Calls | Input | Output | Calls at the output limit |
| --- | ---: | ---: | ---: | ---: |
| Brief | 9 | 16,578 | 11,988 | 0 |
| Strategy | 45 | 548,929 | 205,349 | 13 |
| Review | 63 | 457,511 | 69,386 | 0 |
| Challenge | 18 | 203,114 | 19,427 | 0 |
| Synthesis | 18 | 293,000 | 73,092 | 8 |
| Final editor | 0 | 0 | 0 | 0 |
| **Total** | **153** | **1,519,132** | **379,242** | **21** |

Input accounted for 80.0% of deliberation tokens. Strategy used the most tokens across its calls. Reaching the output limit on one call and exhausting the per-trial budget are separate events. A useful next test would limit how much context is repeated between steps and reserve room for the final record. That would change the protocol. These results do not establish how a shorter workflow would perform.

### Trials in execution order

The usage column counts calls with usage data over attempted calls. Cached tokens are included in input. Times and estimates are rounded per row.

| Case | Approach | Repeat | Usage / calls | Input | Cached | Output | Total | Seconds | Est. USD | Result |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Market entry | Single | 1 | 1/1 | 1,876 | 1,873 | 3,446 | 5,322 | 54.1 | 0.0347 | Complete |
| Market entry | Standard | 1 | 19/19 | 175,371 | 11,662 | 43,821 | 219,192 | 577.2 | 0.7668 | cut off, fallback, over budget, no record |
| Market entry | Standard | 2 | 16/16 | 163,389 | 11,662 | 43,086 | 206,475 | 599.2 | 0.7355 | cut off, fallback, over budget, no record |
| Market entry | Single | 2 | 1/1 | 1,876 | 1,873 | 3,673 | 5,549 | 55.9 | 0.0369 | Complete |
| Market entry | Single | 3 | 1/1 | 1,876 | 1,873 | 3,490 | 5,366 | 53.7 | 0.0351 | Complete |
| Market entry | Standard | 3 | 16/16 | 167,645 | 11,662 | 43,207 | 210,852 | 596.3 | 0.7452 | cut off, fallback, over budget, no record |
| Public service | Standard | 1 | 19/19 | 175,257 | 9,779 | 42,176 | 217,433 | 558.6 | 0.7537 | cut off, fallback, over budget, no record |
| Public service | Single | 1 | 1/1 | 1,814 | 0 | 3,584 | 5,398 | 54.9 | 0.0395 | Complete |
| Public service | Single | 2 | 1/1 | 1,814 | 1,811 | 3,456 | 5,270 | 53.0 | 0.0347 | Complete |
| Public service | Standard | 2 | 16/16 | 162,487 | 11,581 | 41,542 | 204,029 | 573.2 | 0.7184 | cut off, fallback, over budget, no record |
| Public service | Standard | 3 | 16/16 | 161,284 | 11,581 | 41,096 | 202,380 | 568.3 | 0.7115 | cut off, fallback, over budget, no record |
| Public service | Single | 3 | 1/1 | 1,814 | 1,811 | 4,216 | 6,030 | 64.5 | 0.0423 | Complete |
| AI quality | Single | 1 | 1/1 | 1,847 | 0 | 3,377 | 5,224 | 51.7 | 0.0375 | Complete |
| AI quality | Standard | 1 | 16/16 | 163,806 | 9,779 | 41,078 | 204,884 | 566.7 | 0.7198 | cut off, fallback, over budget, no record |
| AI quality | Standard | 2 | 16/16 | 166,341 | 11,611 | 44,101 | 210,442 | 609.5 | 0.7516 | cut off, fallback, over budget, no record |
| AI quality | Single | 2 | 1/1 | 1,847 | 1,844 | 3,607 | 5,454 | 55.3 | 0.0363 | Complete |
| AI quality | Single | 3 | 1/1 | 1,847 | 1,844 | 3,523 | 5,370 | 54.0 | 0.0354 | Complete |
| AI quality | Standard | 3 | 19/19 | 183,552 | 11,611 | 39,135 | 222,687 | 509.2 | 0.7364 | over budget, no record |

## Interrupted batches

Each earlier batch ran only the first three market-entry slots. The remaining three market-entry slots, six public-service slots and six AI-quality slots never started. The call limits, token ceilings and time limits were the same as in the third batch.

### Second batch at `bb106fc`

| Approach and repeat | Calls with usage / attempted | Input | Cached within input | Output | Total tokens | Seconds | Est. USD | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Single 1 | 1/1 | 1,876 | 1,873 | 3,605 | 5,481 | 57.4 | 0.0362 | Record passed the common checks |
| Standard 1 | 15/15 | 163,764 | 10,503 | 38,180 | 201,944 | 522.8 | 0.6894 | Incomplete output, fallback, budget exceeded, no record |
| Standard 2 | 1/2 | 1,886† | 1,883† | 1,435† | Unknown | 24.0 | Unknown | Provider error, stopped, usage unknown, no record |

The first standard trial completed two cycles. The last strategy and synthesis responses reached their respective 5,200 and 4,400 output limits. Before the last call the meter read 177,745 tokens. The call added 24,199, leaving the trial 1,944 over the ceiling. No final record was available to check against the options and sources.

In the next trial the brief returned. The strategy request raised `OpenAIRateLimitError`. The saved error type does not establish whether credit ran out or a rate limit applied. The runner stopped because it could not account for usage. The current code distinguishes explicit credit exhaustion from other 429 responses using the error type and code. It cannot recover the missing details from this run.

### First batch at `9ed783d`

| Approach and repeat | Calls with usage / attempted | Input | Cached within input | Output | Total tokens | Seconds | Est. USD | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Single 1 | 1/1 | 1,876 | 0 | 3,714 | 5,590 | 57.8 | 0.0409 | Record passed the common checks |
| Standard 1 | 16/16 | 169,932 | 6,628 | 38,181 | 208,113 | 527.7 | 0.7091 | Budget exceeded by 8,113 tokens, no record |
| Standard 2 | 13/14 | 117,674† | 7,352† | 28,511† | Unknown | 458.9 | Unknown | Incomplete output, fallback, validation error, usage unknown, no record |

On the 14th call of the last trial, response validation raised `ValidationError` before the runner could save usage. The runner flagged a provider failure and stopped. We changed the measurement code to capture usage before validating the strict JSON response. A test with a simulated transport checks that the wire schema stays the same and that a truncated response is never repaired. We then started a new batch with no change to the limits. The two interrupted batches remain separate from the 18 trials above.

## What counts as a result

In **each interrupted batch**, one of 18 planned trials produced a structurally complete record, two were unscorable and 15 never started. The single-pass count was one complete and eight unattempted. Standard deliberation had two unscorable and seven unattempted. Every trial without a record failed structural checks. No incomplete but readable record was available. No independent reviewer has scored the eight dimensions or recorded review time. There are no paired scores or reviewer disagreements to report.

Daggers mark subtotals from calls that returned usage. Each affected trial has an unknown total. At the [model rates](https://developers.openai.com/api/docs/models/gpt-6.1-sol) checked on December 28, estimates in USD equal `(2 × (input − cached) + 0.10 × cached + 10 × output) / 1,000,000`. Reasoning tokens are already in output. Estimates exclude unreported charges and cannot establish the invoice total.

The [offline summary](../../evaluation/summarize_baseline.py) checks the planned order, artifact IDs, source digests and reported token totals. We also compared the saved trial rows with their local audit records. All 18 slots passed with scripted responses in a separate offline test. That exercise checks the runner and packet handling. It provides no evidence of live completion or decision quality.

Keep the three batches separate. Changing the budget or shortening the deliberation workflow would answer a different question and needs a separate protocol. See the [run and scoring instructions](../../evaluation/README.md#run-the-fixed-comparison).
