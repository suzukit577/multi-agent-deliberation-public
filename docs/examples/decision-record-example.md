# Example decision record

[日本語](../ja/decision-record-example.md) · [Example inputs](../../examples/README.md)

This hand-written example illustrates the record format. The organization, figures and deliberation are fictional. No model or external research produced these results.

## Run settings

| Model | Reasoning effort | Profile | Web search |
| --- | --- | --- | --- |
| `gpt-6.1-sol` | `medium` | `standard` | Off |

## Question

Which market should we enter next year with our business management service?

## Decision brief

Select one market for a trial. Decide within 12 months whether to continue. Limit spending in year one to JPY 80 million and the dedicated team to eight people. Keep development for existing customers on schedule.

Compare market potential, competitive advantage, time to launch, costs, legal and operational risks and fit with our existing business. Explain the alternatives, propose a 90-day plan and define when to stop. Agree on an owner, budget, measures and review dates.

## Options

| Market | Decision | Reason |
| --- | --- | --- |
| Large companies in Japan | Defer | Contracts could be large, but custom requirements and long sales cycles put the 12-month deadline at risk. |
| Small businesses in Japan | Pilot | A simpler edition can reuse existing features and test willingness to pay and retention with limited development. |
| Small and midsize companies in one English-speaking market | Defer | Legal requirements, support needs and distribution channels remain largely untested. |

## Issue ledger

| ID | Status | Question | Response |
| --- | --- | --- | --- |
| ISS-001 | Resolved | Can we protect the existing roadmap? | Assign four people separately and add at most three features. |
| ISS-002 | Resolved | What customer behavior can we observe in 90 days? | Track paid conversion, four-week retention and support hours per customer. |
| ISS-003 | Risk accepted | Could existing customers demand lower prices? | Separate company size and feature limits. Do not offer the pilot to existing customers. |
| ISS-004 | Open | Can we repeat acquisition costs within budget? | Split spending equally across two channels and review stopping criteria every 30 days. |

## Recommendation

Test a simpler edition for small businesses in Japan for 90 days. Cap initial spending at JPY 24 million. Review paid conversion, four-week retention and support hours per customer together.

This option reuses existing features, limits disruption and allows a decision within a year. Market size remains uncertain. Keep the trial limited and agree on stopping conditions before expansion.

### Dissenting views

Sales and support costs could make margins too thin at the lower price. Delaying international testing could also cost us growth opportunities.

### Assumptions and risks

Four people can adapt existing features within 12 weeks. Sales can separate the target groups. Acquisition cost remains uncertain. Stop spending on a channel if its cost exceeds the initial plan.

### Open questions

What does it cost to acquire a customer through each channel, and what share of leads becomes sales opportunities? Which prices and feature limits will customers accept?

### Next steps

1. In week 1, the business lead confirms eligibility and exclusion criteria.
2. In week 2, the engineering lead plans the pilot with at most three new features.
3. In week 2, the sales lead divides the test budget equally between the two channels.
4. On days 30, 60 and 90, the steering group decides whether to continue, change course or stop.
