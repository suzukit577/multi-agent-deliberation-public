# セッションの保存・再起動・復旧

[English](../DATA_ENGINEERING_PRACTICE.md) · [文書一覧](index.md)

## 保存するものと所有者

画面表示用のスナップショットは `backend/session_store.py` の `SessionStore` が保存する。処理の再開に使うチェックポイントは LangGraph の SQLite checkpointer が管理する。詳細な状態遷移は [仕様入口](specs/README.md)、DB と日時は [SQL 規約](SQL_STYLE.md)、起動・保存先は [開発手順](DEVELOPMENT.md)を参照する。

snapshot の1行は session ID ごとの最新状態である。JSON に schema version、入力、状態、message、介入履歴、次 node、sequence、作成・更新日時を保存し、同じ ID は upsert する。lock、event、生成途中の token 差分は永続化しない。snapshot と checkpoint は別 connection で保存され、両者を一つの transaction として扱わない。

入力や prompt を含むため DB は入力と同じ機密区分で扱う。[セキュリティ](SECURITY.md)の loopback・権限・外部送信境界を維持し、破損調査でも payload を公開ログへ貼らない。

## 再保存と復元の条件

- 同じ session を再保存しても行数は増えず、最新の snapshot を読み戻す。更新順序の競合解決や履歴版管理を提供する契約ではない。
- JSON 化に失敗した保存は DB の更新前に停止し、保存済み状態を保持する。再試行できることと未保存状態が残ることを区別する。
- 確認待ち・終了状態は復元する。実行途中の状態は再起動時に `failed` として保存し、自動でモデルを再呼出ししない。
- 壊れた JSON・未知 schema 等は該当行を保全して読み飛ばし、ほかの session の復元を続ける。画面にないことを削除済みと解釈しない。

## 復旧と検証

1. 対象 session ID と状態を確認する。snapshot と checkpoint の対応を調べるまで、どちらか片方だけを削除・編集しない。
2. 書込みを停止して DB を保全する。WAL を含め整合した SQLite backup を取得し、原本上で障害実験をしない。
3. コピーで schema・JSON・checkpoint の読取りを確認する。未知版の自動変換や部分 snapshot からの強制再開は行わない。
4. 正常な確認待ち session の復元と、失敗した session の表示を確認する。再実行は別のモデル呼出しになり得るため、既存の結果と費用を確認する。

```sh
uv run --locked python -m unittest tests.test_session_store -v
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright
uv run --locked python -m unittest discover -v
```

一時 DB で同一 ID の更新、保存前の例外、破損行の分離、再起動時の状態変換、checkpoint の再接続を検証する。電源断や複数利用者の同時更新、実 API による再開は対象外である。

理解確認では「表示用 snapshot と checkpoint の違い」「画面に復元されない行の扱い」「実行途中を自動再開しない条件」を説明する。本人の回答を得るまでは理解確認済みと記録しない。
