# Project Specification

[English](../../../specs/PROJECT_SPEC.md) · [文書一覧](../index.md)

## 1. Project Definition

Multi-Agent Deliberationでは、複数の専門エージェントが選択肢を調べ、比較し、反論を検討する。人が途中で前提を見直し、最終判断の根拠と経緯を意思決定記録に残す。

### Value Proposition

- 曖昧な相談を「何を決めるか」と判断基準へ変換する。
- 外部情報を出典付きで収集し、事実・前提・推測を区別する。
- 調査要求をIDで管理し、どの論点や指摘をどのEvidenceで確認したかを追跡する。
- 複数案を同じ基準で比較し、推奨案と反対意見を同時に残す。
- 重要論点を判断基準とIDにひも付け、抜け・重複・曖昧さと、提案の修正による解消を検証する。
- 人間が枠組みと最終判断を確認し、必要なら追加検討へ戻せる。

### 研究の問いと説明順

調査結果、各分野の意見、反論、人の指示を分けて記録すると、前提の抜け、根拠の不足、未対応の異論をどこまで発見して修正できるか。記録から判断の経緯をどこまで追えるかを調べる。

| 段階 | 読み手に示す問い | 現行の仕組みと確認範囲 | 次へ進む理由 |
| --- | --- | --- | --- |
| 1. 判断の前提 | 何をどの基準で決めるか | Decision Briefと最初のHuman Checkpointで対象・制約を確定する | 前提のうち外部確認が必要なものを調査へ渡す |
| 2. 調査と根拠 | どの論点を何の証拠で確認したか | Research BacklogとEvidenceを対応付け、取得失敗と未完了を残す | 同じ根拠・基準で実質的に異なる案を比較する |
| 3. 比較と反証 | 異論を受けて案の何が変わったか | 専門レビュー、Challenger、Feedbackへの直接回答を追う | 未解決論点や変わった前提について人間の判断を求める |
| 4. 人間の介入 | 追加条件を後続の検討へ反映できるか | 対象論点付きの指示履歴と上限付き再検討を確認する | 解決したことと残したことを最終記録へ渡す |
| 5. 意思決定記録 | 推奨の根拠と留保を後から検証できるか | Decision Recordとtraceの参照整合性を検査し、意味品質は人手のrubricで別に評価する | 追加の分業・反復に費用と時間をかける価値を比較する |

現行版では、上の表に示した処理と記録ができる。静的デモと表示例には架空のデータを使っているため、実モデルの回答の質は評価できない。役割を分けても、視点が互いに独立しているか、推奨案が正しいかは分からない。単独方式と比べて記録の内容が改善するかは未検証である。

追加研究では、固定したケース・情報・モデル条件で単独方式と現行構成を比較する。[評価方針](../evaluation/README.md#比較研究の設計方針)で比較方法を、[継続作業](../PROJECT_HANDOFF.md#研究の作業順と完了条件)で進捗と完了条件を確認する。現行のrole、workflow、Human Checkpoint、上限を変更する場合は別途仕様と実装を同期する。

## 2. Target Decisions

- 経営・企画: 投資、優先順位、組織施策、導入方針、ロードマップ
- 業務判断: 運用改善、ツール選定、教育施策、プロセス変更、リスク対応

法的・医療的・投資上の最終判断を代行しない。生成結果は意思決定材料であり、権限を持つ人間が最終決定する。

## 3. Agent Roles

| Role | Responsibility |
| :--- | :--- |
| Facilitator | Decision Brief作成、専門視点の選択、論点設計の監査、追加調査判定、推奨案の統合 |
| Researcher | 未処理の調査要求に対するWeb検索、証拠と出典の整理、情報不足の明示 |
| Strategist | 現状維持を含む2〜4案の設計と同一基準での比較 |
| Review Panel | 選択された専門視点ごとに、影響、懸念、成立条件を独立評価 |
| Challenger | 推奨案の前提、証拠、リスク、反対意見を検証 |
| Decision Editor | 判断経緯、推奨、異論、残課題、アクションをDecision Recordへ編集 |

Review PanelとChallengerの指摘は、発言元、分類、重要度、修正要否を持つ`Feedback Item`としてID管理する。Strategistは`requires_revision=true`の重要なFeedbackがある場合だけ同じ検討サイクル内で回答し、Feedback IDごとに選択肢を維持する理由または修正版を返す。各agentの寄与は発言者、宛先、複数の返信先、関連Feedback・論点・Evidenceを持つ`Deliberation Turn`として追跡する。

Decision Brief、Feedback、論点、人間の追加指示から生じる調査要求は`Research Backlog`へ登録する。人間の追加指示は上書きせず履歴化し、最新指示を最優先、過去指示を矛盾しない範囲の継続条件として全agentへ渡す。

Review Panelは登録済みのFinance、Legal / Compliance、Security、Operations、Customer、Technology、Change Management、RiskからFacilitatorが最大3役を選ぶ。自由生成ロールは現行仕様の対象外とする。

## 4. Run Modes

| Mode | Reviewers | Deliberation cycles | Research passes | Human continuations | Intended use |
| :--- | :---: | :---: | :---: | :---: | :--- |
| 短時間 (`focused`) | 2 | 1 | 最大1 | 最大1 | 短時間の業務判断 |
| 標準 (`standard`) | 3 | 2〜3 | 最大2 | 最大2 | 反証を受けて提案を再設計する通常の意思決定 |
| 詳細 (`thorough`) | 3 | 3〜4 | 最大3 | 最大3 | 反証と再設計を重ねる複雑な意思決定 |

Web検索はすべてのモードで既定有効とし、ユーザーが開始前に無効化できる。
検討サイクルはStrategist、Review Panel、Challenger、Facilitator Synthesisの一組を指す。最低回数へ達した後も重大な未解決論点または論点設計の要確認が残る場合だけ、最大回数まで追加サイクルを行う。

## 5. System Interfaces

1. Decision Setup: 決めたいこと、背景、制約、関係者、検索設定、モデル設定
   - 候補外の既定モデルは任意モデルとしてIDを表示する
   - 推論強度は選択モデルが受理できる値へrun開始時に確定し、全agentとtraceで同じ値を使う
2. Live Deliberation: フェーズ、選定ロール、調査、選択肢、レビュー、反証
3. Research Backlog: 調査要求、優先度、関連Feedback・論点、確認状態、取得Evidence
4. Issue Ledger: 判断基準別の重要論点、優先度、状態、重複・明瞭性の監査、解決内容
5. Evidence: 出典、URL、関連する主張、対象調査要求、取得状態
6. Human Checkpoint: Brief確認、最終判断、対象論点を指定した追加検討指示とその履歴
7. Decision Record: 推奨、根拠、比較、異論、リスク、残課題、アクション、未解決論点・未完了調査・警告・未取得レビュー視点の監査情報
8. Developer Details: 実prompt、構造化出力、token、処理時間
9. Local Recovery: SQLiteへ保存した確認待ち・完了済みsessionをURLのsession IDまたは直前のIDから再起動後に復元
10. Public Demo: 完全に架空の固定データだけで主要な状態遷移とDecision Recordを再生する読み取り専用UI

### Live Workspace Composition

- デスクトップでは、議論を読む主領域`Agent Activity`と、判断・操作を行う右領域`Decision Console`の2ペインを表示する。3つ以上の独立スクロール領域は作らず、ページの読み順を維持する。
- `Agent Activity`は生成中のagentと受信中の本文を先頭へ表示し、提案、専門レビュー、反証、回答、統合の返信関係を議論threadとして表示する。自動スクロールでユーザーの閲覧位置を移動しない。
- 実prompt、生の構造化出力、token、処理時間は監査用の詳細表示へ折りたたむ。出力が不完全またはfallbackの場合は、確定済み本文と区別できる警告を表示する。
- `Decision Console`は現在の状態とユーザーに必要な操作を最優先し、Human Checkpoint、推奨・選択肢、論点台帳、調査状況を段階的に開示する。判断状態は概要、論点、調査を区分し、必要な区分だけ展開できるようにする。
- Human Checkpointで受理した補足・追加検討指示は、最新指示と過去指示、対象論点IDを判断詳細から確認できるようにする。
- 実行メトリクスは`Decision Console`の補助情報として参照できるが、Human Checkpointや状態案内より上位に置かない。
- 追加検討では未解決論点を選択でき、指示と対象論点IDをHuman Turnおよび介入履歴へ保存する。
- 狭い画面では1カラムへ戻し、状態案内とHuman Checkpoint、議論、補助的な判断詳細の順に表示する。操作を先に保ちつつ、長い判断詳細で議論を画面下へ押し下げない。
- 完了時のDecision Recordは会話ログより優先して表示し、監査用ログと論点台帳は引き続き参照可能にする。

### Public Demo Boundary

- 静的デモはFrontendだけで完結し、REST、SSE、OpenAI API、SQLiteへ接続しない。
- ライブ実行と誤認されないよう、架空データであることとAPIへ接続しないことを常時表示する。
- 前提確認、agent間の議論、Human Checkpoint、Decision Recordの各状態を固定fixtureから再生する。
- 自動再生は`prefers-reduced-motion`を尊重し、手動の段階選択と一時停止を常に可能にする。
- 静的デモには実行時に生成したファイルがないため、レポートと実行履歴のダウンロードボタンを表示しない。
- 静的デモはローカルでの確認とGitHub Pagesでの配信に使う。APIキーやバックエンドの設定は不要。通常版とデモをビルドし、固定シナリオとAPIの混入を検査する。検査に失敗した場合は配信しない。
- ライブ版は`frontend/dist`、静的デモは`frontend/dist-demo`へbuildし、FastAPIがdemo artifactを配信しないよう成果物を分離する。

## 6. Non-goals

- 外部サービスへの書き込みや不可逆な操作
- 無制限の自律ループ、無制限の検索、無制限のロール生成
- 複数ユーザーの同時編集、認証・認可、永続的な組織ナレッジ
- OpenAI以外のLLMプロバイダー
- File Search、MCP、Deep Research相当の長時間実行
- 現行FastAPI、SQLite、長時間workerをそのまま共有環境へ公開するdeployment
