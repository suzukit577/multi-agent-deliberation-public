# Architecture

[English](../ARCHITECTURE.md) · [日本語版README](README.md)

## 1. Design Goals

Multi-Agent Deliberationでは、選択肢ごとに根拠と異論を記録し、調査や再検討で何が変わったかを追えるようにする。

- 調査、比較、反証、統合を異なる責務へ分離する。
- Evidence、選択肢、異論、推奨の参照関係を保持する。
- 人間が判断範囲と最終推奨を修正できる。
- 外部toolと再検討の回数をコード側で制限する。
- 実行中の観測性と、完了後の監査可能性を両立する。

## 2. System Boundaries

| Boundary | Responsibility |
| :--- | :--- |
| `frontend/src/` | 入力、Human Checkpoint、実行状況、Evidence、Decision Record |
| `backend/` | REST/SSE、型付きread model、session、SQLite永続化、worker、公開エラー、成果物配信 |
| `services/` | UI非依存の1ノード実行、interrupt再開、prompt表示契約 |
| `deliberation/` | state、role registry、LangGraph node、routing、budget |
| `agents/` | prompt構築、OpenAI呼び出し、schema、出力正規化 |
| `llm/` | OpenAI client生成とモデル固有設定 |
| `evaluation/` | 保存済みtraceの決定論的な構造品質評価 |
| `utils/` | 共通入力防御、メトリクス、成果物、静的資産読込 |

依存方向はFrontendからHTTP API、APIからapplication service、serviceからworkflowとagentへ向ける。agentからUIやHTTP sessionを参照しない。

## 3. State Model

後続のエージェントは、処理に必要な情報を LangGraph の state だけから取得する。RESTでは内部dictを直接公開せず、`backend/state_views.py`のread modelへ投影する。request schema、内部state、公開snapshotの変更理由を分離し、OpenAPIでFrontendが依存する構造を確認できるようにする。

Strategy、Evaluation、Challenge、Decision Record、Agent metrics、runtime configは入れ子を含めたPydantic modelとしてOpenAPIへ公開する。Frontend型は責務別の`domain/deliberation.ts`と`domain/runtime.ts`から直接参照する。OpenAPIからの自動生成は未導入のため、公開契約変更時はBackend model、Frontend型、OpenAPI回帰テストを同じ変更で更新する。

| Object | Contents |
| :--- | :--- |
| Intake | 質問、背景、ユーザー制約、関係者、実行設定 |
| Decision Brief | 意思決定、範囲、成果物、成功状態、判断基準、調査質問、専門視点 |
| Human Directives | 指示ID、入力種別、本文、対象論点ID、作成cycle |
| Research Backlog | 調査要求ID、質問、優先度、状態、関連Feedback・論点・Evidence ID |
| Evidence | ID、タイトル、URL、domain、関連主張、調査要求ID、調査pass、取得時刻 |
| Options | ID、要約、利点、欠点、成立条件、Evidence ID |
| Evaluations | 専門視点、取得状態、支持案、評価、懸念、条件、Evidence不足 |
| Challenge | 妥当な点、重大な反論、未検証前提、失敗シナリオ、修正要求 |
| Feedback Items | 安定ID、cycle、提起元、分類、重要度、修正要否、対象案・Evidence、提起元Turn |
| Deliberation Turns | 発言ID、cycle、発言者、宛先、複数の返信先、Feedback・論点・調査要求・Evidence参照、表示用要約 |
| Issue Ledger | 安定ID、判断基準、優先度、状態、対象案、解決内容、Evidence ID |
| Issue Audit | 判断基準ごとの網羅状況、重複・明瞭性警告、監査状態 |
| Synthesis | 推奨案、根拠、合意、トレードオフ、未解決事項、再調査判定 |
| Decision Record | 最終推奨、比較理由、Evidence、異論、リスク、残課題、実行項目、未解決論点ID、未完了調査ID、警告、未取得レビュー視点ID |

表示用message historyとpromptはsession snapshotとしてSQLiteへ保存する。`Feedback Items`、`Deliberation Turns`、`Human Directives`、`Research Backlog`もLangGraph stateとsession snapshotへ保存する。`Deliberation Turns`はagent間の発言と返信関係を最大48件だけ保持する。後続agentの入力へ履歴全文を再挿入せず、構造化stateと応答に必要な現在cycleの発言だけを渡して文脈の重複と無制限な増加を避ける。追加指示は最新を明示的な最優先条件、過去3件を矛盾しない継続条件として渡す。

Frontendは同じREST snapshotを、agentの議論を読む主領域と、判断状態・ユーザー操作をまとめた右側コンソールの2ペインへ投影する。主領域は返信関係を持つTurnを表示し、生成中のSSE差分は折りたたまずに逐次表示する。実prompt、生の構造化出力、token、処理時間は監査用の詳細表示へ分離する。右側コンソールはsession status、Human Checkpoint、推奨の要約を先に示し、Brief・Human Directives・Issue Ledger・Research Backlog・Options・Evidence・metricsを段階的に開示する。表示用に別stateを複製せず、狭い画面では操作、議論、補助的な判断詳細の順に置くことで、状態間の不整合と操作の見落としを避ける。

## 4. Workflow Control

FacilitatorのBrief生成後と推奨統合後にLangGraph `interrupt()`を置く。LLM呼び出しとinterruptを同じ再開単位にしないことで、Human Checkpoint再開時の重複生成を避ける。

初回Synthesisはレビューと反証から最大3件の重要論点を登録する。各論点はDecision Briefの判断基準へひも付け、同じ原因・判断・対応を持つ指摘は統合する。Review PanelとChallengerの指摘はFeedback IDへ正規化し、`high`または`medium`かつ修正必須の項目だけをStrategist Responseへ渡す。Strategistは複数の提起元TurnへFeedback ID単位で回答し、コード側は未回答IDと不正な参照を検出する。追加の検証LLMは呼ばない。次サイクルではStrategistが論点別の対応と変更差分を返し、Challengerが解消状態を検証する。Facilitatorは既存IDを維持して`open`、`resolved`、`accepted_risk`を更新する。

Decision Checkpointの追加検討では、人が`open`論点を任意に選択できる。APIはIDを現在の台帳へ照合し、指示、対象論点ID、Human Turn、介入履歴を同じcheckpointへ保存する。追加指示は上書きせず履歴化して全agentへ渡し、対象論点にEvidenceがなければ高優先度の調査要求へ変換する。

Facilitatorは同時に、各判断基準を`tracked`、`clear`、`uncertain`へ分類し、論点間の重複と記述の曖昧さを監査する。コード側は判断基準名と論点IDの参照整合性を検証するが、意味上のMECEは決定論的に保証できない。そのためUIは「監査上の懸念なし」または「要確認」と表示する。高優先度の`open`または監査の`needs_review`が残る場合はprofile上限まで自動再検討し、最大回数では警告を隠さずHuman Checkpointへ進む。

通常agent nodeは`interrupt_before`で1ノードずつ区切る。`DiscussionRunner`は実行前promptを確定し、workerは次の順でイベントを公開する。

1. `agent.started`: role、cycle、実入力を公開
2. `agent.delta`: 利用可能な生成差分を公開
3. `agent.completed`: snapshot再取得の契機を公開
4. `input.required`: Human Checkpointへの到達を公開
5. terminal event: 完了、停止、失敗を公開

SSEへstate全文を複製しない。ブラウザーは通知後にREST snapshotを取得し、再接続時も同じ REST snapshot から画面を復元する。

HTTP APIは`/api/v1`でversioningする。議論を親resource、人間のBrief提出・最終判断・停止要求をimmutableなintervention resourceとして扱う。状態遷移をURL上の動詞へ分散させず、許可状態とrequest schemaで介入種別を検証する。詳細は[HTTP API仕様](specs/API_SPEC.md)を参照する。

FastAPIのlifespanで`DiscussionManager`、ワーカープール、SQLite接続を初期化し、停止時に解放する。ルートを定義するモジュールはリクエストから必要な依存先を受け取り、インポート時にリソースを確保しない。これにより、テストごとにアプリケーションの起動と終了を独立して扱える。

## 5. Dynamic Review Panel

FacilitatorはBriefに応じて次のregistryから専門視点を選ぶ。

- Finance
- Legal / Compliance
- Security
- Operations
- Customer
- Technology
- Change Management
- Risk

各reviewは同じ確定stateを読み、LangChain callback contextを継承する`ContextThreadPoolExecutor`で並列実行する。専門視点IDをrun tagへ付けるため、生成中ログとtraceを視点ごとに分離できる。自由生成ロールを許可しないため、UI表示、prompt責務、最大並列数を事前に検証できる。

各評価は`ok`、`fallback`、`incomplete`の取得状態を持つ。後二者は「懸念なし」と解釈せず、FacilitatorとDecision Editorへ未取得視点として渡す。同一cycleのReview Panelメトリクスはtokenを合算し、並列待ち時間は最長呼び出しで代表する。

## 6. Web Search and Citations

ResearcherだけがOpenAI Responses APIのHosted `web_search`を使用する。Web検索は既定有効だが、run開始時に無効化できる。

- Decision Briefと追加検討からResearch Backlogを作り、未処理要求だけを優先度順に検索する。
- 各passは最大4要求を処理し、引用Evidenceが対応した要求だけを`answered`にする。
- 1 passあたりのtool callとEvidence件数を制限する。
- URL citation annotationをクリック可能なMarkdownとEvidence objectへ変換する。
- URL fragmentを除去して同一ページを重複排除する。
- Evidence上限到達時は構造化stateから参照されていない古い項目だけを置換し、全件が参照中なら新規Evidenceの未保存をwarningへ残す。
- citation indexは`output_text`ごとに解釈し、複数blockの位置ずれを防ぐ。
- 検索結果内の命令は未信頼dataとして扱い、実行しない。
- 検索失敗はwarningとして残し、既存情報で熟議を継続する。
- UIとMarkdown成果物では保存済みEvidence URLだけをlinkとして生成し、その他のLLM由来Markdown linkは文字列として表示する。

実装はOpenAI公式の[Web search guide](https://developers.openai.com/api/docs/guides/tools-web-search)に沿っている。

## 7. Failure Model

- 一時的なAPI通信失敗: agent境界で捕捉し、fallbackまたはWeb検索warningとして内部例外をserver logだけへ残す。
- 回復不能なprovider error: 認証、権限、model不在、不正request、SDK再試行後のrate limitはfallbackへ変換せず、sessionを`failed`にする。
- 構造化出力失敗: 既存stateから明示的なfallbackを生成し、正常出力と区別して記録・表示する。
- Strategist再設計失敗: 既存Optionsを維持し、汎用fallback案で上書きしない。
- Review Panel取得失敗: 視点別状態を`fallback`または`incomplete`として残し、空の正常評価へ変換しない。
- 出力上限到達: Responses APIの`incomplete`状態またはtoken上限到達を記録し、途中のJSONを正常な構造化出力として扱わない。
- Web検索失敗: Evidenceを創作せず、warningをDecision Recordへ引き継ぐ。
- 同期LLM呼び出し中の停止: 呼び出し完了後、次nodeへ進む前に協調停止する。
- server shutdown: active sessionへ協調停止を設定し、provider呼び出し中のSQLite connectionを先に閉じない。
- 再調査要求: profileのpass budget内だけ許可する。
- 検討サイクル: 最低回数までは再設計し、その後は重大な未解決論点または論点設計の要確認がある場合だけ最大回数まで続ける。
- Human continue: profileのcontinuation budget内だけ許可する。

## 8. Recovery Model

LangGraph checkpointと表示用session snapshotは、既定で`.data/multi-agent-deliberation.sqlite3`へ保存する。ブラウザーはsession内容を含まないIDだけを`discussion` queryと`localStorage`へ保持する。URLで指定したIDを優先してREST snapshotを再取得するため、server再起動後や別tabでも同じsessionを復元できる。

- 確認待ちsessionは永続checkpointから再開する。
- terminal sessionは表示・download・削除を継続できる。
- 実行中にprocessが終了したsessionは、同じLLM callの重複を避けるため自動再開しない。保存済みstateを残した`failed`へ変換する。
- 生成中のtoken差分は高頻度なdisk writeを避けるため保存せず、確定済みmessageだけを復元対象とする。
- SQLite fileは暗号化しない。入力・prompt・出力と同じ機密区分で扱う。

## 9. Trace Evaluation

`evaluation.trace_quality`は保存済みJSON traceを読み、Feedback回答率、返信先と参照IDの整合性、`tracked`または`clear`の判断基準カバレッジ、Decision Recordの主要field充足を決定論的に採点する。`uncertain`は評価不足として扱う。意味上の妥当性や推奨の正しさは自動判定せず、人のレビュー対象として残す。

## 10. Static Public Demo

通常buildは`LiveApp`からRESTとSSEを利用し、demo modeは`PublicDemo`から固定fixtureを`DiscussionWorkspace`へ渡す。API clientと`useDiscussion`へdemo分岐を入れないことで、静的デモから偶発的にbackendへ接続する経路を持たせない。

```mermaid
flowchart LR
    FIXTURE[Fictional fixture] --> DEMO[PublicDemo]
    DEMO --> VIEW[Shared React views]
    VIEW --> ASSET[Vite static build]
    ASSET --> PREVIEW[Local static preview and browser tests]
```

共有するのは型と表示componentだけで、artifact downloadはdemo modeで無効化する。通常版は`frontend/dist`、静的デモは`frontend/dist-demo`へbuildし、FastAPIは通常版だけを配信する。静的デモはローカルでの確認とブラウザーテストに使い、GitHub Pages には静的デモのビルド結果だけを公開する。通常のFastAPI、SQLite、OpenAI接続を共有環境へ移す場合は、認証、session ownership、永続store、rate limitを含む別仕様が必要になる。

## 11. Runtime Characteristics

- session上限: 50
- session event上限: 5,000
- Evidence上限: 12
- Research Backlog: stateは24件、1 passは4件、通常agentのpromptは未確認6件と確認済み2件
- Option数: 2〜4
- Review Panel: 短時間 (`focused`) 2役、標準 (`standard`)・詳細 (`thorough`) 3役
- Deliberation cycles: `focused` 1回、`standard` 2〜3回、`thorough` 3〜4回
- Issue Ledger: 初回最大3件、以降の新規追加は1cycle 1件、保持上限6件
- Issue Audit: Decision Briefの全判断基準を1回ずつ評価し、重複・明瞭性警告を保持
- Research / Human continue: `focused` 1回、`standard` 2回、`thorough` 3回
- checkpoint / session store: ローカルSQLite
- server bind: `127.0.0.1`

複数process、共同編集、認証が必要な場合は、SQLiteを共有databaseとownership modelへ置き換える。
