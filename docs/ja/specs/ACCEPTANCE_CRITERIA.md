# Acceptance Criteria

[English](../../../specs/ACCEPTANCE_CRITERIA.md) · [文書一覧](../index.md)

## Decision Quality

- Decision Briefに目的、判断基準、制約、調査質問、専門視点が存在する。
- Strategistが2〜4件の区別可能な選択肢を返し、同じ判断基準で比較する。
- Review Panelが選定された各専門視点について独立した評価を返す。
- Challengerが妥当な点と重大な反論を分離する。
- Review PanelとChallengerの指摘が重要度・修正要否・安定Feedback IDを持つ。
- 修正が必要な重要Feedbackがある場合だけ、Strategistが同じcycle内でFeedback IDごとに回答し、選択肢を維持または修正する。
- Strategist応答について対象Feedbackの回答漏れと不正な参照をコードで検出できる。
- 提案、レビュー、反証、回答、統合が発言IDと複数の返信先を持つturnとして追跡できる。
- Facilitatorが推奨案、根拠、トレードオフ、未解決事項を返す。
- 初回Synthesisが重要論点を最大3件の安定ID付き台帳へ登録する。
- 各論点がDecision Briefの判断基準または`横断`へ分類され、1件につき1つの未決定事項を明瞭に表す。
- Facilitatorが判断基準ごとの論点網羅状況と、論点間の重複・明瞭性を監査する。
- 未評価の判断基準、未分類論点、重複警告、明瞭性警告がある場合は、論点設計チェックが`要確認`になる。
- 2回目以降のStrategistが未解決論点への対応と前回案からの変更を返す。
- Challengerが既存論点ごとに解消、未解消、リスク受容の妥当性を評価する。
- 標準モードは2〜3回、詳細モードは3〜4回の範囲で、重大な未解決論点または論点設計の要確認に応じて再設計する。
- Decision Recordに推奨、比較結果、引用可能な根拠、異論、リスク、次アクションが残る。

## Evidence

- Web検索有効時はResearcherがResponses APIの`web_search`を使用する。
- Decision Briefの調査質問が安定ID付きResearch Backlogへ登録される。
- 追加調査要求が関連するFeedback ID・論点IDとともに登録され、Researcherは未処理要求だけを検索する。
- 調査要求がEvidence IDと対応し、引用を取得できない要求は`answered`にならない。
- 検索結果を使った事実には、クリック可能なURLとタイトルが表示される。
- Evidence IDをOptionsまたはDecision Recordから参照できる。
- 同一URLがEvidenceへ重複登録されない。
- 検索できなかった場合に、検索済みであるかのような出典を生成しない。

## Human Control

- 最初のLLM生成後にDecision Briefを編集・承認できる。
- 推奨案の統合後に、承認または追加検討を選択できる。
- UIで現在の論点状態、判断基準別の網羅状況、各サイクルで提案がどう変わったかを確認できる。
- 追加検討の指示が上書きされず履歴化され、Reviewer・Challengerを含む後続agentへ渡る。
- 最新のHuman指示が過去指示より優先され、過去指示は矛盾しない範囲の継続条件としてpromptに残る。
- 受理済みのHuman指示履歴を、最新・過去の区別と対象論点ID付きでUIから確認できる。
- 追加検討で未解決論点を選択でき、指示と対象論点IDがHuman Turn、state、介入履歴へ保存される。
- 上限到達後は追加検討を受理せず、UIとAPIが理由を示す。
- 実行中または入力待ち状態から停止できる。
- 詳細モードでは調査と人間による追加検討をそれぞれ最大3回まで実行できる。
- デスクトップUIで、生成中・確定済みのagent経過を主領域、現在の判断状態とHuman Checkpointを右領域で同時に確認できる。
- 生成中のagent本文が折りたたみを開かずに確認でき、受信のたびにページの閲覧位置が強制移動しない。
- Agentの議論カラムで、誰が誰のどの発言へ回答したかと、関連する論点・Evidence IDを確認できる。
- 議論内のFeedback・論点・Evidence IDから対応する表示へ移動できる。
- 各session状態で、現在行われている処理とユーザーに必要な操作の有無が明示される。
- 実行メトリクスは右領域から参照できるが、状態案内とHuman Checkpointより低い視覚優先度で表示される。
- 構造化出力が不完全またはfallbackになったagentは、監査ログとメトリクスで正常出力と区別できる。
- 取得失敗または不完全だった専門レビューは「指摘なし」と表示されず、Decision Recordにも未取得視点として残る。
- Decision Recordの監査fieldとMarkdown reportに、未解決論点、未完了調査、warning、未取得レビュー視点が件数上限で欠落せず残る。
- モバイルUIではHuman Checkpointと状態案内が会話ログより先に表示され、横方向のoverflowが発生しない。

## Runtime and Security

- APIは`/api/v1`配下でversioningし、OpenAPI schemaを公開する。
- Human Checkpoint入力と停止要求は単一のintervention resourceとして受理する。
- 非同期処理の作成は`202`と`Location`、削除成功はbodyなしの`204`を返す。
- API keyはFrontend、LangGraph state、SSE、レポート、traceへ含まれない。
- OpenAI response保存は既定で無効である。
- APIは`127.0.0.1`、`localhost`以外のHostを拒否し、DNS rebinding経由の利用を許可しない。
- providerの認証・権限・model・request・rate limit errorはfallback成果物を完成扱いせず、sessionを`failed`にする。
- LLM由来のMarkdownは外部画像を描画せず、明示的なEvidence linkだけを遷移可能にする。
- SSE再接続後も確定済みagent outputと現在のcheckpointを復元できる。
- `discussion` queryに保存済みIDを指定すると、入力内容をURLへ含めず同じsessionを復元できる。
- 確認待ちとterminal sessionは、server再起動後も同じIDで復元できる。
- 確定済みのFeedback、Turn、Human指示履歴、Research Backlog、対象論点IDがsession再起動後も復元される。
- process終了時に実行中だったsessionは、自動再実行せず失敗状態として復元する。
- session削除時に表示用snapshotとLangGraph checkpointが削除される。
- LLMまたはtoolの内部例外をHTTP/SSEへ公開しない。
- Ruff、Pyright、Python tests、Prettier、ESLint、TypeScript tests、production buildが成功する。

## Public Demo

- 静的デモbuildは完全に架空の固定fixtureだけを使い、REST、SSE、OpenAI API、SQLiteへ接続しない。
- 静的デモが架空データであることとAPIへ接続しないことを画面上で確認できる。
- 前提確認、agent間の議論、Human Checkpoint、Decision Recordを手動で切り替えられる。
- 自動再生を停止・再開でき、`prefers-reduced-motion`が有効な環境では自動再生しない。
- 静的デモでは存在しないMarkdown／trace downloadを表示しない。
- build済みの`dist-demo`を対象とするdesktopとmobileのE2Eで、主要状態、横方向overflow、重大なaccessibility violationがないことを確認する。
- 静的デモのpreviewは実backendへ接続せず、secretを必要としない。
- 通常buildと静的デモbuildは異なる出力directoryを使い、FastAPIは通常buildだけを配信する。

## Naming

- ユーザー向け名称は`Multi-Agent Deliberation`で統一する。
- repository、Python project、開発用仮想環境promptは`multi-agent-deliberation`へ統一する。
- 廃止したリポジトリ名やLLMプロバイダー固有設定を、現行の実装・文書へ残さない。

## 固定資料の評価

課金前に[比較手順](../evaluation/baseline-protocol.md)の D2 をローカルのテストデータで検査する。比較手順の SHA-256 と一致する `7bc4eef` の日本語の設問を使う。内容の変更、使用量不明、検索の試行を検出したら停止する。生成応答と採点資料は Git に含めない。
