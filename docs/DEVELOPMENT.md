# Development

[日本語](ja/DEVELOPMENT.md) · [Architecture](ARCHITECTURE.md) · [Security](SECURITY.md)

## Setup

Use Python 3.13, uv and Node.js 22.22.2. The live app also needs a server-side OpenAI API key. Follow the [installation instructions](../README.md#run-a-live-discussion) for a fresh checkout. To run the demo without a key, use the [static build](../README.md#run-the-scripted-demo-locally).

| Variable | Default | Role |
| --- | --- | --- |
| `OPENAI_API_KEY` | Unset | SDK authentication on the server |
| `OPENAI_MODEL` | `gpt-6.1-sol` | Initial model choice |
| `OPENAI_REASONING_EFFORT` | `low` | One of `none`, `low` or `medium` |
| `OPENAI_VERBOSITY` | `medium` | Response verbosity |
| `OPENAI_STORE_RESPONSES` | `false` | Request storage of response objects |
| `APP_PORT` | `8000` | Loopback port shared with the development proxy |
| `APP_DB_PATH` | `.data/multi-agent-deliberation.sqlite3` | Session snapshots and graph checkpoints |

Use the root `.env` file for local settings. Never put secrets in Vite variables. Run `uv run --locked python -m backend` in one terminal and `npm --prefix frontend run dev` in another for live frontend updates. For one local server, run `npm --prefix frontend run build` first, then start the backend. Check [the API schema](http://127.0.0.1:8000/api/docs) on the configured port.

## Verification

From the repository root, run

```sh
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pyright
uv run --locked python -m unittest discover -v
uv run --locked python -m compileall -q backend agents deliberation evaluation llm services utils tests cli.py settings.py
uv pip check --python .venv/bin/python
./scripts/check_security.sh
```

In `frontend/`, run

```sh
npm run format:check
npm run lint
npm run typecheck
npm test
npm run build
npm run build:demo
npm run check:build-boundary
npx playwright install chromium
npm run test:e2e
```

The build check separates the live client from the standalone demo. Playwright exercises the scripted states on desktop and mobile and checks accessibility with axe. These tests do not establish the quality of a live recommendation. Use `uv run --locked python -m evaluation.trace_quality trace.json` to inspect a saved run without further model calls.

## Changing the workflow

- Start with the [specifications](../specs/README.md). Trace the request from the browser through the public schema, session manager and graph. Review dependencies, state ownership, trust boundaries and failure behavior before editing and again after reviewing the diff.
- For a new review perspective, check the registry in `deliberation/roles.py`, selection rules, review results, missing-review handling, record and tests. For routing changes, exercise both checkpoints, run limits and restart behavior.
- For a new external tool, specify the data it receives, permissions, request limits, failures, citation policy and tests before making calls. Keep model output separate from executable instructions.
- Pydantic can use class docstrings as schema descriptions. Keep the Japanese descriptions sent to the model in `model_config` on the agent output classes and the fixed comparison schemas. Check `model_json_schema()` after editing these classes so documentation changes preserve the experimental inputs.
- Keep Python docstrings and explanatory comments in English. Explain TypeScript exports and important hooks and components. Keep source comments out of prompt templates.
- Run `./scripts/format_code.sh` for automatic formatting. Review manifest and lockfile changes together. Run the dependency checks and inspect the resulting diff.

Register a perspective with a distinct mandate and test its ID through the brief API and frontend picker. For routing, update [the workflow specification](../specs/WORKFLOW_SPEC.md) first, edit the pure routing functions in `deliberation/workflow.py` and add regression tests for budgets and checkpoints. Limit each external tool to one agent, normalize its results as untrusted input and make its sources or results auditable in the interface and Decision Record.

## Module review

Review [AGENTS.md](../AGENTS.md) before implementation. For each change, identify the owning directory and module, callers and tests. Check who owns shared contracts, how public responses differ from internal state and where long-lived resources start and stop. Choose a boundary based on state, external I/O, lifecycle, security, testability and reasons to change. Keep related workflows together and introduce abstractions only for current contracts or real duplication.

After the change, consider `KEEP`, `MERGE` or `SPLIT` for affected modules and callers. Restructure only for concrete problems such as cycles, repeated invariants, excessive parameter passing, mixed responsibilities or difficult tests. Line count alone is insufficient. A contract, provider, persistence or trust boundary may justify a module with one consumer. Consider merging wrappers or forwarding modules without a clear responsibility. Synchronize specifications, response models, frontend types and serialization tests for API or state changes. Update imports, tests, directory examples and architecture when restructuring and explain the decision in the completion report.

## Local setup and checks in detail

To use an explicitly named environment and install the check-only pre-commit hook on a fresh checkout, run

```bash
uv venv --python 3.13 --prompt multi-agent-deliberation .venv
source .venv/bin/activate
uv sync --locked
cd frontend
npm ci
cd ..
cp .env.example .env
./scripts/install_hooks.sh
```

On Windows PowerShell, create and activate the environment with

```powershell
uv venv --python 3.13 --prompt multi-agent-deliberation .venv
.\.venv\Scripts\Activate.ps1
uv sync --locked
```

Fix formatting or lint errors before committing. Do not bypass the hook. Keep the key in the server process environment, outside arguments, the frontend and LangGraph state. Review file permissions and deletion procedures before saving input, prompts and results to SQLite.

From `frontend/`, `npm run dev:demo` serves a fixture-only demo at [port 4173](http://127.0.0.1:4173) without `.env` or an API key. The live and demo builds write to `frontend/dist` and `frontend/dist-demo` respectively. FastAPI serves only the former. End-to-end tests use the built demo through Vite preview. For interface or CSS changes, inspect desktop and mobile layouts, overflow, interaction and console errors in real browsers as well.

For Python dependencies, edit `pyproject.toml`, run `uv lock` and then `uv sync --locked`. For frontend changes, edit `frontend/package.json` and run `npm install` there to update `package-lock.json`. Repeat the normal checks and `./scripts/check_security.sh`.

Tests use fixed fixtures for schemas, prompt formatting, state initialization, routing, fallback, citations, checkpoints, SSE, artifacts and frontend contracts. The GitHub Actions `quality` workflow runs static checks, unit tests and the frontend build without a key. Check costs and outgoing data before explicit live evaluation of model availability, permissions, billing, search quality and network latency. See the [evaluation rubric](../evaluation/README.md), [SQL policy](SQL_STYLE.md) and [session recovery notes](DATA_ENGINEERING_PRACTICE.md).
