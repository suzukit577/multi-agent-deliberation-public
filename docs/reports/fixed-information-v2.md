# Can one round of review fit the budget?

[日本語](../ja/reports/fixed-information-v2.md) · [Comparison protocol](../../evaluation/README.md#one-round-comparison-v2) · [Earlier Standard trials](fixed-information-v1.md)

**Quick completed 5 of 9 trials at medium verbosity and 6 of 9 at low verbosity.** In the earlier Standard comparison, all nine trials reached the 200,000-token limit before the final editor ran. Quick reached the editor in all 18 attempts across the two new batches. A single pass still finished more often and cost less. The recommendations have yet to be scored by people.

## What changed

We ran the two batches on December 28, 2026 (Japan time). Quick uses two specialist reviews and one round. It retains the challenge, replies to objections and both human checkpoints. We shortened the prompts by removing indentation and omitting lists that repeat structured feedback exactly. The trace keeps both representations. The [comparison runner](../../evaluation/fixed_workflow.py) checks for room for one more call and 4,800 output tokens for the editor before starting intermediate work. The size of future inputs is unknown.

The first batch used medium verbosity at `c5e204b`. After two early responses hit their output limits, we ran a separate batch at `5af69ef` with low verbosity for every role and the single pass. Each batch used the same [three fictional cases](../../evaluation/baseline-materials.json), three repetitions per case, the same order and fresh state for each trial. Both batches used `gpt-6.1-sol` with low reasoning effort. The model name matched on every call but does not identify a fixed snapshot. We disabled web search and retries and accepted both checkpoints without edits.

## Completion and cost

We used ceilings of 32 calls, 200,000 input plus output tokens and 30 minutes per trial under the [stopping rules](../../evaluation/baseline-protocol.md#resources-and-stopping-rules). All attempts count, including failures. Costs are rounded after summing usage. Completion requires a record, valid references and required fields, a consistent trace where applicable, and no fallback, interruption or budget overrun. A cap hit counts one call that used its full output allowance.

| Approach | Verbosity | Complete | Calls | Median tokens | Median seconds | Cap hits | Est. USD for 9 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Single pass | medium | 9/9 | 9 | 5,598 | 57.4 | 0 | 0.3507 |
| Quick | medium | 5/9 | 72 | 75,857 | 279.8 | 3 | 2.7255 |
| Single pass | low | 9/9 | 9 | 4,916 | 47.8 | 0 | 0.2798 |
| Quick | low | 6/9 | 72 | 74,317 | 265.9 | 0 | 2.5364 |

Both Quick batches met the operational goals set for this comparison. More records passed, and median token use and estimated cost fell below the [earlier Standard results](fixed-information-v1.md) of 210,442 tokens per trial (median) and $6.64 for all nine trials. The profile and prompts changed together. We did not rerun Standard with the new prompts. Requests from different batches overlapped, which can affect elapsed time.

### All 36 trials

The four usage columns show input plus output tokens for each attempt. All single-pass records passed. Quick outcomes include the checks on earlier steps.

| Case | Repeat | Single, medium | Quick, medium | Quick outcome | Single, low | Quick, low | Quick outcome |
| --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| market-entry | 1 | 5,673 | 86,871 | Editor cut off | 5,142 | 76,226 | Complete |
| market-entry | 2 | 5,219 | 79,088 | Reply cut off | 4,774 | 78,518 | Complete |
| market-entry | 3 | 5,598 | 81,280 | Complete | 4,292 | 74,476 | Complete |
| public-service | 1 | 5,428 | 74,179 | Invalid source ID | 5,160 | 70,668 | Invalid source ID |
| public-service | 2 | 5,337 | 75,857 | Complete | 4,916 | 67,913 | Complete |
| public-service | 3 | 5,475 | 75,811 | Editor cut off | 5,004 | 74,317 | Complete |
| ai-quality | 1 | 5,811 | 77,803 | Complete | 4,427 | 74,799 | Invalid source ID |
| ai-quality | 2 | 6,090 | 74,035 | Complete | 4,704 | 73,420 | Complete |
| ai-quality | 3 | 5,833 | 74,785 | Complete | 4,952 | 70,003 | Invalid source ID |

The analyst's reply to objections in market entry, repeat 2, reached 5,200 output tokens at medium verbosity. The trace lacked required replies. Two final records reached the 4,800-token editor limit. Four other attempts, one at medium and three at low verbosity, failed the source ID check. In those four records the editor treated the original question as a document. The evaluator checks the IDs as submitted, including any that normalization removes.

## Testing the final editor separately

We used the saved state for each of the 18 Quick attempts. For each state, the original editor messages matched the prompt digest logged at generation time. We then used the [editor instructions](../../prompts/decision_editor_system.txt) at `51e666b` to generate one more record. The [input template](../../prompts/decision_editor_user.txt) now lists the permitted IDs. The editor must distinguish assumptions from documented evidence and avoid repeating the same explanation. The underlying evidence, earlier discussion, verbosity and output cap stayed fixed.

The table counts records that passed the shared field and reference checks. The two output columns count tokens across nine editor calls per setting. A new pass or failure represents a change on the same saved input.

| Verbosity | Original | Revised | New passes | New failures | Original output | Revised output | Extra est. USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| medium | 6/9 | 9/9 | 3 | 0 | 41,596 | 35,417 | 0.5144 |
| low | 6/9 | 9/9 | 3 | 0 | 35,434 | 31,086 | 0.4634 |

At each verbosity setting, all three previously failing records passed. All six previously passing records still passed. One medium-verbosity trace still lacks the analyst's required replies. We have not run the whole comparison again with the revised editor. The end-to-end counts above retain the original outcomes.

### How much smaller were the editor inputs?

Holding the same 18 states fixed, we reconstructed the three messages for each editor call with the original formatting at `5a76e7f` and the compact formatting used in both batches. The combined text went from 311,563 to 245,144 characters before the editor instruction change. These are character counts. The token and cost estimates above use reported API usage.

## Reproduction and limits

The [evaluation guide](../../evaluation/README.md#one-round-comparison-v2) gives the offline commands and the options that start paid runs. For the historical settings, use the indicated revisions. We checked each manifest against the committed files, verified the trial order and source hashes with [the offline summary](../../evaluation/summarize_baseline.py) and recomputed the structural checks from the saved audits.

At the [rates used for v1](fixed-information-v1.md), the 36 trials cost an estimated $5.8925 and the 18 additional editor calls $0.9777, for $6.8702 in all. The estimate uses reported usage and excludes earlier experiments. We did not verify an invoice.

There are 5 complete pairs at medium verbosity and 6 at low verbosity. The two batches use the same development cases. Two reviewers still need to [score the records independently](../../evaluation/README.md#semantic-quality), including whether a cited document supports the claim and whether the reply addresses the objection. A fresh set of cases is needed to test how well those findings generalize.
