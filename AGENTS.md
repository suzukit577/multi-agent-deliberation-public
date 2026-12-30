# Project rules

[日本語](docs/ja/AGENTS.md)

These rules apply throughout Multi-Agent Deliberation. This personal project combines public sources, specialist views, challenges and Human Checkpoints in a Decision Record that traces the evidence and outstanding questions.

## Read first

Consult the [README](README.md), [specifications](specs/README.md), [architecture](docs/ARCHITECTURE.md), [development guide](docs/DEVELOPMENT.md) and [security guide](docs/SECURITY.md) as relevant. Before changing SQLite, check the [SQL conventions](docs/SQL_STYLE.md). For reviews follow [REVIEW.md](REVIEW.md).

## Implementation

Follow the [pinned Karpathy Guidelines](https://github.com/multica-ai/andrej-karpathy-skills/blob/64723a49ea6117894304eb491f0d32a60570bf45/skills/karpathy-guidelines/SKILL.md) directly. Keep their full text outside this repository.

- Check the requirements, relevant specifications, architecture, tests, external interfaces and acceptance criteria before implementing changes.
- Choose the smallest change that meets the requirement. Avoid speculative abstractions, settings or dependencies. Keep unrelated refactoring, renaming, formatting and dependency updates separate.
- Verify model and library behavior against official documentation and the current implementation.
- Run tests, lint checks, type checks and builds. Check real browser behavior where necessary and authorized. Distinguish verified behavior from unanswered questions.
- The user decides on irreversible changes, spending, external services, publication and risk acceptance.

## Local information

Use repository code, API contracts, SQLite schemas, tests and design documents to verify behavior. Keep local agent settings and external private information out of implementation decisions and tracked files. Inspect the staged diff before committing. Exclude credentials, personal paths and identifiers, employer or client information and unapproved private material.

## Implementation and independent review

Codex implements changes, Claude Code reviews independently and the owner makes final decisions. Use requirements, repository contents, diffs and test or evaluation results as evidence. Verify the implementer's claims independently.

Follow [the review policy](REVIEW.md). Reviewers leave project files unchanged unless the owner explicitly requests fixes. Codex classifies each finding as `VALID`, `PARTIALLY_VALID` or `INVALID` and addresses only confirmed issues.

Track `AGENTS.md`, `CLAUDE.md` and `REVIEW.md`. Keep `CLAUDE.local.md`, `.claude/settings.local.json` and `.agent-handoff.md` local. Before publication check provenance and redistribution conditions for code, examples, web search results, traces, screenshots, SQLite, model outputs, dependencies, agent settings and Git history.

## Comments

- Give every Python module, class, function and method a concise English docstring explaining its role or inputs and outputs. For public APIs and side effects include the return value, state changes, exceptions and external I/O that matter to callers.
- For modules beyond declarations and obvious adapters, add inline comments where implementation choices need explanation. Place reasons or specific failures to avoid directly before nontrivial branches, limits, caching, retries, compatibility handling and continuation after failure. Explain unusual library behavior, design constraints, fallback decisions and state transitions.
- Avoid describing each assignment or paraphrasing the code. In long modules add short section markers only when distinct responsibilities are hard to spot.
- Write docstrings, JSDoc and inline comments in English. Preserve identifiers, API and protocol names and machine-readable lint or type directives. Omit a final Japanese full stop while retaining punctuation between sentences. Update explanations when assumptions change. Describe the behavior or regression a test protects.
- Text in `prompts/*.txt` goes directly to the model. Keep code comments out of prompts and explain choices in the agent function's docstring or the project documentation.
- Give exported TypeScript functions, hooks and major React components JSDoc or a short description. Explain SSE reconnection, state synchronization, input conversion and conditional display. Avoid repeating JSX in prose.
- CSS declarations already specify their visual effects. Add short comments only for compatibility workarounds, fixed sizes and responsive breakpoints with an identifiable reason.

## Where to document changes

- Refer to a personal project, application, system or implementation. Avoid product terminology except in formal names or other established meanings.
- Keep `README.md` focused on purpose, main features, workflow, stack, minimal setup, links and major limitations. Avoid implying a production service. Put implementation details, history and audits in the appropriate documents.
- Define behavior and acceptance criteria in `specs/`. When changing workflow, state contracts, Human Checkpoints, tools, limits or scope, update the relevant specification before the code within the same change.
- Explain responsibilities, dependencies, state, external I/O, transitions, failures and design choices in `docs/ARCHITECTURE.md`.
- Document setup, environment variables, startup, formatting, tests, dependency updates and typical changes in `docs/DEVELOPMENT.md`. Use commands that work with the current layout.
- Document trust boundaries, data flow, implemented controls, known risks and prerequisites for shared deployment in `docs/SECURITY.md`.
- Record current decisions, completed work, open questions and future tasks in `docs/PROJECT_HANDOFF.md`. Update its checklist when work finishes.
- Keep dated audits and evaluations under `docs/reports/` and identify the commit evaluated. Include only current specifications and reports relevant to the current release candidate in the public repository. Exclude obsolete work records.
- Link to the document that owns each detail. Make public scenarios entirely fictional, including names, organizations, projects and numbers. Do not adapt private information or real organizational situations.
- Update the README, relevant specification and related guides with changes to structure, roles, models or providers, paths, environment variables, endpoints and commands.
- Match Mermaid diagrams, tables and directory examples to the implementation. List only paths needed to explain responsibilities. Check relative links, old names, removed entry points and obsolete providers or roles.

## Implementation and checks

Preserve existing responsibilities and data contracts. Determine the directory and module responsible for each change, main callers, state boundaries, external I/O and test scope. Change only the affected parts and explain why any new file needs a separate home.

### Boundaries and abstractions

- Introduce abstractions for a contract, invariant, external I/O, resource lifecycle, trust or test boundary, or to remove meaningful duplication. Avoid speculative interfaces, factories and wrappers.
- Assign one owner to each shared type, constant, contract and invariant. Import directly from that module. Avoid convenience re-exports. Give migration aliases a removal condition and remove them after caller migration.
- Create and release long-lived network, database, file, worker and client resources at the composition root or in the framework lifecycle. Pass them explicitly to handlers and transports. Keep module imports free of such allocations.
- Define distinct contracts for requests, internal state and public responses or read models. Expose only the necessary fields through REST, SSE, artifacts and UI. Never pass an internal mutable dictionary through these boundaries.
- For changes to state or API contracts update specifications, OpenAPI response models, frontend types and serialization tests together. Add tests to detect drift between corresponding contracts.
- After implementation review placement, cohesion, dependencies, duplicated invariants and testability of the affected modules and callers. Choose `KEEP`, `MERGE` or `SPLIT`. Restructure only for specific problems, updating imports, tests and documentation together. Explain the reason and impact, including the reason for keeping the current structure when applicable.
- Treat module length as a weak signal of complexity. Under 300 lines is typical and 300–500 is acceptable for a cohesive module. At 500–700, check responsibilities when branches, dependencies, state or reasons for change multiply. At 700–1000, weigh natural boundaries against the cost of moving between files. Consider splitting above 1000 unless there is a reason to keep a single algorithm, generated code or declarative data together. Never split a module or report a finding based on length alone.
- Split by independent reasons for change such as agent roles, orchestration, contracts, provider and database I/O, persistence, state transitions, presentation, dependencies, lifecycles, security and tests. Keep related workflow and state updates together. Avoid forwarding modules and one-off factories, interfaces and wrappers.
- Explain findings in terms of readability, coupling, cycles, test difficulty, duplicate invariants or change impact. File counts alone are insufficient. Enforce contracts with code and tests.

### Verification

- Use `./scripts/format_code.sh` to apply Ruff and Prettier after implementation. At initial setup use `./scripts/install_hooks.sh` to enable formatting and lint checks. The pre-commit hook only checks files so partial staging is preserved. Fix failures before committing and never bypass the hook.
- After Python changes, run at least Ruff, Pyright and unit tests. Use Ruff rules `D100` through `D107` to detect missing module, class, function and method docstrings.
- After React or TypeScript changes run `npm run lint`, `npm run typecheck`, `npm test` and `npm run build`. Check structural and style changes in real desktop and mobile browser layouts.
- Run `./scripts/check_security.sh` after dependency or security boundary changes and when reviewing publication readiness. Keep the CI security job independent of normal tests so a test failure cannot prevent the audit.

## Readability and Japanese prose

Use English entry points and cross-link separate Japanese guides. Compare conditions, numbers and limits. For state transitions, identify the specification section, implementing code and decisions made by users. Name the reference and editing locations. Report unverified update or conflict procedures.

Apply this review to workflows, state transitions, REST, SSE, SQLite and specifications. Preserve Human Checkpoints and the boundaries of public read models.

### Code review

- Distinguish a stop request from a completed stop, resumption from rerunning, and persistence from notification. Describe side effects and partial success explicitly in names, comments and tests.
- Trace types, callers, callees, specifications and tests before reporting misleading names or redundant guards. Types and successful runs alone cannot justify removing checks on model output, tool results, REST input, SSE reconnection or restored checkpoints. Preserve fallback behavior and incomplete states.
- Report unknown reasons for thresholds, caps, retries and fallbacks without inventing explanations.
- Check names, comments, test descriptions and complex expressions against behavior. Review branches, variable lifetimes, responsibility boundaries and test setup as needed. Keep clear short expressions and guards.
- Avoid repeating formatter, lint and type diagnostics. During review keep code unchanged and identify the evidence and likely failure or misunderstanding. Put unknowns under `Areas not verified` and preferences under optional suggestions.

### Editing Japanese

Preserve claims, conditions, exceptions, negation, quantities, order, comparisons, certainty and tense. Keep permission, ability, obligation and guarantee distinct. Distinguish completed, current and planned behavior.

Avoid inventing actors, causes, owners, values or intentions. Explain inputs, operations, outputs and conditions concretely. Report unresolved questions outside the reader-facing text. Keep established terms, equations, identifiers, quotations, register, required headings, meaningful punctuation, reasoning, derivations, examples and constraints. Avoid mechanical substitutions and sentence-length targets.

Compare the revised text with the original, supporting material and diff. Check links and headings. Preserve local formatting and comment conventions and the scope of verified guarantees.

See the [readability article](https://qiita.com/ZHAOJIAYI/items/cac18ca08732455c0f7d) and [pinned yomiyasu 2.5.0 revision](https://github.com/nanaism/yomiyasu/blob/8394e099486aaa2e28cf89992e46f5ebe5ed839d/skills/yomiyasu/SKILL.md). Review upstream changes before adoption. Keep external scripts, permissions and full skill text out of this project.

### Stop hook

Codex and Claude Code register `scripts/agent_review_stop.py` in `.codex/hooks.json` and `.claude/settings.json`. On the first Stop event, review only this session's changes and proposed answer. Do not repeat when `stop_hook_active` is true. This is a reminder. It provides neither independent review nor automatic verification of meaning.

Do not launch upstream checks, bulk reads, automatic edits, conversation logging, another agent or external transmission for this step. Keep existing Git hooks and verification steps. Reopen the project and trust new or modified Codex hooks under `/hooks` or Settings > Hooks before expecting them to run. Reopen Claude Code and confirm registration under `/hooks`.

## Explaining decisions

Before substantial changes, record the purpose, exclusions, expected behavior, failures and acceptance criteria in the existing specification, issue or work record. Investigate available evidence and ask only about consequential unresolved choices, giving a recommendation and impact.

Lead from the [specification index](specs/README.md) to [architecture](docs/ARCHITECTURE.md), the [development guide](docs/DEVELOPMENT.md), code and tests. Link to detailed procedures. Give each major decision a heading or ID, rationale, alternatives, conditions and supported consequences. Trace Human Checkpoints, stopping and resumption, internal state, public responses, REST, SSE, partial failures and verification conditions. Leave undocumented reasons unverified.

Identify files and checks in the plan. Compare actual changes with that plan, update explanations with the implementation and report limitations. Help the owner explain the design without assuming understanding. Keep small changes brief. Avoid imposing HTML, long plans, extra hierarchies or fixed review counts. Preserve independent review, permission, publication and commit requirements. Do not automatically add agents or external skills. See [the article on understanding AI-assisted development](https://zenn.dev/avaintelligence/articles/dont-outsource-understanding-to-ai).

## Browser and runtime

Prefer React and TypeScript with explicit API contracts for interactive pages. Evaluate the existing design, user actions, state, figures, tables, failures, checks and deployment before choosing a UI. Do not choose Streamlit by default or base this choice on ease of prototyping alone. Document APIs and necessary persistence without adding unneeded databases or cloud services.

Follow Modern Web Guidance and check types, API contracts, builds and real browser interactions and layout. Preserve React, TypeScript, FastAPI, REST, SSE, SQLite and the specifications. Keep the UI aligned with Human Checkpoints, budgets, stopping and reconnection contracts. Follow the existing security conditions for shared deployments.

## Data changes

When changing acquisition, transformation or storage, follow the [data engineering procedure](docs/DATA_ENGINEERING_PRACTICE.md). Check input versions, granularity, keys, reruns, partial failures, reads of completed results and recovery criteria against the contracts with synthetic inputs in temporary storage. Distinguish automated tests from operations on real data or external APIs. Preserve publication, cost and commit approvals.
