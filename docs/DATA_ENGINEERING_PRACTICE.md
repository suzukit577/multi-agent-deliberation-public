# Session storage, restart and recovery

[日本語](ja/DATA_ENGINEERING_PRACTICE.md) · [Documentation](README.md)

## What the application saves

`SessionStore` in `backend/session_store.py` saves snapshots for display. The LangGraph SQLite checkpointer manages checkpoints for resuming execution. See the [specifications](../specs/README.md) for state transitions, the [SQL guide](SQL_STYLE.md) for storage and timestamps, and the [development guide](DEVELOPMENT.md) for startup and file locations.

Each snapshot row holds the latest state for one session ID. The JSON contains the schema version, input, state, messages, intervention history, next node, sequence and creation and update times. Saving the same ID performs an upsert. Locks, events and partial token deltas are transient. Snapshots and checkpoints use separate connections and do not share a transaction.

The database contains input and prompts. Give it the same sensitivity classification as the input. Follow the [security guide](SECURITY.md) for loopback access, permissions and external transfers. Never paste payloads into public logs, even when investigating corruption.

## Saving again and restoring

- Saving a session again leaves the row count unchanged. Reads return the latest snapshot. The contract provides neither write-order conflict resolution nor version history.
- JSON serialization errors stop the save before the database update, preserving the saved state. A retry is possible, but unsaved changes may be lost.
- Restore waiting and terminal sessions. On restart, save interrupted runs as `failed` without calling the model again.
- Preserve and skip rows with malformed JSON, unknown schemas or similar problems. Continue restoring other sessions. A row absent from the interface may still exist.

## Recovery and verification

1. Check the affected session ID and state. Before editing or deleting either the snapshot or the checkpoint alone, establish how the two correspond.
2. Stop writes and preserve the database. Take a consistent SQLite backup including the WAL. Do not test failures on the original.
3. Check that the schema, JSON and checkpoints are readable on a copy. Do not convert unknown versions automatically or force a resume from a partial snapshot.
4. Verify that valid waiting sessions return and failed sessions appear. Check existing results and costs before rerunning, since a new model call may follow.

```sh
uv run --locked python -m unittest tests.test_session_store -v
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright
uv run --locked python -m unittest discover -v
```

Tests use a temporary database to check updates to one ID, exceptions before saving, isolation of corrupt rows, state transitions on restart and checkpoint reconnection. They omit power loss, concurrent updates by multiple users and resumption with a live API.

For a comprehension check, ask the participant to explain how display snapshots differ from checkpoints, what happens to rows missing from the restored interface and when execution cannot resume automatically. Wait for their answer before recording that they understand.
