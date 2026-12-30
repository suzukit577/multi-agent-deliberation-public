# Code review policy

[日本語](docs/ja/REVIEW.md)

## Purpose and inputs

Independently compare Multi-Agent Deliberation with the requirements, workflow, model and tool boundaries, state, REST and SSE contracts, SQLite and publication conditions. Leave project files unchanged during review.

Read the requirements and acceptance criteria, base and head revisions or target diff, relevant specifications, architecture, security documents, tests and evaluations performed, and areas left unverified.

## Review dimensions

1. **Requirements.** Check expected behavior, failure handling, limits and acceptance criteria.
2. **Workflow and state.** Check nodes, routing, interruption, resumption, the Issue Ledger, state ownership and idempotency against the specification.
3. **Human control.** Check that Human Checkpoints, stop requests, additional instructions and final approval cannot be bypassed.
4. **Models and tools.** Review prompts, context, structured output, web search, citations, retries, timeouts, termination and budget enforcement.
5. **Evidence.** Treat search results as untrusted input. Trace sources, dates of publication, applicability, conflicts and gaps.
6. **API and concurrency.** Check REST and SSE contracts, separation of internal state and public read models, resource lifecycles, threads, locks, workers, reconnection, partial failures and public errors.
7. **SQL and persistence.** Apply the [SQL conventions](docs/SQL_STYLE.md) to parameter binding, transactions, schema, division of responsibilities with checkpoints, timestamps and saved content.
8. **Security and privacy.** Check keys, prompt injection, inputs, outputs, traces, SQLite, browser exposure and logs.
9. **Tests.** Check regressions for normal, boundary and failure cases including restarts, interruptions, budgets, citations, SSE and database operations.
10. **Documentation.** Compare the README, specifications, architecture, security and development guides with the code.
11. **Maintainability and scope.** Check directory and contract ownership, cohesion, dependency direction, compatibility re-exports, repeated invariants and testability. Look for unnecessary agents, abstractions, fallbacks, dependencies, forwarding modules and unrelated refactoring.

## Publication readiness

Apply this section when publishing, preparing a release or adding external sources, data, images, documents or generated files.

- Inventory code, examples, web search results, citations, traces, SQLite, screenshots, model inputs and outputs, dependencies and agent settings individually.
- Check author or provider, source URL, acquisition or generation method, license, terms, attribution and redistribution conditions.
- Verify that all examples and screenshots use entirely fictional data. Exclude derivatives of real projects, people, organizations and private figures.
- Exclude traces, SQLite files, `.env`, logs, request IDs and local paths.
- Inspect the current tree, Git history, tags, releases and Git LFS. Do not assume permission when terms are unknown.

## Findings

Report ID, severity (`BLOCKER`, `MAJOR` or `MINOR`), file and line, category, problem, failure scenario, evidence, proposed direction and confidence. Summarize the overall assessment, requirements and tests checked, unverified areas and remaining uncertainty. Prioritize incorrect decisions, safety, recovery and publication eligibility over preferences.

## Review artifact

Claude Code saves each completed review to `.ai/reviews/current.md` even when it finds no defects. Complete the independent analysis using repository evidence, requirements, the Git diff and test results before reading prior artifacts.

Move any previous report to `.ai/reviews/archive/<YYYY-MM-DD-HHMM>.md` without relying on its contents. Record the review time, base and head or diff, requirements, documents and tests checked, summary, findings, gaps and residual uncertainty. Mark each finding `Codex validation: UNREVIEWED`.

Keep these temporary files local and untracked. Exclude credentials, personal absolute paths, private data and unnecessary source listings. Codex appends `VALID`, `PARTIALLY_VALID` or `INVALID`, evidence, response, verification and resolution commit. Record lasting decisions in architecture documents, decision records, specifications or tests.

## Verification

```sh
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright
uv run --locked python -m unittest discover -v
uv pip check --python .venv/bin/python

cd frontend
npm run format:check
npm run lint
npm run typecheck
npm test
npm run build
```

For UI changes also check real desktop and mobile browsers. Codex classifies each finding and makes the smallest change that addresses the verified part.

## Readability and accuracy

Follow [the editing guidelines](AGENTS.md#readability-and-japanese-prose) within existing scope and severity criteria. Explain how misleading names, comments or test descriptions can cause errors using the call path and specification. Separate uncertainties and style suggestions from findings.

Compare claims, conditions, negation, quantities, certainty, permissions, obligations, guarantees and tense with the original. Keep correctness, safety and numerical checks.

## Evidence for design decisions

Follow [the explanation guidelines](AGENTS.md#explaining-decisions). Trace the summary to reasons and evidence. Check Human Checkpoints, stopping and resuming, internal state and public responses, REST, SSE, partial failures and verification conditions against specifications, code and tests. Identify deviations from the plan, unsupported statements and untested work marked complete. Check the evidence independently of the explanation. Document length, missing diagrams or HTML and unanswered questions about understanding alone do not establish a defect.

## Data processing

Check [the data engineering procedure](docs/DATA_ENGINEERING_PRACTICE.md) against actual storage, readers and synthetic tests for repeat runs, failures and recovery. Assess preservation, recovery and continuous availability separately. Leave untested operations and unconfirmed understanding explicit.
