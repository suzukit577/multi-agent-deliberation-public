# Project handoff

[日本語](ja/PROJECT_HANDOFF.md) · [Documentation](README.md)

## Project

| Item | Description |
| --- | --- |
| Application | `Multi-Agent Deliberation` |
| Repository, Python project and virtual environment prompt | `multi-agent-deliberation` |
| Type | Personal web application exploring the OpenAI API and multi-agent workflows |
| Purpose | Test a division of research, comparison, challenge and human review that produces a decision record |
| Runtime | OpenAI Responses API only |
| Web search | Enabled by default |

## Specifications and implementation references

1. [Project specification](../specs/PROJECT_SPEC.md)
2. [Workflow specification](../specs/WORKFLOW_SPEC.md)
3. [Acceptance criteria](../specs/ACCEPTANCE_CRITERIA.md)
4. [Architecture](ARCHITECTURE.md)
5. Implementation and tests

If a specification and the implementation disagree, make the specification change explicit before updating code and tests.

## Current implementation

### Discussion and human decisions

- React and TypeScript provide the interface separately from the FastAPI backend. LangGraph implements two human checkpoints.
- Responsibilities are divided among the Facilitator, Researcher, Strategist, Review Panel, Challenger and Decision Editor.
- A bounded discussion thread preserves turn IDs, multiple reply targets and references to feedback, issues and evidence.
- Feedback Items include severity and a revision flag. The Strategist answers individual IDs directly. An audit reports unanswered items.
- The Facilitator dynamically selects a bounded Review Panel from registered specialist perspectives.
- Hosted web search citations become Evidence. The Research Backlog tracks requests by stable ID, links them to feedback, issues and evidence and displays progress.
- A person can target issues in additional instructions. The application keeps Human Turns, intervention history and budget limits. All agents receive the instruction history with the latest entry taking precedence.
- The Issue Ledger links issues to criteria and IDs. It records proposal changes and resolutions per issue. The audit checks coverage by criterion, overlap and clarity.
- Major issues or an audit requiring attention trigger redesign within two to three cycles for standard and three to four for thorough.
- Outputs include a Decision Record, Markdown and a JSON trace.

### Runtime and inspection

- SSE notifications and REST snapshots support reconnection. Versioned `/api/v1` resources expose a typed view of state and intervention audit history.
- FastAPI lifespan owns creation and shutdown of the Discussion Manager, worker pool and SQLite resources.
- Users can choose predefined OpenAI models or enter an arbitrary ID. A default outside the list appears in the custom field. At run start, unsupported reasoning effort is adjusted to one value shared by all agents.
- The [project overview](../README.md) describes the English interface and examples. Application-generated role descriptions, warnings, fallback text and CLI messages are in English. The issue log and Markdown report display reserved issue classifications in English while the JSON trace retains the stored values. The prompt inspector keeps each reviewer’s original instructions and input separate.
- The live workspace separates agent discussion from the decision console and prioritizes checkpoints and status. The main pane streams text. Audit logs and metrics distinguish output limits and structured fallbacks.
- Each specialist assessment retains `ok`, `fallback` or `incomplete`. Retrieval failure is distinct from a review with no findings. The panel preserves callback context, per-perspective streams and cycle-level metrics.
- The Decision Record retains unresolved issue IDs, unfinished research IDs, search warnings and missing perspective IDs independently of count limits.
- At capacity, the system protects cited evidence and reports new evidence it cannot store.
- `llm/model_config.py` centralizes OpenAI model settings separately from deliberation budgets.
- Typed OpenAPI read models expose Strategy, Review, Challenge, metrics and runtime configuration.
- Model-generated Markdown links work only for stored Evidence URLs. Markdown exports escape dynamic content.
- The URL query and localStorage hold the session ID so a waiting screen can be restored without embedding content in the URL. SQLite stores snapshots and LangGraph checkpoints to restore waiting and terminal sessions after restart.
- Deterministic trace scoring checks replies, references, criteria and the final record. A separate eight-dimension human rubric covers MECE, evidence, challenge, traceability, actionability and other aspects of substance.

### Examples, deployment and checks

- Eight wholly fictional scenarios were written for publication. The README includes a completed screen and sample Markdown decision record based on fixed fictional data.
- A static demo replays a fictional case locally and on GitHub Pages. No backend is deployed. Local preview and browser checks require no API connection.
- Before a live discussion, the interface explains transmission to OpenAI, charges and plaintext storage and prohibits confidential and personal data. Turning off search still sends input to the model.
- Separate `dist` and `dist-demo` directories prevent build order from mixing FastAPI assets with demo assets.
- The localhost API validates Host. Unrecoverable provider errors fail the session. Generated Markdown images are suppressed.
- FastAPI and the Vite proxy read `APP_PORT` from `.env`. Node.js requirements match the locked dependencies.
- Key supporting text is at least 12px. Assistive technology can identify start form and checkpoint controls.
- Playwright runs desktop and mobile tests, checks horizontal overflow and uses axe-core for WCAG A/AA checks. The README animation can be regenerated from the rendered interface.
- A separate security job in CI and a shared local script run pip-audit, npm audit and Bandit.
- The repository includes Dependabot, issue forms, a pull request template, contribution guidelines and a security policy.

## Repository conventions

- Follow [AGENTS.md](../AGENTS.md) for comments and docstrings.
- Apply the [module review procedure](DEVELOPMENT.md#module-review) with each implementation. Restructure within that task only for a concrete problem.
- Treat line counts as a weak signal. Split modules for distinct reasons to change, such as agent roles, orchestration, external I/O, persistence, transitions, presentation, dependencies, lifecycles, security or test boundaries. Keep related workflows together.
- After Python changes run Ruff, Pyright and unittest. After frontend changes run Prettier, ESLint, TypeScript checks, Vitest and the build.
- Check the actual interface in desktop and mobile browsers after UI changes.
- After dependency updates run `./scripts/check_security.sh` for Python and Node dependencies and Python source.

## Implementation and publication checklist

- [x] Switch the controls between English and Japanese while preserving the current stage and draft. Keep the demo fixtures out of the live build.
- [x] Restrict Python and frontend provider dependencies to OpenAI.
- [x] Create wholly fictional public decision cases.
- [x] Classify issues by criterion and connect omissions, overlap and clarity checks to reconsideration.
- [x] Distinguish active work from required user actions and verify the live layout on desktop and mobile.
- [x] Verify threaded replies and direct Strategist responses on desktop and mobile.
- [x] Verify the Research Backlog and human instruction history on desktop and mobile.
- [x] Project REST snapshots into a typed read model and centralize manager lifecycle at FastAPI startup.
- [x] Recapture README images with the finalized interface.
- [x] Show a completed record in a README screenshot and a fixed Markdown example.
- [x] Add an offline static demo, end-to-end tests and accessibility checks.
- [x] Add the human rubric and scorecard contract.
- [x] Complete lint, type checks, tests, builds and security checks for the changes recorded here.
- [x] Apply verified independent review findings to provenance, audit fields, typed API and output boundaries.
- [ ] Have the user inspect the live application, static demo and README images visually.
- [x] Publish in a separate repository ending in `-public` without transferring private history.
- [ ] Regenerate the security, dependency and publication report for the candidate commit.
- [ ] Change repository visibility to public only after explicit user instruction.

## Research sequence and completion criteria

The [research question and sequence](../specs/PROJECT_SPEC.md#research-question-and-sequence) were defined on 2026-11-15. Research progress is tracked separately from the implementation and publication checklist.

| Task | Dependencies | Status | Completion criteria |
| --- | --- | --- | --- |
| D1. Fix the cases and comparison protocol | Existing cases, eight-dimension rubric, budget and information conditions | Protocol complete. [Baseline v1](../evaluation/baseline-protocol.md) defines fixed materials for three cases, two approaches, outputs, budget, three repetitions, human scoring and treatment of failures. | Fix information, outputs, budget conditions and the items people will score. |
| D2. Check record integrity | D1, current traces and structural checks | Implemented. All 18 slots ran offline with scripted responses. See the [checks](../evaluation/baseline-protocol.md#d2-acceptance-criteria). | Trace evidence, objections, revisions and open issues to the final record. Distinguish incomplete runs from successful reviews with no findings. |
| D3. Compare one agent with the current workflow | D1, D2 and a comparison execution path | All [18 trials](reports/fixed-information-v1.md) ran at `cba4180`. Single-pass records passed 9/9, standard deliberation 0/9. The v1 batch yielded no complete pair. | Report independent human scores, concrete evidence, reviewer differences, cost, time and review effort. |
| D4. Identify which steps contribute | Diagnosis of D3 failures and costs | [Two one-round batches](reports/fixed-information-v2.md) yielded 5 complete pairs at medium verbosity and 6 at low. A separate check covered the final editor on all 18 saved panel inputs. | Vary challenge, intervention and search separately. Record improvement, deterioration or inconclusive results and applicable conditions. |

Conclude the main study once it can distinguish traceability from substantive quality and explain when extra deliberation helps and where it falls short. Completion requires neither superiority in every profile nor a new role. Save findings under `docs/reports/` with the revision and conditions and link them from the table. Treat shared use, authentication and external documents as separate specifications if the comparison establishes a need.

D2 checks shared record fields separately from the deliberation trace. Two reviewers still need to score the readable records independently. Keep v1, the two v2 batches and the editor-only checks separate. Compare scores within each batch and report incomplete trials. Test revised prompts on new cases before drawing conclusions about decision quality.

D1 verification covered three original input hashes, 18 criteria, IDs and required fields for nine fictional documents, relative links and headings. Three existing semantic aggregation tests and targeted Ruff lint and format checks passed. Read permissions prevented the shared formatting script from finishing. Prettier via npm exited with code 255. Running Prettier directly on the same frontend targets succeeded without changes. Pre-existing uncommitted work and application boundaries were preserved.

## Possible next steps

- Session ownership and a shared database
- Authentication, authorization, rate limiting and audit logs
- Internal File Search or MCP integration
- A baseline with multiple reviewers scoring the same trace
- Provider cost estimates before runs and totals afterward
- Frontend types generated from OpenAPI to avoid maintaining duplicate handwritten types

Keep these separate from the current localhost specification. Define additional specifications and acceptance criteria before implementation.

## Dependency integration on 2026-11-16

Existing dependency branches were merged except for TypeScript 7.0.2. Version 6.0.3 was retained because the stable `typescript-eslint` 8.72.2 at integration required `typescript >=4.8.4 <6.1.0`, excluding 7.x. Do not disable checks with `--force` or `--legacy-peer-deps`. When a compatible stable release becomes available, verify the lockfile, lint, type checks, tests and build together.

Updates addressed Python findings and high-severity frontend findings. Seven moderate frontend findings counting dependency paths remained for `minimatch` used by `typescript-eslint` (GHSA-g3hv-75wg-m249). They concern development lint glob processing. The existing security gate still stops on high severity or above. Wait for a stable upstream fix without unverified overrides or forced downgrades.

## Storage and recovery checks on 2026-11-22

The [recovery procedure](DATA_ENGINEERING_PRACTICE.md) was added. Session store tests now cover updates by ID, preservation and retry after JSON serialization failures, retention of corrupt or unknown-version rows and restoration of valid rows. The tests used temporary databases and synthetic input. Ruff, Pyright and 102 unittest tests passed.

The storage structure was retained (`KEEP` and `NO_CHANGE`). Snapshot and checkpoint responsibilities, runtime behavior, dependencies and external transfers remained unchanged. The work excluded live API tests, simulated power loss, recovery of real data, confirmation of the user’s understanding, independent review, commit and push.
