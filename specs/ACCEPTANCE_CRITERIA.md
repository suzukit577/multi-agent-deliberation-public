# Acceptance criteria

[日本語](../docs/ja/specs/ACCEPTANCE_CRITERIA.md) · [Documentation](../docs/README.md)

## Decision quality

- The Decision Brief includes the objective, criteria, constraints, research questions and specialist perspectives.
- The Strategist returns two to four distinct options and compares them against the same criteria.
- The Review Panel returns an independent assessment for every selected perspective.
- The Challenger distinguishes valid points from major objections.
- Each Review Panel and Challenger finding has a severity, revision flag and stable Feedback ID.
- Only material findings requiring revision trigger a same-cycle Strategist response. The Strategist answers each target Feedback ID and retains or revises the options.
- Code detects unanswered target feedback and invalid references in the Strategist’s response.
- Proposals, reviews, challenges, responses and synthesis are traceable as turns with IDs and multiple reply targets.
- The Facilitator returns a recommendation, rationale, trade-offs and unresolved questions.
- The first Synthesis registers up to three major issues in a ledger with stable IDs.
- Each issue expresses a single outstanding decision clearly and maps to one criterion in the brief or `横断` (cross-cutting).
- The Facilitator audits coverage by criterion, overlap between issues and clarity.
- The issue audit indicates `要確認` (needs review) for unevaluated criteria, unclassified issues, overlap warnings or clarity warnings.
- From the second cycle, the Strategist explains responses to open issues and changes from the previous proposal.
- For each existing issue, the Challenger evaluates whether resolution, continued uncertainty or acceptance of risk is justified.
- Major unresolved issues or an audit requiring attention trigger redesign within two to three cycles in standard mode and three to four in thorough mode.
- The Decision Record preserves the recommendation, comparison, citable evidence, dissent, risks and next actions.

## Evidence

- With search enabled, the Researcher uses `web_search` in the Responses API.
- The Research Backlog assigns stable IDs to research questions from the brief.
- New research requests carry related feedback and issue IDs. The Researcher searches only pending requests.
- Each request links to Evidence IDs where available. A request without citations never becomes `answered`.
- Facts drawn from search results have a clickable URL and title.
- Options or the Decision Record can reference Evidence IDs.
- Evidence contains no duplicate URLs.
- Failed searches produce no fabricated sources suggesting a successful search.

## Human control

- After the initial model output, the user can edit and approve the Decision Brief.
- After synthesis, the user can approve the recommendation or request further consideration.
- The interface shows issue status, coverage by criterion and how each cycle changed the proposal.
- Additional instructions accumulate in history and reach subsequent agents, including reviewers and the Challenger.
- The latest human instruction takes precedence. Compatible earlier instructions remain in the prompt as ongoing constraints.
- Users can inspect accepted instructions in the interface with latest and previous entries distinguished and target issue IDs visible.
- For reconsideration, users can select unresolved issues. The Human Turn, state and intervention history retain the instruction and target IDs.
- At the limit, both the interface and API refuse further deliberation and explain why.
- Users can stop a run during execution or while waiting for input.
- Thorough mode permits up to three research passes and up to three human continuations.
- On desktop, users see streaming and committed agent activity in the main pane alongside the current decision status and human checkpoint on the right.
- Incoming text is visible without expanding a section. New output never forces the reader to scroll.
- The activity pane shows who replied to whom, which turns they addressed and the related issue and Evidence IDs.
- Feedback, issue and Evidence IDs link to their corresponding displays.
- Each session state indicates what is happening and whether the user must act.
- Metrics remain available on the right with less visual emphasis than status and checkpoints.
- Audit logs and metrics distinguish incomplete or fallback structured outputs from successful results.
- Failed or incomplete reviews never appear as an absence of findings. The Decision Record lists missing perspectives.
- Count limits never remove unresolved issues, unfinished research, warnings or missing perspectives from the record’s audit fields or Markdown report.
- On mobile, checkpoints and status precede the conversation log with no horizontal overflow.

## Runtime and security

- The API uses the `/api/v1` prefix and publishes its OpenAPI schema.
- One intervention resource accepts both checkpoint submissions and stop requests.
- Asynchronous creation returns `202` and `Location`. Successful deletion returns `204` with no body.
- No API key reaches the frontend, LangGraph state, SSE, reports or traces.
- Storage of OpenAI responses defaults to off.
- The API rejects Host values other than `127.0.0.1` and `localhost` to prevent use through DNS rebinding.
- Provider errors involving authentication, permissions, models, requests or rate limits set the session to `failed`. A fallback artifact cannot count as completion.
- Model-generated Markdown renders no external images. Only explicit Evidence links allow navigation.
- After SSE reconnection, the client can restore committed agent output and the current checkpoint.
- A saved ID in the `discussion` query restores the same session without exposing input in the URL.
- Waiting and terminal sessions can be restored under the same ID after a server restart.
- Committed Feedback, Turns, human instruction history, Research Backlog and target issue IDs survive restart.
- Sessions interrupted during execution return in a failed state without automatic retries.
- Deleting a session removes both its display snapshot and LangGraph checkpoint.
- HTTP and SSE never expose internal exceptions from models or tools.
- Ruff, Pyright, Python tests, Prettier, ESLint, TypeScript tests and the production build pass.

## Public demo

- The static build uses only fixed fictional fixtures. It makes no REST, SSE, OpenAI API or SQLite connections.
- The interface discloses fictional data and the absence of an API connection.
- Visitors can switch manually between framing, discussion, the human checkpoint and the Decision Record.
- Visitors can pause and resume autoplay. It does not start when `prefers-reduced-motion` is enabled.
- The demo hides unavailable Markdown and trace downloads.
- Desktop and mobile end-to-end tests cover the main states in the built `dist-demo` and check for horizontal overflow and serious accessibility violations.
- Demo preview requires no secrets and makes no connections to a live backend.
- The live and static builds use different output directories. FastAPI serves only the live build.

## Naming

- Use `Multi-Agent Deliberation` throughout the user interface.
- Use `multi-agent-deliberation` for the repository, Python project and development virtual environment prompt.
- Remove obsolete repository names and superseded provider-specific settings from the current implementation and documentation.

## Fixed-information evaluation

Verify [D2](../evaluation/baseline-protocol.md#d2-acceptance-criteria) with local fixtures before the paid comparison. Use the original Japanese inputs at revision `7bc4eef`, whose SHA-256 values match the protocol. Reject changed bytes, missing usage and any attempt to search. Keep raw responses and reviewer packets out of Git.
