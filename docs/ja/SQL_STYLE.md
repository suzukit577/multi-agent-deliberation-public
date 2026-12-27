# SQLコーディング規約

[English](../SQL_STYLE.md) · [文書一覧](index.md)

## 目的

Python標準`sqlite3`とLangGraph SQLite checkpointerを安全に使い、SQLの構造、実行時の値、session snapshot、日時、transaction、機密区分をreviewできる状態に保つ。この文書をMulti-Agent Deliberationのproject-local SQL profileとする。

## 適用範囲

- `backend/session_store.py`のsession snapshot用SQLite。
- `langgraph-checkpoint-sqlite`が管理するcheckpoint。
- SQLiteの挙動と保存境界を確認するtest。

アプリケーションが管理する`discussion_sessions`と、外部ライブラリが管理するチェックポイントのスキーマを区別する。アプリケーションからLangGraphの内部テーブルを直接更新しない。

## Parameter binding

実行時に決まる値はSQL文字列へ補間せず、`?`placeholderとparameter sequenceを使う。

```python
query_delete_session = "DELETE FROM discussion_sessions WHERE id = ?;"
connection.execute(query_delete_session, (session_id,))
```

- f-string、`str.format()`、文字列結合、`%`演算で値をSQLへ埋め込まない。
- Table名、column名、sort direction、operatorはplaceholderへbindできない。固定SQLを選ぶか、code内のallowlistから写像する。
- 複数行または再利用するSQLは、役割が分かる`query_<動作>_<対象>`へ格納する。
- 固定した短い`PRAGMA`とtransaction制御文は直接実行できるが、実行時dataを含めない。
- SQL全文やparameterをlogへ出さない。Session IDだけでも他の情報と結合できる場合は必要最小限にする。

`tests/test_sql_policy.py`は、`execute()`、`executemany()`、`executescript()`へf-string、連結、format call等で作ったSQLを渡す変更と、parameterのない`?`placeholderを検出する。Identifier、row grain、transactionの意味はreviewでも確認する。

## Schemaと保存単位

`discussion_sessions`の一行は一つのdiscussion session snapshotを表し、`id`をprimary keyとする。`payload`は表示と再開判断に必要なJSON snapshotであり、eventごとの正規化tableではない。

- `updated_at`はUTCのtimezone-aware `datetime`をISO 8601文字列として保存する。
- `payload`内の`schema_version`を検査し、未知versionを推測して復元しない。
- 実行途中のsessionはserver再起動後に自動再開せず、保存内容を残したまま失敗状態へ移す。
- Schema変更では既存snapshotの扱い、migrationまたは明示的な破棄条件、restart testを同時に定める。
- `SELECT *`を新規SQLへ追加せず、復元contractに必要なcolumnを明示する。

## Transaction、connection、concurrency

- Saveとdeleteはapplication invariantに対応する短いtransactionとする。
- Transaction中にOpenAI API、Web検索、長時間処理を行わない。
- Shared connectionは`RLock`の境界内で使用する。Lockの外へcursorや未確定transactionを持ち出さない。
- Session storeとLangGraph checkpointerは別connectionを使うため、WALと30秒timeoutを前提とする。複数processまたはmulti-userへ拡張するときはSQLite前提を再評価する。
- Close後に新しいI/Oを開始しない。Error時に一部だけ更新された状態を成功として返さない。

## SecurityとGit境界

SQLiteには質問、背景、prompt、agent output、人間の指示、checkpointが含まれる。Database fileと`-wal`／`-shm`には入力と同じ機密区分、保持期間、共有範囲を適用する。

- 保存先はserver側の`APP_DB_PATH`だけで決め、browser inputからpathを受け取らない。
- POSIXではdatabase fileを`0600`へ制限する。
- `.data/`をGit管理へ追加しない。
- API key、Authorization header、未加工provider objectを保存しない。

## Review checklist

1. SQLと実行時の値が分離されているか。
2. Session snapshotとLangGraph checkpointのownershipが分かれているか。
3. Transactionとlockが同じapplication invariantを保護するか。
4. 日時とschema versionを復元時に検証するか。
5. SQLite、trace、logから入力やpromptを公開しないか。
6. Restart、破損row、unknown version、concurrent accessをtestしているか。

## 参考仕様

- [Python `sqlite3`](https://docs.python.org/3/library/sqlite3.html)
- [Python Database API Specification v2.0](https://peps.python.org/pep-0249/)
- [SQLite Transaction](https://www.sqlite.org/lang_transaction.html)
