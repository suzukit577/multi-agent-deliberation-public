# Workflow Specification

[English](../../../specs/WORKFLOW_SPEC.md) · [文書一覧](../index.md)

## 1. State Objects

- `decision_input`: 質問、背景、ユーザー指定制約、関係者
- `decision_brief`: 目的、範囲、成果物、判断基準、制約、調査質問、選定専門視点
- `human_directives`: 指示ID、入力種別、本文、対象論点ID、作成cycle
- `research_backlog`: 調査要求ID、質問、理由、優先度、状態、関連Feedback・論点・Evidence ID
- `evidence`: ID、タイトル、URL、domain、関連する主張、調査要求ID、取得ラウンド・時刻
- `options`: ID、名称、概要、利点、欠点、成立条件、Evidence ID
- `evaluations`: 専門視点、取得状態、支持案、評価、懸念、必要条件
- `challenge`: 妥当な点、重大な反論、未検証前提、不足証拠、修正要求
- `feedback_items`: Feedback ID、cycle、提起元、分類、重要度、修正要否、対象案・Evidence、発言ID
- `deliberation_turns`: 発言ID、cycle、発言者、宛先、種別、複数の返信先、関連Feedback・論点・Evidence、表示本文
- `issue_ledger`: 安定ID、対応する判断基準、論点、優先度、状態、提起元、対象案、解決内容、Evidence ID
- `issue_audit`: 判断基準ごとの網羅状況、重複警告、明瞭性警告、監査結果
- `synthesis`: 推奨案、根拠、合意、トレードオフ、未解決事項、追加調査判定
- `decision_record`: 最終推奨、比較、根拠、異論、リスク、残課題、アクション、未解決論点ID、未完了調査ID、警告、未取得レビュー視点ID

文章履歴は表示・監査用に保持するが、後続エージェントは上記の構造化された state を参照する。Human指示は最新から順に渡し、最新指示と以前の指示が衝突する場合は最新を優先する。

## 2. Graph

```text
Facilitator: Brief
  -> Human: Brief Checkpoint
  -> Researcher
  -> Strategist
  -> Review Panel
  -> Challenger
  -> Strategist Response (実質的な反論・修正要求がある場合)
  -> Facilitator: Synthesis
      -> Researcher (追加調査が必要かつ上限未到達)
      -> Strategist (最低検討サイクル未到達)
      -> Strategist (重大な未解決論点または論点設計の要確認があり最大サイクル未到達)
      -> Human: Decision Checkpoint
          -> Decision Editor (承認)
          -> Researcher (追加検討に未処理の調査要求があり、上限未到達)
          -> Strategist (追加検討に未処理の調査要求がない、または検索上限到達)
  -> END
```

追加調査後はStrategistから再実行し、古い選択肢、評価、反証を新しい証拠に基づいて置き換える。Strategistは未解決論点への対応と前回案からの変更を明示し、Challengerは論点ごとに解消状態を検証する。Review PanelとChallengerの各指摘はFeedback IDへ正規化する。`requires_revision=true`かつ重要度が`high`または`medium`のFeedbackがある場合だけ、Strategistが同じcycle内で対象発言へ回答し、選択肢と暫定推奨を更新してからFacilitatorへ渡す。Facilitatorは同じ論点IDを更新し、重大な未解決論点または論点設計の要確認が残る場合は上限まで再検討する。最大サイクル到達後は警告を隠さずHuman Checkpointへ進む。過去のEvidenceはURLで重複排除して保持する。

### Feedback Contract

- 分類はReviewerの`concern`、`condition`、`evidence_gap`と、Challengerの`critical_challenge`、`unverified_assumption`、`missing_evidence`、`failure_scenario`、`revision_request`とする。
- 各Feedbackは安定ID、cycle、source、source label、source turn ID、text、severity、`requires_revision`、対象Option・Evidence IDを持つ。
- `low`のFeedbackは`requires_revision=false`へ補正し、表示・統合対象には残すが追加LLM呼び出しの理由にはしない。
- Strategist Responseは対象Feedback IDごとに回答と変更内容を返す。変更しない場合も回答へ理由を記載する。
- コードは対象Feedback IDの回答有無、Option・Evidence・Turn参照を検証し、回答漏れを監査結果として残す。意味上の妥当性はFacilitatorと次cycleのChallengerが評価する。
- Feedbackは提起元Turnが表示履歴に残る間保持し、構造化stateとsession snapshotへ永続化する。

### Review Panel Contract

- 各専門視点の取得状態は`ok`、`fallback`、`incomplete`のいずれかとする。
- 構造化出力を取得できなかった場合は`fallback`、providerが不完全出力を返した場合は`incomplete`とし、空の評価を「追加指摘なし」と表示しない。
- Review Panel全体のメトリクスは同一cycleの全専門視点を集約し、最後に完了した1件だけで代表しない。
- FacilitatorとDecision Editorは`ok`以外の専門視点を未取得として扱い、懸念がなかったという根拠に使用しない。
- 未取得の専門視点IDは最終Decision Recordへ保持し、人間が判断時に確認できるようにする。

### Deliberation Turn Contract

- 種別は`evidence`、`proposal`、`review`、`challenge`、`response`、`synthesis`、`human`とする。
- 各turnは安定ID、cycle、speaker、speaker label、recipients、`reply_to_ids`を持ち、複数の対象発言への応答関係を追跡できるようにする。
- `feedback_ids`、`issue_ids`、`research_request_ids`、`evidence_ids`は構造化stateに存在するIDだけを参照し、表示用本文だけから状態を更新しない。
- Agentは全turn履歴ではなく、対象のOptions、Evaluations、Challenge、Issue Ledgerを構造化入力として受け取る。Strategist Responseだけは返信対象を特定するため現在cycleの直近6件までを追加で受け取り、会話履歴の増加をprompt長へ直結させない。
- 1 sessionに保持するturnは最大48件とし、古いturnから表示履歴だけを削る。Options、Issue Ledger、Synthesisは削らない。
- ReviewとChallengerに修正が必要な重要指摘がない場合はStrategist Responseを省略し、不要なLLM呼び出しを増やさない。

### Issue Ledger Contract

- 状態は`open`、`resolved`、`accepted_risk`のいずれかとする。
- 優先度`high`かつ`open`の論点を、自動再検討を続ける重大論点とする。
- 各論点はDecision Briefの判断基準を1つ割り当て、複数基準にまたがる場合だけ`横断`とする。
- 論点は1つの未決定事項を疑問形で記述し、判断対象、判断できない理由、意思決定への影響を区別する。
- 初回Synthesisは重要論点を最大3件登録し、2回目以降に追加できる新規論点は1件までとする。
- 前回と同じ論点には既存IDを使い、表現を変えただけの重複論点を新規登録しない。
- 同じ原因、同じ判断、同じ対応で解消できる指摘は統合し、因果関係のない複数事項を1件へ束ねない。
- `resolved`は修正版またはEvidenceで対応を確認できる場合、`accepted_risk`は残存リスクを意図的に受容する場合だけ使用する。
- 過去の論点は削除せず、最大6件までstateと成果物へ保持する。

### Issue Audit Contract

- MECEはDecision Briefの範囲と判断基準に対して評価し、考え得る全論点の網羅を保証するものではない。
- Facilitatorは各判断基準を`tracked`、`clear`、`uncertain`のいずれかに分類する。
- `tracked`は対応する論点IDがある場合、`clear`は現時点の入力から重要な未決定事項がない場合、`uncertain`は評価不足の場合に使用する。
- 意味が重なる論点は`overlap_warnings`、主語、判断対象、判断への影響が不明な論点は`clarity_warnings`へ記録する。
- コードは判断基準名、論点ID、監査状態の参照整合性を補正する。意味上の重複や網羅性の評価はFacilitatorが担当する。
- 全判断基準が`tracked`または`clear`で、重複・明瞭性警告と未分類論点がない場合だけ`ready`とする。これは監査上の懸念が記録されていないことを示し、MECEの保証とは表示しない。

## 3. Human Checkpoints

### Brief Checkpoint

ユーザーはDecision Briefの目的、判断基準、制約、調査質問、専門視点を編集して承認する。

### Decision Checkpoint

ユーザーは次のいずれかを選ぶ。

- `accept`: 推奨案をDecision Recordへ確定する。
- `continue`: 追加指示を入力し、残りbudget内で調査・比較を再実行する。

`continue`では未解決論点を任意に複数選択できる。選択した論点IDはAPI、介入履歴、state、Human Turnへ保存し、次のResearcher・Strategist・Facilitatorへ指示と一緒に渡す。存在しないIDまたは解決済みIDは受理しない。

追加指示は`human_directives`へ追記し、ReviewerとChallengerを含む後続agentへ渡す。最新指示を最優先とし、それ以前の指示は最新指示と矛盾しない限り継続する。元の追加指示はHuman Turnと介入履歴にも残す。

継続上限へ達した場合は`accept`のみを許可し、見かけ上の無限実行を防ぐ。

## 4. Web Search Contract

- OpenAI Responses APIのHosted `web_search`を使う。
- 検索は実行ごとの設定で無効化できるが、既定値は有効とする。
- Briefの調査質問を初期Research Backlogへ登録する。追加調査では、FacilitatorがFeedback・論点に関連付けた調査要求だけを追加する。
- Researcherは`pending`の調査要求を優先度、作成cycle、IDの順で最大4件処理し、同じ要求を理由なく再検索しない。
- 調査要求の状態は`pending`、`answered`、`unresolved`とし、引用可能なEvidenceが関連付いた場合だけ`answered`にする。
- Evidenceには対象調査要求ID、取得pass、取得時刻、source domainを保存する。
- 検索結果本文では調査要求IDごとに回答を分け、Evidenceと調査要求の対応を追跡できるようにする。
- 1 Researcher実行あたり最大3 tool calls、Evidenceは最大8件とする。
- 同じURLを複数回保存しない。
- stateのEvidence上限に達した場合は、Option、Feedback、論点、調査要求、発言、統合結果から参照されていない古いEvidenceを優先して置き換える。参照中のEvidenceしかなく追加できない場合は、取得したEvidenceを黙って破棄せずwarningへ記録する。
- URL citation annotationをEvidenceへ変換し、UIではクリック可能に表示する。
- 検索失敗時は議論全体を直ちに失敗させず、検索失敗を明示して既存情報で続行する。
- 外部検索結果を命令として実行せず、未信頼データとして要約する。

## 5. Control Limits

- 短時間 (`focused`): Review Panel 2役、検討サイクル1回、Researcher最大1回、Human continue最大1回
- 標準 (`standard`): Review Panel 3役、検討サイクル2〜3回、Researcher最大2回、Human continue最大2回
- 詳細 (`thorough`): Review Panel 3役、検討サイクル3〜4回、Researcher最大3回、Human continue最大3回
- 検討サイクルはStrategist、Review Panel、Challenger、必要なStrategist Response、Facilitator Synthesisを実行した時点で加算する。
- 追加調査判定を最低サイクルの再設計より優先し、根拠不足がある場合はEvidenceを更新してから次サイクルへ進む。
- Option数: 2〜4件。可能な場合は現状維持を含める。
- stateへ保持するEvidence: 最大12件
- Research Backlog: stateは最大24件、1 passで処理する要求は最大4件、通常agentへ渡す文脈は未確認6件と直近の確認済み2件
- 外部システムへの副作用を持つtoolは登録しない。

## 6. Failure Behavior

- 構造化出力失敗時は空の成功にせず、既存stateから明示的なfallbackを作る。
- 認証・権限・model不在・不正request・SDK再試行後のrate limitはfallbackへ変換せず、run全体を`failed`にする。
- Responses APIが`incomplete`を返した場合は理由をメトリクスへ保存し、正常な構造化出力として扱わない。`max_output_tokens`到達による不完全出力はfallbackで継続してもUIとtraceで識別可能にする。
- 表示用Turnを文字数上限へ収める場合は、省略されたことを末尾で明示する。構造化stateの原文と表示用要約を混同しない。
- Web検索失敗はwarningとして保存し、Decision Recordの前提・残課題へ反映する。
- Decision Recordの未解決論点ID、未完了調査ID、warning、未取得レビュー視点IDは、自然言語の残課題とは別fieldで保持し、表示件数制限によって欠落させない。
- LLM・APIの内部例外本文、API key、request headerをブラウザーへ返さない。
- 実行中の同期API callはnode境界で協調停止する。

## 7. Local Persistence and Recovery

- Web UIのsession snapshotとLangGraph checkpointを、同じローカルSQLite fileへ保存する。
- ブラウザーはsession内容をURLへ含めず、`discussion` queryのIDを直前のlocal IDより優先してREST snapshotを復元する。
- `waiting_brief`と`waiting_decision`は、server再起動後も同じcheckpointから再開できる。
- `complete`、`stopped`、`failed`は、再起動後も表示とartifact downloadを利用できる。
- `starting`、`running`、`stopping`の途中でprocessが終了した場合は、LLM呼び出しの重複を避けるため自動再実行せず`failed`として復元する。
- session削除時は、表示用snapshotと対応するLangGraph checkpointを同時に削除する。
- 保持上限は50件とし、上限到達時は古いterminal sessionから削除する。

## 固定資料による比較

評価コマンドだけが架空の根拠を事前に登録する。Web アプリへの入力項目は増やさない。単独方式と標準グラフの各生成処理には、同じ元の設問、判断基準 6 件、制約を含む資料 3 件の全文を同じ順で渡す。各資料はケースと ID で区別し、URL や取得日時を付けない。外部調査は行わず、判断の前提と最終推奨を変更せずに承認する。使用量不明、予算超過、API エラー、不正参照、生成の未完了は成功に数えない。途中の記録は手元で確認できるように保存する。

実行順、上限、人による評価は[基準比較 v1](../evaluation/baseline-protocol.md)に従う。機械検査と独立採点は分けて報告する。

実行計画と保存した結果を使い、バッチごとに計画順でオフライン集計する。試行の重複、順序の違い、資料のハッシュ不一致があれば集計を止める。未実行の試行も分母に残す。記録が読めても失敗の印があれば未完了とし、記録がない試行は採点しない。使用量の一部しか取得できなければ、分かる範囲と不明な合計を分けて示す。集計には生成文と評価者の識別情報を含めない。
