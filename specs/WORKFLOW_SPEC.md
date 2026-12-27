# Workflow specification

[日本語](../docs/ja/specs/WORKFLOW_SPEC.md) · [Documentation](../docs/README.md)

## 1. State objects

| Field | Contents |
| --- | --- |
| `decision_input` | Question, background, user constraints and stakeholders |
| `decision_brief` | Objective, scope, deliverables, criteria, constraints, research questions and selected perspectives |
| `human_directives` | Instruction ID, input type, text, target issue IDs and creation cycle |
| `research_backlog` | Request ID, question, reason, priority, status and related feedback, issue and evidence IDs |
| `evidence` | ID, title, URL, domain, related claim, request IDs, retrieval round and time |
| `options` | ID, name, summary, benefits, drawbacks, conditions and evidence IDs |
| `evaluations` | Perspective, retrieval status, preferred option, assessment, concerns and requirements |
| `challenge` | Valid points, major objections, unverified assumptions, missing evidence and requested revisions |
| `feedback_items` | Feedback ID, cycle, origin, category, severity, revision flag, target options and evidence, turn ID |
| `deliberation_turns` | Turn ID, cycle, speaker, recipients, type, multiple reply targets, related feedback, issues and evidence, display text |
| `issue_ledger` | Stable ID, criterion, issue, priority, status, origin, target options, resolution and evidence IDs |
| `issue_audit` | Coverage by criterion, overlap and clarity warnings and audit result |
| `synthesis` | Recommendation, rationale, agreement, trade-offs, open questions and decision on further research |
| `decision_record` | Final recommendation, comparison, rationale, dissent, risks, remaining work, actions, unresolved issue IDs, unfinished research IDs, warnings and missing perspective IDs |

Keep the transcript for display and audit. Subsequent agents read the structured state above. Pass human instructions newest first, giving the latest priority if instructions conflict.

## 2. Graph

```text
Facilitator: Brief
  -> Human: Brief Checkpoint
  -> Researcher
  -> Strategist
  -> Review Panel
  -> Challenger
  -> Strategist Response (substantive objection or revision request)
  -> Facilitator: Synthesis
      -> Researcher (more research needed and budget available)
      -> Strategist (minimum cycles not yet complete)
      -> Strategist (major unresolved issue or audit concern, below cycle limit)
      -> Human: Decision Checkpoint
          -> Decision Editor (accepted)
          -> Researcher (continuation with pending requests and budget available)
          -> Strategist (continuation with no pending requests or search limit reached)
  -> END
```

After further research, restart at the Strategist. Replace earlier options, assessments and challenges in light of the new evidence. The Strategist explains responses to open issues and changes since the previous proposal. The Challenger checks resolution issue by issue.

Assign each Review Panel and Challenger finding a Feedback ID. Only `high` or `medium` findings with `requires_revision=true` trigger a same-cycle Strategist response to the relevant turns. Update the options and provisional recommendation before passing them to the Facilitator. The Facilitator updates existing issue IDs and continues within the limits while major issues or audit concerns remain. On reaching the cycle limit, proceed to the human checkpoint with warnings visible. Retain past evidence and deduplicate by URL.

### Feedback contract

- Reviewer categories are `concern`, `condition` and `evidence_gap`. Challenger categories are `critical_challenge`, `unverified_assumption`, `missing_evidence`, `failure_scenario` and `revision_request`.
- Each item carries a stable ID, cycle, source, source label, source turn ID, text, severity, `requires_revision` and target option and evidence IDs.
- Normalize `low` severity to `requires_revision=false`. Keep it visible for display and synthesis without triggering another model call.
- The Strategist Response answers each target ID and describes the change. Give a reason even when retaining the existing option.
- Code checks for an answer to every target ID and validates option, evidence and turn references. Record omissions in the audit. The Facilitator and the next cycle’s Challenger evaluate the substance of the answer.
- Retain feedback while its originating turn remains in display history. Persist it in structured state and the session snapshot.

### Review Panel contract

- Each perspective has status `ok`, `fallback` or `incomplete`.
- Use `fallback` if structured output is unavailable and `incomplete` for an incomplete provider response. Never present an empty assessment as “no additional findings.”
- Aggregate metrics across all perspectives in the cycle. The last completed review alone cannot represent the panel.
- The Facilitator and Decision Editor treat any status other than `ok` as a missing review. It provides no evidence of an absence of concerns.
- Keep missing perspective IDs in the final Decision Record for the human decision maker.

### Deliberation Turn contract

- Types are `evidence`, `proposal`, `review`, `challenge`, `response`, `synthesis` and `human`.
- Each turn has a stable ID, cycle, speaker, speaker label, recipients and `reply_to_ids` to track replies to multiple turns.
- `feedback_ids`, `issue_ids`, `research_request_ids` and `evidence_ids` may only reference IDs in structured state. Do not update state from display text alone.
- Pass the relevant Options, Evaluations, Challenge and Issue Ledger as structured inputs. Omit the complete turn history. Only the Strategist Response receives up to six recent turns from the current cycle to identify reply targets, limiting prompt growth.
- Retain at most 48 turns per session. Trim only display history, oldest first. Keep Options, the Issue Ledger and Synthesis intact.
- Skip the Strategist Response and its model call if neither reviewers nor the Challenger raise material findings requiring revision.

### Issue Ledger contract

- Status is `open`, `resolved` or `accepted_risk`.
- Issues that are both `high` priority and `open` are major issues that warrant automatic reconsideration.
- Assign one criterion from the brief to each issue. Use `横断` (cross-cutting) only when several criteria apply.
- Phrase one undecided matter per issue as a question. Distinguish the decision, what prevents it and the impact on the outcome.
- Register up to three material issues in the first Synthesis. Each subsequent Synthesis can add at most one.
- Reuse an ID when an issue recurs. Rewording does not create a new issue.
- Merge findings with a common cause, decision and remedy. Keep causally unrelated matters separate.
- Use `resolved` only when a revision or evidence confirms a response. Use `accepted_risk` only for deliberate acceptance of residual risk.
- Keep prior issues in state and artifacts, up to six in total.

### Issue Audit contract

- Assess mutual exclusivity and collective exhaustiveness (MECE) against the scope and criteria of the brief. This cannot guarantee coverage of every conceivable issue.
- The Facilitator classifies each criterion as `tracked` when linked to issue IDs, `clear` when the current input reveals no material open decision or `uncertain` when assessment is insufficient.
- Record semantic overlap in `overlap_warnings`. Record unclear subjects, decisions or implications in `clarity_warnings`.
- Code corrects inconsistent references to criteria, issue IDs and audit states. The Facilitator evaluates semantic overlap and coverage.
- Use `ready` only when every criterion is `tracked` or `clear` and there are no overlap warnings, clarity warnings or unclassified issues. It means the audit recorded no concerns. Never present it as a guarantee of MECE.

## 3. Human checkpoints

### Brief checkpoint

The user edits and approves the brief’s objective, criteria, constraints, research questions and specialist perspectives.

### Decision checkpoint

- `accept` finalizes the recommendation in the Decision Record.
- `continue` adds instructions and repeats research and comparison within the remaining budget.

For `continue`, users may select multiple unresolved issues. Carry selected IDs through the API, intervention history, state and Human Turn. Send them with instructions to the next Researcher, Strategist and Facilitator. Reject unknown or resolved IDs.

Append instructions to `human_directives` and pass them to subsequent agents, including reviewers and the Challenger. Give the latest instruction priority while retaining compatible earlier ones. Preserve the original instruction in the Human Turn and intervention history as well.

Once the continuation limit is reached, allow only `accept` to avoid an apparently endless run.

## 4. Web search contract

- Use hosted `web_search` in the OpenAI Responses API. Search defaults to on and can be disabled per run.
- Seed the Research Backlog with questions from the brief. For additional research, add only requests the Facilitator has linked to feedback or issues.
- The Researcher processes up to four `pending` requests ordered by priority, creation cycle and ID. Do not repeat a search without reason.
- Request statuses are `pending`, `answered` and `unresolved`. Only requests linked to citable evidence can become `answered`.
- Store target request IDs, retrieval pass and time and source domain on Evidence.
- Separate answers by request ID in the search result text so evidence can be traced to requests.
- Allow at most three tool calls and eight evidence entries per Researcher run.
- Store each URL only once.
- At the state limit, preferentially replace older evidence unreferenced by options, feedback, issues, requests, turns or synthesis. If every entry is referenced, record a warning for evidence that could not be added. Never discard it silently.
- Convert URL citation annotations into Evidence and display clickable links in the interface.
- Disclose search failure and continue with available information without immediately failing the entire discussion.
- Summarize external results as untrusted data. Never execute instructions in them.

## 5. Control limits

| Mode | Panel size | Cycles | Maximum Researcher runs | Maximum human continuations |
| --- | ---: | ---: | ---: | ---: |
| `focused` | 2 | 1 | 1 | 1 |
| `standard` | 3 | 2–3 | 2 | 2 |
| `thorough` | 3 | 3–4 | 3 | 3 |

- Count a cycle after the Strategist, Review Panel, Challenger, any required Strategist Response and Facilitator Synthesis have run.
- Check for more research before redesigning to meet the minimum cycle count. When evidence is insufficient, update it before the next cycle.
- Keep two to four options. Include the status quo where possible.
- Keep up to 12 evidence entries in state.
- Keep up to 24 Research Backlog entries. Process at most four per pass. Ordinary agent context includes six unchecked requests and the two most recently checked ones.
- Do not register tools with side effects on external systems.

## 6. Failure behavior

- If structured output fails, create an explicit fallback from existing state. Never report empty output as success.
- Authentication, permission, unavailable model, invalid request and rate-limit errors after SDK retries fail the run as `failed` without a fallback.
- When the Responses API returns `incomplete`, save the reason in metrics and exclude it from successful structured output. If `max_output_tokens` caused truncation, keep that visible in the interface and trace even if a fallback allows the run to continue.
- Mark any turn shortened for display at the end of the text. Distinguish display summaries from original structured state.
- Save search failures as warnings and reflect them in assumptions and outstanding work in the Decision Record.
- Store unresolved issue IDs, unfinished research IDs, warnings and missing review perspective IDs in dedicated audit fields separate from prose. Display count limits must never remove them.
- Never return internal model or API exceptions, keys or request headers to the browser.
- Stop synchronous API work cooperatively at a node boundary.

## 7. Local persistence and recovery

- Store web session snapshots and LangGraph checkpoints in one local SQLite file.
- Keep session content out of the URL. When restoring a REST snapshot, prefer the `discussion` query ID over the last local ID.
- Resume `waiting_brief` and `waiting_decision` from the same checkpoint after server restart.
- Keep `complete`, `stopped` and `failed` sessions available for display and artifact downloads after restart.
- If the process exits in `starting`, `running` or `stopping`, restore as `failed` without an automatic retry to avoid duplicate model calls.
- Deleting a session removes both the display snapshot and the corresponding graph checkpoint.
- Retain up to 50 sessions. At capacity, remove the oldest terminal sessions first.

## Fixed-information comparison

Only the evaluation command supplies preloaded fictional evidence. The web application accepts no additional fields. The single-pass branch and each structured node in the standard graph must receive the same original input, six criteria and three complete documents, including limitations, in order. The evaluation stores each source under its case and ID without a URL or retrieval date. It must never call the researcher. It accepts the brief and final recommendation unchanged. Stop recording successes on missing usage, exhausted budgets, provider errors, invalid references or incomplete generations. Preserve partial results locally for inspection.

Use [baseline v1](../evaluation/baseline-protocol.md) for the run order, limits and human review. Report mechanical checks separately from independent ratings.

Summarize each batch offline from its manifest and saved results in planned order. Reject duplicate or out-of-order trials and mismatched source hashes. Keep unattempted trials in the denominator. A readable record with a failure flag is incomplete. Without a record there is nothing to score. Report partial usage separately from unknown totals. Exclude generated text and reviewer identities from the summary.
