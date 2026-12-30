# Development Guide

[English](../DEVELOPMENT.md) · [日本語版README](README.md)

## 1. Prerequisites

- Python 3.13
- Node.js 22.22.2（`frontend/.nvmrc`）
- OpenAI API key
- `uv`

## 2. Setup

```bash
uv venv --python 3.13 --prompt multi-agent-deliberation .venv
source .venv/bin/activate
uv sync --locked

cd frontend
npm ci
cd ..

cp .env.example .env
./scripts/install_hooks.sh
```

Windows PowerShellでは仮想環境を次のように作成する。

```powershell
uv venv --python 3.13 --prompt multi-agent-deliberation .venv
.\.venv\Scripts\Activate.ps1
uv sync --locked
```

## 3. Environment

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `OPENAI_API_KEY` | none | OpenAI SDK authentication |
| `OPENAI_MODEL` | `gpt-6.1-sol` | 開始画面の既定モデル |
| `OPENAI_REASONING_EFFORT` | `low` | `none`、`low`、`medium` |
| `OPENAI_VERBOSITY` | `medium` | OpenAI response verbosity |
| `OPENAI_STORE_RESPONSES` | `false` | API側response保存要求 |
| `APP_PORT` | `8000` | loopback server port。Vite proxyも同じ値をrootの`.env`から読む |
| `APP_DB_PATH` | `.data/multi-agent-deliberation.sqlite3` | local session/checkpoint SQLite file |

API keyをargument、Frontend env、LangGraph stateへ渡さない。OpenAI SDKがserver processの環境変数から直接読み取る。

SQLiteには入力、prompt、生成結果が保存される。機密情報を含む検討では保存先の権限と削除方法を事前に確認する。

## 4. Run

Production buildをFastAPIから配信する場合:

```bash
cd frontend && npm run build && cd ..
uv run --locked python -m backend
```

FrontendをHMR付きで開発する場合:

```bash
# terminal 1
uv run --locked python -m backend

# terminal 2
cd frontend
npm run dev
```

APIへ接続しない静的デモを確認する場合:

```bash
cd frontend
npm run dev:demo
```

`http://127.0.0.1:4173`を開く。固定fixtureだけを使い、`.env`とOpenAI API keyは不要である。

`npm run build`はFastAPIが配信する`frontend/dist`、`npm run build:demo`はローカル検証用の`frontend/dist-demo`へ出力する。demo build後もFastAPIの配信内容は変わらない。

## 5. Source Quality and Boundary Review

実装前に[作業指針](AGENTS.md)を確認する。

- Pydantic はクラスの docstring をスキーマの説明に使うことがある。各エージェントの出力と固定資料の比較に使うクラスでは、モデルへ渡す日本語の説明を `model_config` に明記する。クラスの説明を編集したら `model_json_schema()` を照合し、実験条件が変わっていないことを確かめる。
- Python module、class、function、methodへ英語のdocstringを付ける。
- 非自明な制約、fallback、状態遷移、外部API挙動には理由コメントを付ける。
- TypeScriptのexport関数、hook、主要componentへ責務コメントを付ける。
- Source module の行数は複雑性を調べる弱い signal とし、責務、変更理由、dependency、state lifecycle、security boundary、test boundary で分割する。関連する workflow は局所化し、行数合わせの pass-through module を作らない。
- prompt templateへコードコメントを混在させない。

### 実装時のセルフレビュー

各変更で次の順序を守る。

1. 実装前に、変更する処理をどのディレクトリ、どのモジュールに置くかを確認し、主な呼び出し元と関連テストを特定する。
2. 共通契約の所有module、公開APIと内部stateの分離、長寿命resourceの生成・破棄箇所を確認する。
3. 既存moduleへ追加するか新規moduleへ分けるかを、変更理由、state ownership、外部I/O、lifecycle、security、test boundaryで判断する。
4. abstractionが現在の契約や重複を解決しているかを確認し、将来用途だけのinterfaceやwrapperを追加しない。
5. 実装後に、変更moduleと隣接callerを`KEEP`、`MERGE`、`SPLIT`の観点で見直す。
6. 循環依存、重複invariant、過剰な引数受け渡し、変更理由の混在、test困難のいずれかが確認できる場合だけ再構成する。
7. APIまたはstate契約を変更した場合は、spec、response model、Frontend type、serialization testを同期する。
8. 再構成した場合はimport、test、directory例、architectureを同じ変更内で更新する。不要な場合は既存境界を維持する。
9. 完了報告へ、実施した境界変更または現状維持の根拠を記載する。

行数だけでは再構成の根拠にならない。単一consumerであっても、data contract、provider、persistence、trust boundaryを明示するmoduleは維持できる。一方、責務を持たないpass-through moduleや、移動を増やすだけのsingle-use wrapperは統合を検討する。

自動整形:

```bash
./scripts/format_code.sh
```

pre-commit hookは検査だけを行う。失敗時はhookを迂回せず、formatまたはlint違反を修正する。

## 6. Verification

Python:

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright
uv run --locked python -m unittest discover -v
uv run --locked python -m compileall -q backend agents deliberation evaluation llm services utils tests cli.py settings.py
uv pip check --python .venv/bin/python
```

Frontend:

```bash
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

`npm run test:e2e`は`dist-demo`をbuildしてからVite previewで配信し、source用dev serverではなく実artifactを検査する。

Security:

```bash
./scripts/check_security.sh
```

UI構造またはCSS変更時は、Playwrightに加えてdesktopとmobileの実browser表示、overflow、操作、console errorを確認する。

CLIまたはUIから取得したJSON traceの構造品質を確認する場合:

```bash
uv run --locked python -m evaluation.trace_quality trace.json
```

この評価は参照整合性とfield充足を対象とし、推奨内容の正しさを自動判定しない。意味品質の比較は[`evaluation/README.md`](evaluation/README.md)の人手rubricを使う。

GitHub Actionsの`quality` workflowも同じ静的検査、単体テスト、Frontend buildをAPI keyなしで実行する。外部OpenAI APIを使う評価はCIへ含めず、費用と送信データを確認したうえで明示的に実施する。

## 7. Dependency Updates

Pythonの直接依存または開発依存を`pyproject.toml`で変更し、lockを再生成する。

```bash
uv lock
uv sync --locked
```

Frontendは`frontend/package.json`を変更し、`npm install`で`package-lock.json`を更新する。

更新後は通常検証に加えて共通security gateを実行する。

```bash
./scripts/check_security.sh
```

## 8. Change Guide

### Add a review perspective

1. `deliberation/roles.py`へ登録する。
2. mandateを他の視点と重複しない範囲へ限定する。
3. Brief APIとFrontendのpickerでIDが往復することをテストする。

### Change workflow routing

1. `specs/WORKFLOW_SPEC.md`を先に更新する。
2. `deliberation/workflow.py`の純粋routing関数を変更する。
3. budget上限とHuman Checkpointの回帰テストを追加する。

### Add an external tool

1. trust boundary、必要権限、最大呼び出し数、失敗時挙動を仕様化する。
2. tool利用を単一agentへ限定する。
3. tool resultを未信頼入力として正規化する。
4. UIとDecision Recordで出典または実行結果を監査可能にする。

## 9. Test Boundaries

自動テストは実OpenAI APIを呼ばない。schema、prompt format、state初期化、routing、fallback、citation抽出、Human Checkpoint、SSE、成果物、Frontend契約を固定fixtureで検証する。

モデル可用性、API権限、課金、検索品質、実ネットワーク遅延は、明示的な実API評価として別に実施する。

## データの保存と復旧

[セッションの保存・再起動・復旧](DATA_ENGINEERING_PRACTICE.md)で、snapshot と checkpoint の責務、再保存、破損行、検証手順を確認する。
