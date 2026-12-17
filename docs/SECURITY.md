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
