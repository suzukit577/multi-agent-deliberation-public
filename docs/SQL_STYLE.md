# SQLite conventions

[日本語](ja/SQL_STYLE.md) · [Documentation](README.md)

## Purpose

This guide defines the SQL conventions for Multi-Agent Deliberation. It covers safe use of Python’s standard `sqlite3` module and the LangGraph SQLite checkpointer. A reviewer should be able to inspect SQL structure, runtime values, snapshots, timestamps, transactions and sensitivity.

## Scope

- The SQLite session snapshots in `backend/session_store.py`
- Checkpoints managed by `langgraph-checkpoint-sqlite`
- Tests for SQLite behavior and persistence boundaries

The application owns `discussion_sessions`. LangGraph owns the checkpoint schema. Application code must never update LangGraph’s internal tables directly.

## Parameter binding

Pass runtime values as a sequence for `?` placeholders.

```python
query_delete_session = "DELETE FROM discussion_sessions WHERE id = ?;"
connection.execute(query_delete_session, (session_id,))
```

- Do not interpolate values using f-strings, `str.format()`, concatenation or `%`.
- Placeholders cannot bind table or column names, sort directions or operators. Choose fixed SQL or map through an allowlist in code.
- Store multiline or reusable statements under descriptive names such as `query_<action>_<target>`.
- Short fixed `PRAGMA` and transaction statements may run directly if they contain no runtime data.
- Keep full SQL and parameters out of logs. Minimize even session IDs when they can be linked to other information.

`tests/test_sql_policy.py` flags SQL constructed with f-strings, concatenation, formatting calls or similar expressions passed to `execute()`, `executemany()` or `executescript()`. It also detects `?` without parameters. Review identifiers, row granularity and transaction semantics manually.

## Schema and row granularity

One row of `discussion_sessions` holds one discussion snapshot, keyed by `id`. The JSON `payload` supports display and decisions about resuming. Events are not normalized into individual rows.

- Store `updated_at` as an ISO 8601 string from a timezone-aware UTC `datetime`.
- Check `schema_version` inside `payload`. Do not guess how to restore an unknown version.
- After a server restart, retain saved content and mark interrupted sessions as failed without resuming them automatically.
- When changing the schema, specify how to treat existing snapshots, define a migration or explicit discard conditions and add restart tests.
- List the columns the restore contract needs. Do not introduce `SELECT *`.

## Transactions, connections and concurrency

- Keep save and delete transactions short and align them with application invariants.
- Keep OpenAI calls, web searches and lengthy operations outside transactions.
- Use shared connections inside an `RLock`. Keep cursors and pending transactions inside the lock.
- The session store and LangGraph checkpointer use separate connections with WAL and a 30-second timeout. Reassess SQLite assumptions before moving to multiple processes or users.
- Do not start new I/O after close. Never report a partial update as successful after an error.

## Security and Git

SQLite stores questions, background, prompts, agent outputs, human instructions and checkpoints. Apply the same sensitivity, retention and sharing rules to the database, `-wal` and `-shm` files as to the input.

- Only the server-side `APP_DB_PATH` sets the path. Never accept a browser-supplied path.
- Restrict the database to `0600` on POSIX.
- Keep `.data/` out of Git.
- Do not store API keys, Authorization headers or raw provider objects.

## Review checklist

1. Are SQL statements separate from runtime values?
2. Do different components own session snapshots and LangGraph checkpoints?
3. Do transactions and locks protect the same invariant?
4. Does restoration validate timestamps and schema versions?
5. Could SQLite, traces or logs expose inputs or prompts?
6. Do tests cover restart, corrupt rows, unknown versions and concurrent access?

## References

- [Python `sqlite3`](https://docs.python.org/3/library/sqlite3.html)
- [Python Database API Specification v2.0](https://peps.python.org/pep-0249/)
- [SQLite Transaction](https://www.sqlite.org/lang_transaction.html)
