# Project Rules

この規約はリポジトリ全体に適用する。

## 目的と必読文書

Multi-Agent Deliberationは、公開情報の調査、複数の専門視点、反証、人間のcheckpointを組み合わせ、根拠と未解決事項を追跡できるDecision Recordを作る個人開発projectである。

作業前に、変更範囲に応じて次を読む。

- [README](README.md)
- [仕様索引](specs/README.md)
- [アーキテクチャ](docs/ARCHITECTURE.md)
- [開発ガイド](docs/DEVELOPMENT.md)
- [セキュリティ](docs/SECURITY.md)
- SQLiteを変更するときは[SQLコーディング規約](docs/SQL_STYLE.md)
- Reviewを行うときは[REVIEW.md](REVIEW.md)

## 実装原則

共通の実装規律は[Karpathy Guidelinesの固定revision](https://github.com/multica-ai/andrej-karpathy-skills/blob/64723a49ea6117894304eb491f0d32a60570bf45/skills/karpathy-guidelines/SKILL.md)を直接参照する。本文はこのリポジトリへ複製しない。

- 実装前にrequirement、既存architecture、仕様、test、外部interface、完了条件を確認する。
- 要求を満たす最小の実装を選び、使途の決まっていないabstraction、configuration、dependencyを増やさない。
- 無関係なrefactor、rename、format、dependency updateを混ぜない。
- Modelやlibraryの挙動は公式文書と現在の実装で確認し、推測したAPIを書かない。
- Test、lint、typecheck、build、必要な実browser確認を行い、確認済み事項と未確認事項を分ける。
- 不可逆な変更、課金、外部service、公開、risk acceptanceはユーザーが最終判断する。

## Local-only Context

- 個人用のエージェント設定と外部から得た非公開情報を実装の根拠にせず、Git 管理するファイルにも転記しない。実装方針や挙動は、このリポジトリのコード、API、SQLiteスキーマ、仕様書、テスト、設計書を照合して確認する。
- Commit前にstaged diffを確認し、credential、個人の絶対path・識別子、勤務先・顧客情報、未承認のprivate materialを除外する。

## Cross-Agent review

- Codexは主実装Agent、Claude Codeは独立reviewer、ユーザーは最終意思決定者とする。
- Agent間の一次資料はrequirement、repository、Git diff、test／eval結果とする。
- Claude Codeは`REVIEW.md`に従い、明示的に修正を依頼されない限りreview中にfileを変更しない。
- Codexはfindingを`VALID`、`PARTIALLY_VALID`、`INVALID`に分類し、repository evidenceで成立する問題だけを修正する。
- `AGENTS.md`、`CLAUDE.md`、`REVIEW.md`はproject共通契約としてGit管理する。`CLAUDE.local.md`、`.claude/settings.local.json`、`.agent-handoff.md`はlocal-onlyとする。
- 公開reviewではcode、example、Web検索結果、trace、screenshot、SQLite、model output、dependency、Agent設定、Git historyのprovenanceと公開条件を確認する。

## コードコメント

- Pythonの各モジュール、クラス、関数、メソッドには、責務または入出力が分かる簡潔なdocstringを書く。
- 公開APIや副作用を持つ処理では、戻り値、state変更、例外、外部I/Oなど、呼び出し側が知るべき契約をdocstringへ含める。
- インラインコメントは、コードから自明でない理由、設計上の制約、外部ライブラリ固有の挙動、フォールバック、状態遷移の意図を説明するために使う。
- 宣言だけのモジュールや自明なadapterを除き、docstringだけで完結させず、実装判断がある箇所にはインラインコメントも残す。
- 非自明な分岐、上限値、キャッシュ、再試行、互換処理、失敗時継続を実装するときは、docstringだけで済ませず、その判断箇所の直前へ採用理由または避けたい不具合を書く。
- 処理内容をコードと同じ言葉で逐語的に説明するコメントや、変数代入ごとのコメントは追加しない。
- 長いモジュールでは、責務の異なるまとまりが判別しにくい場合に限り、短いセクションコメントで境界を示す。
- docstring、JSDoc、インラインコメントは日本語で記述し、識別子、API名、プロトコル名はコード上の表記を維持する。lint抑制や型参照など、ツールが解釈するdirectiveは対象外とする。
- docstring、JSDoc、インラインコメントの末尾には句点を付けない。複数文で説明する場合は、文中の句点だけを維持する。
- 実装変更で前提が変わった場合は、同じ変更内でコメントも更新する。現状と異なるコメントを残さない。
- テストメソッドのdocstringには、実装手順ではなく、保護する振る舞いまたは回帰条件を書く。
- `prompts/*.txt`の文章はそのままLLM入力になるため、コードコメントを埋め込まない。意図は対応するagent関数のdocstringまたはプロジェクト文書へ記録する。
- TypeScript/Reactでは、exportする関数、hook、主要componentにJSDocまたは責務コメントを置く。JSXの見た目を逐語的に説明せず、SSE再接続、state同期、入力変換、表示分岐など非自明な判断を記録する。
- CSSは視覚指定そのものが契約になるため宣言ごとのコメントは不要とする。互換回避、固定寸法、レスポンシブ境界に理由がある場合だけ短く補足する。

## ドキュメント構成

- このリポジトリは個人開発projectである。リポジトリ自身や成果物を`product`、プロダクト、製品と呼ばず、文脈に応じてproject、application、system、実装を使う。外部APIや技術資料の正式名称等、別概念のcanonical termは維持する。
- `README.md`はプロジェクトの入口とし、目的、主な実装、workflow概要、技術スタック、最短setup、文書への導線、主要制約だけを記載する。業務提供中のserviceと誤認させる表現や、詳細な実装説明、作業履歴、監査結果を集約しない。
- アプリの挙動と受け入れ条件は`specs/`内の仕様書で定義する。workflow、state契約、Human Checkpoint、tool、上限、対象範囲を変更する場合は、実装と同じ変更内で該当specを先に更新する。
- `docs/ARCHITECTURE.md`には責務境界、依存方向、state、外部I/O、状態遷移、失敗時挙動と、その設計理由を記載する。
- `docs/DEVELOPMENT.md`には環境構築、環境変数、実行、format、test、依存更新、代表的な変更手順を記載する。掲載commandは現在の構成で実行可能なものに限る。
- `docs/SECURITY.md`にはtrust boundary、data flow、実装済み対策、既知risk、共有環境へ公開する前提条件を記載する。
- `docs/PROJECT_HANDOFF.md`には現時点の決定事項、完了状況、残課題、将来作業を記載し、作業完了時にchecklistを更新する。
- 日付やcommitに依存する監査・評価結果を残す場合は、対象commitを明記して`docs/reports/`へ保存する。公開repositoryには現行仕様と現在の公開候補に対するreportだけを配置し、古い作業記録は残さない。
- 同じ説明を複数文書へコピーせず、詳細を所有する文書へリンクする。
- 公開用の例題は、組織名、人物名、案件、数値を含めて完全に創作し、実在組織の状況や非公開情報を加工した題材を使用しない。
- 構成、role名、model/provider、file path、環境変数、API endpoint、実行commandを変更した場合は、コード変更と同じ変更内でREADME、該当spec、所有するdocsを更新する。
- 文書内のMermaid図、表、directory例は実装と一致させる。網羅的なfile一覧は保守負荷が高いため、責務を理解するために必要な主要pathだけを記載する。
- 文書変更後は相対リンク切れ、旧名称、削除済みentry point、廃止providerやroleへの参照を確認する。

## 実装と検証

- 既存の責務境界とデータ契約を優先し、変更に必要な範囲だけを編集する。
- 実装前に、変更を所有するdirectory・module、主要caller、state・外部I/O・testの境界を確認する。新規fileを作る場合は、既存moduleへ置かない理由を説明できること。

### 境界と抽象化

- abstractionは、契約、invariant、外部I/O、resource lifecycle、trust boundary、test boundaryのいずれかを所有する場合、または意味のある重複を解消する場合に導入する。将来の用途だけを想定したinterface、factory、wrapperは追加しない。
- 共通の型、定数、data contract、invariantには単一の所有moduleを定め、利用側は所有moduleから直接importする。利便性だけを目的としたre-exportは避け、移行用に必要な場合は削除条件を明確にしてcaller移行後に除去する。
- network、database、filesystem、worker、clientなどの長寿命resourceをmodule import時に生成しない。composition rootまたはframework lifecycleで生成・破棄し、transportやhandlerへ明示的に渡す。
- REST、SSE、artifact、UIなどの公開境界へ、内部の可変stateやdictをそのまま渡さない。request schema、内部state、公開用read model・responseを別の契約として定義し、必要な情報だけをprojectionする。
- stateまたはAPI contractを変更した場合は、spec、OpenAPI response model、Frontend type、serialization testを同じ変更内で同期する。意図的に対応関係を持つ別契約には、driftを検出するtestを置く。

- 実装後は、変更したmoduleと隣接callerを対象に、配置、凝集度、依存方向、重複invariant、test容易性をセルフレビューし、`KEEP`、`MERGE`、`SPLIT`のいずれかを判断する。
- セルフレビューで具体的な問題を確認した場合だけ、同じ作業内で最小限の再構成を行い、import、test、所有する文書を同期する。問題がなければ、行数や見た目を理由としたfile移動は行わない。
- 完了報告では、境界を変更した場合は理由と影響を、変更しなかった場合は既存構成を維持した根拠を簡潔に示す。
- Source module の行数は複雑性を調べる弱い signal としてだけ使い、行数だけを理由に分割しない。300 行未満は通常の範囲、300–500 行は凝集していれば許容、500–700 行は変更理由・分岐・state・dependency が増えている場合に責務を確認し、700–1000 行は自然な境界と file 間移動を比較する。1000 行超は原則として分割候補だが、単一 algorithm、生成 code、宣言的 data 等の保持理由を説明できる場合は例外とする。
- 分割は、Agent role、orchestration、data contract、provider・database 等の外部 I/O、persistence、state transition、表示、dependency、lifecycle、security boundary、test boundary 等、変更理由が異なる説明可能な境界で行う。関連する workflow と state update は局所化し、pass-through module、単一用途の factory・interface・wrapper を作らない。
- Review finding は LOC や file 数だけを evidence にせず、具体的な読解困難、coupling、循環、test 困難、重複した invariant、変更影響を示す。
- コメントだけで不具合を覆い隠さず、契約をコードとテストで保証する。
- 実装後は`./scripts/format_code.sh`でRuffとPrettierを適用する。初回setupで`./scripts/install_hooks.sh`を実行し、commit時のformat・lint検査を有効にする。
- pre-commit hookは部分stageの内容を意図せず書き換えないため検査だけを行う。失敗時はhookを迂回せず、整形またはlint違反を修正してからcommitする。
- Pythonコード変更後は、少なくともRuff、Pyright、単体テストを実行する。
- Ruffの`D100`から`D107`で、モジュール、クラス、関数、メソッドの説明欠落を検出する。
- React/TypeScript変更後は、`npm run lint`、`npm run typecheck`、`npm test`、`npm run build`を実行する。
- UIの構造・スタイル変更後は、デスクトップとモバイルの実ブラウザー表示を確認する。
- dependencyまたはsecurity boundaryの変更後と公開review時は`./scripts/check_security.sh`を実行する。
- CIではsecurity gateを通常testから独立したjobとして実行し、先行testの失敗によって監査を省略しない。

## 可読性と日本語の推敲

- 公開文書は英語を入口にし、日本語版と相互にリンクする。更新時は両言語の条件、数値、制約を照合する。
- 状態遷移を説明するときは、仕様の節、遷移を実行する処理、利用者が判断する箇所を区別する。参照先と編集箇所を具体名で示し、反映方法や不一致の扱いが未確認ならその旨を書く。

workflow、状態遷移、REST／SSE、SQLite、仕様書に適用する。Human Checkpoint と公開用 read model の境界を保つ。

### コードと説明の照合

- 停止要求と停止完了、再開と再実行、永続化と通知を名前・コメント・テスト名で区別する。副作用や部分成功を単なる取得・変換として説明しない。
- 関連する型、呼び出し元・呼び出し先、仕様、テストを確認してから、命名の不一致や不要な防御を指摘する。model output、tool result、REST 入力、SSE 再接続、checkpoint 復元の検査を、型や通常経路だけから不要と判断しない。fallback と incomplete の意味を保持する。
- 閾値、上限、retry、fallback の採用理由を推測でコメントへ補わない。根拠が見つからない理由は未確認事項として報告する。
- 名前、コメント、テスト名と実際の動作、複雑な式を毎回確認する。分岐、変数の寿命、責務分割、テストの準備と期待値は変更内容に応じて確認し、短い式やガード節を一律に展開しない。
- Formatter、lint、型検査で検出済みの内容を可読性の指摘として重ねない。レビューだけの依頼ではコードを変更せず、根拠と具体的な誤読・失敗の影響を示す。根拠不足は `Areas not verified`、好みだけの提案は任意事項へ分ける。

### 日本語の意味を保つ推敲

- 主張、条件、例外、否定の対象、数量、順序、比較対象、確実性を保つ。許可・能力・義務・保証、完了した変更・現在の動作・予定を言い換えで入れ替えない。
- 主体、原因、担当、数値、設計意図を資料にないまま補わない。曖昧な箇所は確定できる範囲だけ直し、確認事項は読者向け本文と分けて報告する。
- 技術説明の擬人化や抽象名詞は、実装で確認できる入力・処理・出力・条件へ直す。定着した専門語、数式、識別子、引用は保ち、単語の一律置換は行わない。
- 元の常体・敬体と指定された見出しを保つ。読点や文長の数値目標を強制せず、修飾関係が変わる読点と必要な対比を残す。理由、導出、例、制約を短文化のために削らない。
- 推敲後は原文・資料・diff を照合し、意味の追加・欠落、見出しや参照の破損がないか確認する。既存の表記・コメント規約を優先し、推敲だけを理由に実装や検証の保証範囲を変更しない。

参考は[可読性レビューの記事](https://qiita.com/ZHAOJIAYI/items/cac18ca08732455c0f7d)と [yomiyasu 2.5.0 の固定コミット](https://github.com/nanaism/yomiyasu/blob/8394e099486aaa2e28cf89992e46f5ebe5ed839d/skills/yomiyasu/SKILL.md)。外部スキルの全文・スクリプト・権限設定は導入せず、このプロジェクトに必要な判断基準を記載した。参照先の更新は差分を確認してから採用する。

### 応答終了前の自己レビュー hook

Codex の `.codex/hooks.json` と Claude Code の `.claude/settings.json` は、`Stop` で `scripts/agent_review_stop.py` を実行する。最初の終了要求で同じセッションに可読性と日本語推敲の確認を要求し、`stop_hook_active` が真の継続では再要求しない。対象はその依頼で自分が変更した箇所と最終回答案に限定する。

これは既存の規則を再確認するための hook であり、独立レビューや意味保持の自動判定ではない。yomiyasu の upstream 検査スクリプトは実行しない。ファイルの一括読取・自動書換え・会話ログ保存・別 Agent の起動・外部送信を行わず、既存の Git hook と検証を維持する。

Codex は新規・変更した hook の信頼確認を必要とする。設定後は対象プロジェクトを開き直し、`/hooks` または Settings > Hooks で定義を確認して有効化する。信頼確認前は設定済みでも実行されない。Claude Code もセッションを開き直して `/hooks` で登録を確認する。

## 仕様の理解と階層化した説明

- 非自明な変更の前に、目的、対象外、期待する挙動、失敗条件、完了条件を既存の仕様・Issue・作業記録に整理する。既存資料で判断できる事項は調べて進め、結果を左右する未決事項だけを推奨案と影響を添えて確認する。
- 説明の導線は [仕様索引](specs/README.md) → [アーキテクチャ](docs/ARCHITECTURE.md) → [開発ガイド](docs/DEVELOPMENT.md)・対応するコードとテスト とする。変更の要点から入り、必要な判断だけを掘り下げられるようにする。詳細を複数の文書で管理せず、定義や手順を説明した節へリンクする。
- 主要な設計判断には見出しまたは識別子を付け、採用理由、代替案、成立条件、採用しない場合の影響を、仕様・コード・テストの根拠と結び付ける。Human Checkpoint、停止・再開、内部状態と公開応答、REST／SSE、部分失敗と検証条件を追跡し、未確認の理由を創作しない。
- 計画には対象ファイルと検証方法を示す。実装後は計画との差、検証結果、未確認事項を照合し、説明と実装を同じ変更で整合させる。人間が仕様・理由・限界を説明できるよう補助し、理解が未確認ならその状態を保つ。
- 軽微な修正は短い説明で済ませる。長大な計画、HTML、固定回数のレビュー、新しい文書階層を一律に増やさない。独立レビュー、権限、公開、commit の既存条件を維持し、追加 Agent や外部スキルを自動導入しない。

参考: [仕様の理解を保つ AI 開発手法](https://zenn.dev/avaintelligence/articles/dont-outsource-understanding-to-ai)。説明の導線と確認項目は、このリポジトリ向けの運用である。

## Web UI の選定と運用境界

対話的な Web UI は React・TypeScript と明示的な API 契約を基本とし、Streamlit を新規 UI の既定にしない。
試作や可視化の手軽さだけを理由に選ばず、既存構成、利用者の操作、状態、図と表、失敗時の挙動、検証・配備方法を比較する。
API・必要な永続化の設計を仕様と文書へ接続し、不要な DB やクラウドを追加しない。
実装時は Modern Web Guidance、型検査、API 契約検査、build、実ブラウザーでの操作と表示の確認を行う。

既存の React・TypeScript、FastAPI、REST／SSE、SQLite と specs を維持する。Human Checkpoint、予算、停止、再接続の契約を画面変更と同期し、共有環境への公開は既存の security 条件に従う。

## データ処理の変更

取得・変換・保存を変更する場合は [データ処理の実践手順](docs/DATA_ENGINEERING_PRACTICE.md) を確認する。対象の入力版・粒度・キー、再実行、部分失敗、完成結果の読取り、復旧判定を既存契約に照合し、一時領域の合成入力で検証する。実データや外部 API での実運用と自動テストを区別し、既存の公開・費用・commit 条件を維持する。
