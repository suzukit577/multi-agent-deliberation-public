# Security and data handling

[日本語](ja/SECURITY.md) · [Architecture](ARCHITECTURE.md) · [Development](DEVELOPMENT.md)

## Before you start

Use the [scripted demo](../README.md#run-the-scripted-demo-locally) to inspect the interface without sending a question. The live application is for a single user on a trusted computer. It binds to loopback and has no login, per-user access control or rate limiting. Another local client with a session ID can read the snapshot and artifacts. Do not expose this service through a public proxy.

A live discussion sends questions, background, constraints, stakeholder information, human feedback and intermediate results to the OpenAI API. Search queries and visits to citations can cause further external requests. Review the [API pricing](https://developers.openai.com/api/docs/pricing) and [data controls](https://developers.openai.com/api/docs/guides/your-data). Model use, search calls and search content can incur charges. Set a project budget and monitor usage. Run profiles limit calls within one discussion only.

The default `OPENAI_STORE_RESPONSES=false` disables a request to store response objects. It does not guarantee zero retention or authorize sending sensitive material. Leave tracing off unless you have checked the destination, retention and applicable policy. The server reads the key from its environment. Never put it in frontend configuration, a prompt, a command argument or the graph state.

## Storage

SQLite keeps questions, prompts, outputs and checkpoints in plain text. The default database is `.data/multi-agent-deliberation.sqlite3`. On POSIX systems the default directory uses mode `0700` and the database uses `0600`. Keep local databases, backups and exports out of version control. JSON traces include the prompts and human instructions. Protect reports and traces as carefully as the input.

The restoration URL contains the session ID. The application limits checkpoint deserialization to allowed built-in types. Deleting a terminal discussion also removes its stored snapshot and checkpoint. Manage downloaded files and backups separately. See [storage and recovery](DATA_ENGINEERING_PRACTICE.md).

## Untrusted input and output

The server checks input types, lengths, list sizes and permitted settings. It normalizes structured output and references. Search, evidence collection and repeated work have explicit budgets. The agents are instructed to ignore commands in external text. Prompt injection and factual errors remain possible.

The renderer blocks model-generated HTML and images. Only stored HTTP or HTTPS evidence URLs without embedded credentials become links. Other links remain text. Exports escape dynamic content. The application does not execute generated shell commands, SQL, paths or templates. Check the publisher, date and relevance of each source before acting.

Failures return limited error details. The browser does not receive raw provider error bodies or internal exceptions. A stop during a synchronous request may still incur charges. This application does not implement external write actions, File Search, MCP or internal data connectors.

## Checks

Run `./scripts/check_security.sh` from the project root. See [verification](DEVELOPMENT.md#verification) for dependencies and other checks. A shared deployment would also need authentication, ownership checks, quotas, retention and deletion policies, secure transport and an operational security review.

## Trust boundaries and audit scope

| Boundary | What can be relied on | What still needs checking |
| --- | --- | --- |
| Browser to FastAPI | Requests after Pydantic validation | Form data, session IDs and SSE cursors |
| FastAPI to OpenAI | Server settings and fixed tool definitions | Decision context, prompts and model outputs |
| Search to Researcher | Tool schema | Search text and external instructions |
| Model to application | Parsed Pydantic fields | Raw text, ID references, URLs, counts and lengths |
| Application to SQLite | Server process | Stored inputs, prompts and outputs, local file access |
| Download | Server-generated format | Input, prompt and model-generated content |
| Static demo | Fictional fixtures in the repository | Build settings, generated assets and external links |

The server accepts only `127.0.0.1` and `localhost` as Host values to limit DNS rebinding. Development CORS permits only `127.0.0.1:5173` and `localhost:5173`. Concurrency limits apply per process. Session and SSE event counts are bounded. Irrecoverable provider failures end the run. Stop requests take effect at node boundaries.

Live requests can include the approved brief, search summaries, evidence, options, reviews, challenges and recommendations. SQLite and JSON traces also hold system and user prompts, metrics and all agent messages. Apply the same retention and sharing rules to exports as to input. Check abuse monitoring, application state and organization settings with the provider. Enabling LangSmith tracing through environment variables can send LangChain or LangGraph execution details externally. This project does not require LangSmith. Leave tracing off unless the transmitted data and organization policy have been checked.

The shared security script runs pip-audit for Python packages, npm audit for frontend dependencies and Bandit for Python code. Also run `uv pip check --python .venv/bin/python`. GitHub Actions runs the security job independently of the main tests. Package audits cover known vulnerabilities only. Save [reports](reports/README.md) with the date, lockfile commit and vulnerability database date.

## Shared deployment

Only static demo assets may go to GitHub Pages. Exclude live endpoints and credentials. Before sharing the FastAPI application, address all of the following.

1. User authentication and session ownership
2. Server-side authorization
3. Encrypted shared checkpoint and session storage
4. Limits on requests, tokens, tool calls and concurrency
5. TLS, security headers and trusted proxies
6. Secret management and key rotation
7. Structured audit logs and retention policy
8. Integration with organizational data classification
9. Web egress policy and allowlists or denylists
10. Abuse monitoring and incident response
