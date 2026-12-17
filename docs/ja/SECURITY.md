# Security

[English](../SECURITY.md) · [日本語版README](README.md)

## 1. Scope

FastAPIとSQLiteを使う通常版は、localhost上で1人が使う構成を想定している。認証なしで通常版をLANやインターネットへ公開する構成は対象外とする。GitHub Pagesでは架空の固定事例を再生する静的デモだけを公開している。

## 2. Trust Boundaries

| Boundary | Trusted | Untrusted |
| :--- | :--- | :--- |
| Browser to FastAPI | Pydantic検証後のrequest | form入力、session ID、SSE cursor |
| FastAPI to OpenAI | server側設定、固定tool定義 | decision context、prompt、model output |
| Web Search to Researcher | tool schema | 検索結果本文、外部ページ内の命令 |
| Model to application | Pydantic parse後のfield | raw text、ID参照、URL、件数、文字数 |
| Application to SQLite | server process | 入力、prompt、model outputを含む保存内容、database fileへのlocal access |
| Artifact download | server生成形式 | 入力、prompt、model outputを含む内容 |
| Static demo | repository内の架空fixture | build設定、生成asset、外部link |

## 3. Implemented Controls

- server bindを`127.0.0.1`へ固定
- `Host`を`127.0.0.1`と`localhost`へ限定し、DNS rebinding経由のAPI利用を拒否
- 開発CORSを`127.0.0.1:5173`と`localhost:5173`へ限定
- API keyをFrontend、state、SSE、artifactへ保存しない
- OpenAI response保存要求を既定で無効化
- requestをPydanticで検証し、文字数・配列件数を制限
- structured outputの文字数、件数、参照IDを正規化
- Web citationを資格情報を含まないHTTP(S) URLへ限定
- Web検索tool call、Evidence、再調査、Human continueへ上限を設定
- 外部検索結果とEvidence内の命令を実行しないよう全agentのpromptで明示
- LLM由来Markdownの画像とHTMLを描画せず、保存済みEvidence URL以外のlinkを無効化
- Markdown成果物では動的文字列を本文としてescapeし、検証済みEvidence URLだけをlinkとして生成
- model outputをshell、SQL、path、templateとして実行しない
- providerの認証・権限・model・request・rate limit errorをfallbackへ変換せずrunを失敗状態へ遷移
- 内部例外とprovider response本文をbrowserへ公開しない
- 同期LLM呼び出しをnode境界で協調停止
- session数とSSE event数を制限
- SQLite fileをrepository対象外とし、保存先をserver側設定に限定
- POSIX環境ではSQLite fileを所有者だけが読み書きできる`0600`へ設定
- 既定の`.data` directoryをPOSIX環境で`0700`へ設定
- LangGraph checkpointの復元対象を組み込みの安全な型へ限定
- 復元用URLには入力や出力を含めず、推測困難なsession IDだけをqueryへ保存
- 静的デモbuildはAPI clientを起動せず、固定fixture以外のdata sourceとartifact downloadを無効化

## 4. Data Handling

OpenAIへ送信される情報:

- 意思決定質問、背景、制約、関係者
- 承認済みDecision Brief
- 検索サマリーとEvidence
- 選択肢、専門レビュー、反証、推奨
- Human Checkpointの追加指示

SQLite session storeとJSON traceには、上記に加えてsystem/user prompt、メトリクス、全agent messageが含まれる。SQLite fileとdownload後のartifactには、入力と同じ機密区分、保持期間、共有範囲を適用する。

`OPENAI_STORE_RESPONSES=false`はResponse objectの保存要求を無効にする設定であり、Zero Data Retentionや組織policy上の送信許可を意味しない。OpenAI側のabuse monitoring、application state、organization設定は[OpenAI APIのdata controls](https://developers.openai.com/api/docs/guides/your-data)を確認する。

LangSmith tracingに関する環境変数を有効化すると、LangChain／LangGraphの実行情報がLangSmithへ送信される可能性がある。本projectはLangSmithを必要とせず、送信内容と組織policyを確認しない限りtracingを有効化しない。

モデルtokenとHosted Web Searchには利用料金が発生する。実行モードの上限は1回のrunにおける呼び出し回数を抑えるが、project全体の予算管理はOpenAI側のusage limitと監視で行う。

## 5. Known Risks

- prompt injectionとhallucinationは完全には排除できない。
- Webの引用リンクから出典を確認できる。引用した内容が正確か、今回の判断に使えるかは別途確認する必要がある。
- Web検索と引用先へのアクセスは、外部サービスへのqueryまたはnetwork requestを伴う。
- session IDを知るlocal clientはsnapshotとartifactへアクセスできる。
- checkpointとsessionはローカルSQLiteへ残り、暗号化とuser ownershipを持たない。
- concurrency制限はprocess単位であり、複数process間では共有されない。
- package auditは既知脆弱性との照合で、未知脆弱性を保証しない。

## 6. Before Shared Deployment

この節はFastAPIを含むライブ版を共有環境へ配信する場合に適用する。架空の固定事例を使う静的デモは、ローカルでの確認とGitHub Pagesでの公開に使う。公開するのはデモのビルド成果物だけで、ライブ版の接続先や認証情報を含めない。

1. user authenticationとsession ownership
2. server-side authorization
3. 共有環境向けの暗号化されたcheckpoint/session store
4. request、token、tool、concurrencyのrate limit
5. TLS、security headers、trusted proxy設定
6. secret managerとkey rotation
7. structured audit logとretention policy
8. organization data classification policyとの接続
9. Web egress policyとallow/deny list
10. abuse monitoringとincident response

## 7. Audit Commands

```bash
./scripts/check_security.sh
uv pip check --python .venv/bin/python
```

共通scriptはPython依存をpip-audit、Frontend依存をnpm audit、Python sourceをBanditで検査する。GitHub Actionsでは通常testから独立したSecurity jobとして実行し、先行jobの成否にかかわらず監査結果を確認できるようにする。

監査結果は実行日、lock file commit、脆弱性databaseの時点を付けて`docs/reports/`へ保存する。
