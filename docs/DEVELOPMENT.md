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
- Keep Python docstrings and explanatory comments in Japanese. Explain TypeScript exports and important hooks and components. Keep source comments out of prompt templates.
- Run `./scripts/format_code.sh` for automatic formatting. Review manifest and lockfile changes together. Run the dependency checks and inspect the resulting diff.

For detailed change procedures see the [Japanese development guide](ja/DEVELOPMENT.md), [SQL policy](SQL_STYLE.md) and [session recovery notes](DATA_ENGINEERING_PRACTICE.md).
