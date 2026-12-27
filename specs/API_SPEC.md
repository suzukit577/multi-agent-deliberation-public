# HTTP API specification

[日本語](../docs/ja/specs/API_SPEC.md) · [Documentation](../docs/README.md)

## 1. Scope

The HTTP API uses `/api/v1` as its base path. Discussions and human interventions are resources. Server-sent events (SSE) carry progress updates only. Restore the interface from the REST snapshot. Do not replicate the entire state in events.

## 2. Resources

| Method | Path | Success | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/api/v1/health` | `200` | Check process health |
| `GET` | `/api/v1/config` | `200` | Read public runtime settings |
| `POST` | `/api/v1/discussions` | `202` | Create an asynchronous discussion |
| `GET` | `/api/v1/discussions/{id}` | `200` | Read the latest snapshot |
| `DELETE` | `/api/v1/discussions/{id}` | `204` | Delete a discussion in a terminal state |
| `POST` | `/api/v1/discussions/{id}/interventions` | `202` | Submit checkpoint input or a stop request |
| `GET` | `/api/v1/discussions/{id}/events` | `200` | Subscribe to SSE with event IDs |
| `GET` | `/api/v1/discussions/{id}/report` | `200` | Retrieve the Decision Record as Markdown |
| `GET` | `/api/v1/discussions/{id}/trace` | `200` | Retrieve the run trace as JSON |

`POST /discussions` returns `202 Accepted` with the new discussion URL in `Location` before processing finishes. Creating an intervention also returns `202 Accepted` because subsequent agents run asynchronously. Its `Location` points to the affected discussion.

## 3. Snapshot contract

A snapshot contains session status, a typed view of state, committed agent messages, intervention history, the current human checkpoint, in-progress output and metrics. Adding a field to internal LangGraph state does not expose it automatically. Update the API read model and frontend types together.

- `state` exposes typed fields for the Decision Brief, Research Backlog, Evidence, Options, Feedback, Turn, Issue Ledger, Issue Audit, Synthesis and Decision Record.
- `messages` includes the role, cycle, display content, actual prompt, metrics and raw structured output.
- `interrupt_value` uses `kind` to distinguish the brief and decision checkpoints.
- `active_output` holds a temporary preview while generation is in progress. Keep committed state and persistent messages separate.
- `evaluations` tracks the result status of each review perspective. Audit fields on `final_report` expose unresolved issue IDs, unfinished research IDs, warnings and missing review perspective IDs.
- The OpenAPI schema defines the public contract between backend and frontend.

## 4. Intervention contract

`POST /api/v1/discussions/{id}/interventions` discriminates requests by `type`.

| Type | Data | Allowed status |
| :--- | :--- | :--- |
| `brief_submission` | `brief` | `waiting_brief` |
| `decision_submission` | `action: accept` or `action: continue`, `feedback`, `target_issue_ids` | `waiting_decision` |
| `stop_request` | No additional data | Any nonterminal state |

Save accepted interventions in the discussion snapshot and trace with `id`, `type`, `created_at` and `data`. Return `409 Conflict` for duplicate submissions and interventions incompatible with the current state.

`target_issue_ids` is an optional array of strings. For `continue`, accept only `open` issues in the current state. Reject unknown or resolved IDs as invalid run settings with `422 Unprocessable Entity`. For `accept`, the same field can associate issues with final comments in the audit history.

## 5. Errors and validation

- Return `404 Not Found` for an unknown discussion.
- Return `409 Conflict` when the current state precludes the operation.
- Return `422 Unprocessable Entity` for an invalid request or run settings. This includes fields missing from the request schema and unregistered run modes or reasoning efforts.
- Exclude internal exceptions, API keys and provider response bodies from public errors.
- A successful `DELETE` returns no body and removes both the SQLite snapshot and the checkpoint.
- In Markdown, activate only stored Evidence URLs. Render other model-generated URLs as text.

## 6. SSE contract

SSE signals when to fetch the REST snapshot again and streams incremental output during generation.

- Increase event IDs monotonically.
- Use `after` on first connection and `Last-Event-ID` on reconnection.
- After a committed state change, the frontend fetches the discussion snapshot again.
- Send keep-alives as comments to avoid unnecessary message events.

## 7. Deliberate omissions

The single-user localhost API exposes no collection listing of discussions. SQLite persists sessions, but the app has no authentication or ownership controls. A client must know a session ID to retrieve it.
