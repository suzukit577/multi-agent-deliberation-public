# Multi-Agent Deliberation

[English](../../README.md) · [文書一覧](index.md)

画面は初回に英語で開きます。上部の **日本語** または **English** で表示を切り替えても、編集中の文面、進行段階、議論の内容は変わりません。選択式の入力例、生成に失敗したときの代替メッセージ、デモの応答は英語です。エージェントには質問と同じ言語で回答するよう指示します。生成結果は実行ごとに変わることがあります。監査ログでは、日本語の指示を含む実際のプロンプトを確認できます。[日本語の入力例](examples/README.md)も用意しています。

Multi-Agent Deliberationは、複数のAIエージェントと人が一つの相談を検討し、判断の根拠や残った異論を記録する個人開発のWebアプリです。

エージェントは前提を整理し、公開情報を調べ、選択肢を比較します。専門分野ごとのレビューと反証を経て、検討結果を記録します。途中で前提を修正したり、追加調査を指示したりできます。人が確認しながらAIに作業を分担させると、前提の抜けや根拠の不足をどこまで見つけられるかを調べています。

> 生成結果は判断材料です。重要な事実、数値、権限、法務・情報管理上の条件は、権限を持つ人が確認してください。

![Multi-Agent Deliberationの静的デモ](../assets/multi-agent-deliberation-demo.gif)

[各段階の役割](specs/PROJECT_SPEC.md#研究の問いと説明順)は、前提の整理から意思決定の記録までを例に説明しています。エージェントが1つの場合と比べて記録の質が上がるかは未検証です。[比較の手順と完了条件](PROJECT_HANDOFF.md#研究の作業順と完了条件)に沿って検証します。

[初回の比較](reports/fixed-information-v1.md)では、標準の合議（Standard）は9試行すべてで、判断記録を作る前に20万トークンの上限を超えました。[合議を1巡にした比較](reports/fixed-information-v2.md)では、Quickの回答の詳しさを `medium` にすると9件中5件、`low` にすると9件中6件で記録が完成しました。単独方式は各測定で9件すべてが完成し、費用も合議を下回りました。

## 出力例

検討を終えると、推奨案とその根拠、比較した選択肢、異論、前提、リスク、残る課題、担当者と対応時期を確認できます。[Markdown形式の記録例](decision-record-example.md)は、表示形式を示すために架空の事例から作成しました。実際のモデルの出力ではありません。

![意思決定記録の表示例](../assets/multi-agent-deliberation-result.png)

## 静的デモ

[架空の相談事例をブラウザーで見る](https://suzukit577.github.io/multi-agent-deliberation-public/) · [配信するライブラリのライセンス](https://suzukit577.github.io/multi-agent-deliberation-public/third-party-licenses.txt)

ローカルで同じデモを動かすには、リポジトリを取得してルートディレクトリで次のコマンドを実行します。APIキーやPython環境は不要です。デモはREST、SSE、OpenAI API、SQLiteに接続しません。

```bash
npm --prefix frontend ci
npm --prefix frontend run build:demo
npm --prefix frontend run preview:demo
```

ブラウザーで`http://127.0.0.1:4173`を開き、「Discussion」（議論）、「Decision」（判断）、「Final record」（最終記録）の順に切り替えます。夜間のオンライン相談枠を導入する案について、反証担当の指摘と、人が判断する項目、試行を停止する条件を確認できます。各画面の内容は固定です。

## クイックスタート

Python 3.13、Node.js 22.22.2、`uv`、OpenAI APIキーを用意します。入力内容と検討途中の結果はOpenAI APIに送信されます。機密情報や個人情報は入力しないでください。

```bash
git clone https://github.com/suzukit577/multi-agent-deliberation-public.git
cd multi-agent-deliberation-public

uv venv --python 3.13 --prompt multi-agent-deliberation .venv
source .venv/bin/activate
uv sync --locked

npm --prefix frontend ci
npm --prefix frontend run build

cp .env.example .env
```

`.env`の`OPENAI_API_KEY`を設定し、アプリを起動します。

```bash
uv run --locked python -m backend
```

ブラウザーで`http://127.0.0.1:8000`を開きます。OpenAPI UIは`http://127.0.0.1:8000/api/docs`で確認できます。環境変数の全項目、開発用の分離起動、検証手順は[開発ガイド](DEVELOPMENT.md)を参照してください。

1巡の合議を短い回答で試すには、サーバーを起動する前に `.env` で `OPENAI_VERBOSITY=low` を設定し、画面で **Quick** を選びます。初期設定は Standard です。[比較用コマンド](evaluation/README.md#1巡で終える比較v2)は資料を固定し、Web検索を無効にします。費用の見積もりに基づく停止判定は、このコマンドだけに適用します。

## 主な実装

**調査と比較**

- 相談内容から、何をどの基準で決めるか、何を調べるかを整理します。
- 調査する質問をResearch Backlogで管理します。OpenAI Responses APIのWeb検索結果を、質問と根拠（Evidence）に関連付けます。
- 現状維持や限定導入を含む2〜4案を同じ基準で比較します。財務、セキュリティ、運用など、相談内容に合う分野からレビューの担当を選びます。

**反論と修正**

- レビューを取得できなかった場合や出力が不完全だった場合は、「指摘なし」と区別します。どの分野の意見を得られなかったかは最終記録にも残ります。
- 反証担当は、未検証の前提、重大な反論、失敗しうる状況を挙げます。レビューと反証の指摘にはそれぞれFeedback IDを付け、重要度と修正の要否を記録します。
- 選択肢の設計担当は、重要な指摘のうち修正を要するものに限り、同じ検討サイクル内で回答し、案を修正します。
- 重要な論点はIDで判断基準と結び付け、未解決、解決、リスク受容のいずれかを記録します。進行役が判断基準ごとの見落としや、論点の重複・曖昧さを確認します。

**人による確認と記録**

- 画面の左右に議論と判断用のパネルが並びます。発言の返信関係、判断の状況、確認が必要な箇所（Human Checkpoint）、前回案からの変更と各論点への対応を確認できます。
- 追加で検討する論点は人が選びます。指示は履歴に残り、すべてのエージェントが新しい指示を優先します。
- 進行役は根拠と異論を整理して推奨案を示します。人が承認すると、根拠、反対意見、リスク、担当、時期に加え、未解決の論点、未完了の調査、警告を意思決定記録に保存します。
- 送信したプロンプト、構造化出力、トークン数、処理時間を確認できます。レポートはMarkdown、実行履歴はJSONでダウンロードできます。
- 確認待ちと完了済みの検討はSQLiteに保存し、サーバーの再起動後に復元します。

## 検討の流れ

```mermaid
flowchart TD
    A[検討内容を入力] --> B[進行役: 判断の前提を整理]
    B --> C{人が前提を確認}
    C --> D[調査担当: 公開情報を調査]
    C -->|Web検索なし| E[選択肢を設計]
    D --> E
    E --> F[専門視点ごとに並列レビュー]
    F --> G[反証担当: 前提とリスクを検証]
    G --> R{修正が必要な重要指摘がある}
    R -->|あり| S[選択肢設計: 回答・修正]
    R -->|なし| H[進行役: 推奨案を統合]
    S --> H
    H -->|重要な根拠が不足| D
    H -->|重大論点または論点設計に要確認| E
    H --> I{人が最終案を確認}
    I -->|追加指示と未処理の調査要求| D
    I -->|追加指示のみ| E
    I -->|承認| J[記録担当]
    J --> K[意思決定記録]
```

テーマに応じて、登録済みの専門視点から最大3つを選びます。各発言にはID、宛先、複数の返信先、関連するFeedback・論点・調査要求・Evidenceを持たせます。修正が必要な重要Feedbackがある場合だけ、選択肢設計がFeedback IDごとに直接回答してから進行役が統合します。人の追加指示は最新を最優先し、矛盾しない過去指示も継続条件として残します。最低サイクル後は、重大な未解決論点か、論点の抜け・重複・曖昧さが残る場合だけ上限内で検討を続けます。

## システム構成

```mermaid
flowchart LR
    UI[React / TypeScript] <-->|REST + SSE| API[FastAPI]
    API --> SESSION[Session + Worker]
    SESSION --> RUNNER[DiscussionRunner]
    RUNNER --> GRAPH[LangGraph + Checkpoint]
    GRAPH --> AGENTS[Specialized agents]
    AGENTS --> OPENAI[OpenAI Responses API]
    OPENAI --> SEARCH[Hosted Web Search]
```

フロントエンド、HTTP session、グラフ実行、エージェント、OpenAI接続を分離しています。API keyはブラウザーへ渡しません。画面更新後は`/api/v1`のREST snapshotから状態を復元し、進行中の更新はSSEで受け取ります。詳細は[アーキテクチャ](ARCHITECTURE.md)と[HTTP API仕様](specs/API_SPEC.md)を参照してください。

## AIの分担

| 役割 | 担当する処理 |
| :--- | :--- |
| 進行役 (`facilitator`) | 判断の前提作成、論点台帳と論点設計の監査、追加調査判定、推奨案の統合 |
| 調査担当 (`researcher`) | Web検索、引用可能な根拠の収集、矛盾・不足の明示 |
| 選択肢設計 (`strategist`) | 実質的に異なる選択肢の設計、暫定推奨、レビュー・反証への回答 |
| 専門レビュー (`review_panel`) | 選定された専門視点ごとの独立・並列評価 |
| 反証担当 (`challenger`) | 前提、根拠、反対意見、失敗条件の検証 |
| 記録担当 (`decision_editor`) | 論点の決着を含む判断経緯を意思決定記録へ編集 |

## 実行モード

| モード | 専門レビュー | 検討サイクル | 調査回数 | 追加検討 | 用途 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| 短時間 (`focused`) | 2 | 1 | 最大1 | 最大1 | 少ない呼び出しで流れを試す |
| 標準 (`standard`) | 3 | 2〜3 | 最大2 | 最大2 | 重大論点と論点設計に応じて再設計する |
| 詳細 (`thorough`) | 3 | 3〜4 | 最大3 | 最大3 | 反証と再設計を重ねる |

Web検索は既定で有効です。開始画面から無効化でき、その場合は提供された背景だけで比較を進めます。

## データとAPI利用

- 入力した質問、背景、制約、関係者、Human Checkpointの指示、途中成果物はOpenAI APIへ送信されます。組織のデータ分類・送信方針を確認し、機密情報や個人情報を不用意に入力しないでください。
- モデルの入出力tokenに加え、Web検索にはtool callと検索content tokenの料金が発生します。開始前に[OpenAI API Pricing](https://developers.openai.com/api/docs/pricing)とprojectの利用上限を確認してください。
- `OPENAI_STORE_RESPONSES=false`を既定とし、Response objectの保存を要求しません。ただし、これだけでZero Data Retentionを保証するものではありません。保持条件は[OpenAI APIのdata controls](https://developers.openai.com/api/docs/guides/your-data)を確認してください。
- Web検索結果は未信頼入力です。引用をクリックして原文、公開日、適用範囲を人が確認してください。

## 技術スタック

| 層 | 技術 |
| :--- | :--- |
| Frontend | React 19、TypeScript 6、Vite 8、Lucide React |
| API | Python 3.13、FastAPI、Uvicorn、Pydantic |
| Orchestration | LangGraph、LangChain Core |
| Model and tools | OpenAI Responses API、Hosted Web Search |
| Live updates | Server-Sent Events、REST snapshot |
| Local storage | SQLite、LangGraph SQLite Checkpoint |
| Test | unittest、Vitest、React Testing Library、Playwright、axe-core |
| Quality | Ruff、Pyright、ESLint、Prettier、pre-commit hook |
| Dependency management | uv、`pyproject.toml`、`uv.lock` |
| Security checks | pip-audit、npm audit、Bandit |

## ディレクトリ構成

主要な責務と実装の入口だけを示します。詳細な依存方向とstate ownershipは[アーキテクチャ](ARCHITECTURE.md)を参照してください。

```text
.
├── frontend/
│   ├── src/
│   │   ├── components/        # 議論、判断状態、Human CheckpointのReact UI
│   │   ├── demo/              # API非接続の公開用fixtureと再生UI
│   │   ├── domain/            # REST snapshotに対応するFrontend型
│   │   ├── api.ts             # REST client
│   │   └── useDiscussion.ts   # session復元、SSE購読、ユーザー操作
│   └── e2e/                   # 静的デモのbrowser・accessibility test
├── backend/
│   ├── app.py                 # FastAPI composition rootとresource lifecycle
│   ├── discussion_routes.py   # 議論resourceのREST／SSE endpoint
│   ├── manager.py             # session、worker、永続化の調停
│   ├── state_views.py         # 内部stateから公開read modelへのprojection
│   └── session_store.py       # SQLite session snapshot
├── services/
│   ├── discussion_runner.py   # UI非依存のnode実行とinterrupt再開
│   └── discussion_models.py   # application serviceの実行契約
├── deliberation/
│   ├── state.py               # LangGraph state契約
│   ├── config.py              # 実行profileとbudget
│   ├── ids.py                 # state内の接頭辞付き連番ID規則
│   ├── workflow.py            # node接続、routing、Human Checkpoint
│   ├── nodes.py               # agent実行とstate更新
│   └── roles.py               # 専門視点registry
├── agents/                    # role別prompt構築、OpenAI呼び出し、出力正規化
├── llm/                       # OpenAI client、モデル候補、推論強度補正
├── prompts/                   # role別のsystem／user prompt template
├── utils/                     # 入力防御、metrics、artifact、prompt読込
├── evaluation/                # trace整合性検査と人手の意味品質rubric
├── examples/                  # 完全に架空の入力例
├── specs/                     # ワークフローと API の仕様、受け入れ条件
├── tests/                     # API、workflow、prompt、永続化の回帰テスト
├── docs/                      # architecture、security、開発・引き継ぎ文書
│   └── reports/               # commitを特定した監査結果
├── scripts/                   # format、security検査、Git hookの補助script
├── .github/                   # CI、依存更新、issue／PR template
├── cli.py                     # Human Checkpointを自動承認するCLI入口
├── settings.py                # 環境変数と実行時設定
└── pyproject.toml             # Python依存とtool設定
```

## CLI実行

```bash
uv run --locked python cli.py \
  --example 01_market_entry \
  --profile standard \
  --reasoning-effort medium \
  --output decision.md \
  --trace trace.json
```

CLIは2つのHuman Checkpointを自動承認します。対話的にBriefを編集したり追加検討したりする場合はWeb UIを使用してください。

取得したtraceの参照整合性と成果物の構造品質は、追加のLLM呼び出しなしで確認できます。

```bash
uv run --locked python -m evaluation.trace_quality trace.json
```

人が意味品質を同じ観点で比較するrubricとscorecard契約は[Evaluation](evaluation/README.md)を参照してください。

## 検証

```bash
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pyright
uv run --locked python -m unittest discover -v
uv pip check --python .venv/bin/python
./scripts/check_security.sh

cd frontend
npm run format:check
npm run lint
npm run typecheck
npm test
npm run build
npm run build:demo
npm run check:build-boundary
npx playwright install chromium
npm run test:e2e
```

自動整形を適用する場合は、repository rootで`./scripts/format_code.sh`を実行します。

security gateの対象と結果の読み方は[セキュリティ](SECURITY.md)に記載しています。

## ドキュメント

- [仕様](specs/README.md): アプリの挙動、workflow、受け入れ条件
- [HTTP API仕様](specs/API_SPEC.md): versioning、resource、介入、error、SSE契約
- [アーキテクチャ](ARCHITECTURE.md): 境界、state、SSE、検索引用、失敗時挙動
- [開発ガイド](DEVELOPMENT.md): setup、実行、test、変更手順
- [SQLコーディング規約](SQL_STYLE.md): SQLiteのparameter binding、schema、transaction、保存境界
- [セキュリティ](SECURITY.md): trust boundary、data flow、公開条件
- [評価](evaluation/README.md): trace整合性検査と人手の意味品質rubric
- [プロジェクト引き継ぎ](PROJECT_HANDOFF.md): 現在地、決定事項、残課題

## 現在の制約

- SQLiteはローカルの平文fileです。入力、prompt、生成結果と同じ機密区分で扱う必要があります。
- 実行中のLLM呼び出しはserver再起動後に自動再開しません。確認待ち・完了済みの検討だけを復元します。
- 認証、認可、user別session ownership、rate limitは未実装です。既定bindはloopbackです。
- GitHub Pagesで公開するのは架空の固定事例を使う静的デモだけです。デモはローカルでも動かせます。通常版のFastAPIとSQLiteは公開していません。
- Web検索結果は未信頼入力として扱いますが、prompt injectionやhallucinationを完全には排除できません。
- LLM由来Markdownでは保存済みEvidence URLだけをリンクとして有効化します。リンク先の内容自体は人が確認する必要があります。
- 外部サービスへの書き込み、File Search、MCP、組織内データ接続は行いません。
- JSON traceには入力、prompt、agent出力、人間の指示が含まれるため、入力と同じ機密区分で扱う必要があります。

## License

本ソフトウェアは[MIT License](../../LICENSE)で提供します。[8件の入力例](examples/README.md)と静的デモは架空の事例です。実行時のWeb検索で参照した記事や図表は同梱していません。引用元のコンテンツを再利用するときは、出典ごとの利用条件を確認してください。依存ライブラリとOpenAI APIにも、それぞれの利用条件が適用されます。

## 保存データの運用

[セッションの保存・再起動・復旧](DATA_ENGINEERING_PRACTICE.md)を参照してください。
