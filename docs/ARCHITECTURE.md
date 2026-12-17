# Architecture and HTTP API

[日本語](ja/ARCHITECTURE.md) · [Documentation](README.md) · [Security](SECURITY.md)

## Where state lives

The live app has three views of a discussion. LangGraph holds the state needed to run the next step. FastAPI exposes a typed snapshot for the browser. The React client holds temporary form edits and in-progress text.

| Component | Responsibility |
| --- | --- |
| `frontend/src/useDiscussion.ts` | Restore the session from a snapshot, subscribe to events and submit interventions |
| `backend/app.py` and `backend/discussion_routes.py` | Manage server resources and validate HTTP requests |
| `backend/manager.py` and `backend/session_store.py` | Coordinate sessions, workers and SQLite snapshots |
| `backend/state_views.py` | Select and validate the fields exposed to clients |
| `services/discussion_runner.py` | Execute nodes and resume from an interrupt without a UI dependency |
| `deliberation/state.py`, `workflow.py` and `nodes.py` | Define graph state, route stages and apply agent results |
| `agents/`, `prompts/` and `llm/` | Construct role-specific requests, call the provider and normalize output |

Adding a graph field does not automatically expose it. Update the Pydantic response model, the corresponding TypeScript type in `frontend/src/domain/` and the OpenAPI regression tests together.

## Decisions and review

The facilitator turns the question, context, constraints and stakeholders into a brief. The first checkpoint lets the user change the decision, scope, deliverables, success criteria, research questions and review perspectives. Human instructions retain their own IDs, text, target issues and cycle numbers.

The researcher works through pending requests in priority order, up to four per pass. A request becomes answered only when linked to cited evidence. With web search off, analysis relies on the supplied context. The strategist proposes two to four alternatives. Reviewers work independently across selected perspectives such as finance, law, security, operations, customer impact, technology, organizational change and risk. The critic examines counterarguments and failure conditions.

Review findings and objections receive feedback IDs. The strategist addresses material findings that require revision within the same cycle. The issue ledger starts with up to three issues, admits one new issue per subsequent cycle and holds at most six. Each issue records the criterion, status and response. The audit checks every criterion and reports possible overlap and ambiguity.

Once the minimum number of cycles is complete, major open issues or concerns about issue coverage can trigger further work within the [profile limits](../README.md#run-a-live-discussion). At the second checkpoint, the user accepts or requests another round. The editor records the recommendation, dissent, unresolved issues, unfinished research, missing reviews, warnings and action items.

## API contract

The live server provides an [interactive schema](http://127.0.0.1:8000/api/docs). Paths below are relative to `/api/v1`.

| Method and path | Success | Meaning |
| --- | ---: | --- |
| `GET /health` and `GET /config` | 200 | Process state and public settings |
| `POST /discussions` | 202 | Start an asynchronous run |
| `GET /discussions/{id}` | 200 | Read the current snapshot |
| `POST /discussions/{id}/interventions` | 202 | Submit a brief, decision or stop request |
| `GET /discussions/{id}/events` | 200 | Subscribe to server-sent events |
| `GET /discussions/{id}/report` | 200 | Download the Markdown decision record |
| `GET /discussions/{id}/trace` | 200 | Download the JSON trace |
| `DELETE /discussions/{id}` | 204 | Remove a terminal session, including its snapshot and checkpoint |

Submit `brief_submission` with a brief in `waiting_brief`. In `waiting_decision`, submit `decision_submission` with `accept` or `continue`, feedback and target issue IDs. A `stop_request` is valid before the session reaches a terminal state. An intervention starts asynchronous work and returns a location pointing to the discussion. A missing discussion yields 404, an incompatible state yields 409, and invalid fields or settings yield 422.

The snapshot contains committed messages, current state, intervention history, the active checkpoint, temporary output and metrics. Event IDs increase monotonically. Use `after` on first connection and `Last-Event-ID` on reconnect. Keep-alive comments carry no state. Fetch a fresh snapshot after committed changes. See the [full HTTP contract in Japanese](../specs/API_SPEC.md).

## Evidence and failures

The researcher interprets citation offsets within each output block. It removes URL fragments for deduplication and keeps up to 12 evidence entries. At capacity, only old entries unreferenced by structured state are replaceable. If all are referenced, the run records a warning. The interface and Markdown exports activate links only for stored evidence URLs.

A failed search contributes a warning. A malformed structured response can yield an explicitly marked fallback. Failed revisions preserve existing options. An unavailable review remains marked as incomplete or a fallback. Truncated JSON cannot count as a complete result. Authentication, permission, unavailable model, invalid request and exhausted rate-limit errors fail the session.

A stop request takes effect at a safe boundary after the synchronous provider call returns. Shutdown signals workers before closing their SQLite resources. The server limits sessions to 50 and events per session to 5,000.

## Recovery and evaluation

SQLite stores snapshots and graph checkpoints. A waiting session resumes from a checkpoint. Completed records remain available for inspection, download and deletion. A run interrupted mid-call becomes failed with its saved state intact. The server avoids duplicating provider calls and does not persist partial token updates.

Trace checks verify references and structure. Assess the reasoning separately with the [evaluation rubric](../evaluation/README.md). The public demo renders a fixed, fictional sequence from `frontend/src/demo/` without calling the live API, model or database.
