# HTTP API Specification

[English](../../../specs/API_SPEC.md) · [文書一覧](../index.md)

## 1. Scope

Multi-Agent DeliberationのHTTP APIは`/api/v1`を基底pathとする。議論と人間介入をresourceとして扱い、進捗通知だけをServer-Sent Eventsで補完する。

画面は REST snapshot から復元し、SSE eventへ完全なstateを複製しない。

## 2. Resources

| Method | Path | Success | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/api/v1/health` | `200` | process healthを取得 |
| `GET` | `/api/v1/config` | `200` | 公開可能なruntime設定を取得 |
| `POST` | `/api/v1/discussions` | `202` | 非同期の熟議resourceを作成 |
| `GET` | `/api/v1/discussions/{id}` | `200` | 最新snapshotを取得 |
| `DELETE` | `/api/v1/discussions/{id}` | `204` | terminalな熟議resourceを削除 |
| `POST` | `/api/v1/discussions/{id}/interventions` | `202` | Human Checkpoint入力または停止要求を作成 |
| `GET` | `/api/v1/discussions/{id}/events` | `200` | event ID付きSSEを購読 |
| `GET` | `/api/v1/discussions/{id}/report` | `200` | Decision RecordのMarkdown表現を取得 |
| `GET` | `/api/v1/discussions/{id}/trace` | `200` | 実行traceのJSON表現を取得 |

`POST /discussions`は処理完了を待たないため`202 Accepted`を返し、`Location`に作成済みdiscussionのURLを設定する。介入後も後続agentが非同期実行されるため、介入作成は`202 Accepted`とし、`Location`は更新対象discussionを示す。

## 3. Snapshot Contract

Discussion snapshotは、session status、型付きstate read model、確定済みAgent message、介入履歴、現在のHuman Checkpoint、生成中表示、メトリクスを返す。LangGraphの内部stateへfieldを追加しても自動では公開せず、API read modelとFrontend型を同じ変更で更新する。

- `state`はDecision Brief、Research Backlog、Evidence、Options、Feedback、Turn、Issue Ledger、Issue Audit、Synthesis、Decision Recordを型付きfieldとして公開する
- `messages`はrole、cycle、表示内容、実prompt、メトリクス、構造化raw outputを持つ
- `interrupt_value`は`kind`をdiscriminatorとするBriefまたはDecision checkpointとする
- `active_output`は生成中の一時表示であり、確定stateや永続messageの代替にしない
- `evaluations`は専門視点ごとの取得状態を持ち、`final_report`は未解決論点ID、未完了調査ID、warning、未取得レビュー視点IDを監査fieldとして公開する
- OpenAPI schemaをBackendとFrontend間の公開契約として利用する

## 4. Intervention Contract

`POST /api/v1/discussions/{id}/interventions`は`type`をdiscriminatorとする。

| Type | Data | Allowed status |
| :--- | :--- | :--- |
| `brief_submission` | `brief` | `waiting_brief` |
| `decision_submission` | `action: accept` または `action: continue`、`feedback`、`target_issue_ids` | `waiting_decision` |
| `stop_request` | 追加dataなし | terminal以外 |

受理した介入は`id`、`type`、`created_at`、`data`を付けてdiscussion snapshotとtraceへ保存する。状態に合わない介入と二重送信は`409 Conflict`にする。

`target_issue_ids`は任意の文字列配列とする。`continue`時は現在stateに存在する`open`論点だけを受理し、未知または解決済みのIDを`422 Unprocessable Entity`相当の実行設定エラーとして拒否する。`accept`時は最終補足と関連論点を監査履歴へ残すため同じfieldを利用できる。

## 5. Error and Validation Contract

- 存在しないdiscussionは`404 Not Found`
- 現在状態で受理できない操作は`409 Conflict`
- request schemaまたは実行設定の不備は`422 Unprocessable Entity`
- request schemaに存在しないfieldと未登録の実行モード・推論強度は`422 Unprocessable Entity`
- 内部例外、API key、provider response本文を公開errorへ含めない
- `DELETE`成功時はresponse bodyを返さず、SQLite上のsession snapshotとcheckpointも削除する
- Markdown由来のリンクは保存済みEvidence URLだけを遷移可能にし、それ以外のLLM生成URLは文字列として表示する

## 6. SSE Contract

SSEはREST resourceの代替ではなく、snapshot再取得の契機と生成中差分を配信する補助channelである。

- event IDを単調増加させる
- 初回接続は`after`、再接続は`Last-Event-ID`を利用する
- 確定state変更後はFrontendがdiscussion snapshotを再取得する
- keep-aliveはcommentとして送り、不要なmessage eventを発生させない

## 7. Deliberate Omissions

localhost向け単一利用者仕様では、全discussionのcollection listingを公開しない。sessionはSQLiteへ永続化するが、認証・ownershipがないため、IDを知るsessionだけを取得できる契約を維持する。
