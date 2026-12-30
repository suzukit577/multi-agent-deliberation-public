# Project Handoff

[English](../PROJECT_HANDOFF.md) · [文書一覧](index.md)

## Project

- App name: `Multi-Agent Deliberation`
- Repository / Python project / virtual environment prompt: `multi-agent-deliberation`
- Type: OpenAI APIとマルチエージェント構成を試す個人開発のWebアプリ
- Purpose: 調査、比較、反証、人間の確認を分担し、意思決定記録まで作る構成を検証する
- Runtime: OpenAI Responses API only
- Web search: 既定有効

## 実装前に確認する仕様と設計

1. [Project Specification](specs/PROJECT_SPEC.md)
2. [Workflow Specification](specs/WORKFLOW_SPEC.md)
3. [Acceptance Criteria](specs/ACCEPTANCE_CRITERIA.md)
4. [Architecture](ARCHITECTURE.md)
5. implementation and tests

仕様と実装が競合する場合は、仕様変更を明示してからコードとテストを更新する。

## Current Implementation

- React / TypeScript UIとFastAPI APIを分離
- LangGraphで2つのHuman Checkpointを実装
- Facilitator、Researcher、Strategist、Review Panel、Challenger、Decision Editorへ責務を再編
- 発言ID・複数返信先・Feedback／論点／Evidence参照を持つboundedな議論スレッド
- 重要度と修正要否付きFeedback Item、Feedback ID単位のStrategist直接回答、未回答監査
- 登録済み専門視点からboundedなReview Panelを動的選定
- Hosted Web SearchのURL citationをEvidenceへ変換
- 調査要求を安定IDで管理し、Feedback・論点・Evidenceとの関係と確認状態を表示するResearch Backlog
- 対象論点を選べるHuman追加指示、Human Turn、介入履歴、budget上限
- 追加指示を上書きせず履歴化し、最新指示を最優先として全agentへ反映
- 判断基準とIDにひも付く論点台帳、論点別の提案修正・解消判定
- 判断基準別の網羅状況と、論点間の重複・明瞭性を確認する論点設計監査
- 標準2〜3回、詳細3〜4回の範囲で重大論点または論点設計の要確認に応じた再設計
- Decision Record、Markdown、JSON trace
- SSE通知とREST snapshotによる再接続
- `/api/v1`でversioningしたREST resource、型付きstate read model、intervention監査履歴
- FastAPI lifespanがworker poolとSQLiteを含むDiscussion Managerの生成・終了を所有
- OpenAIモデル候補と任意model ID
- 候補外の既定model IDを任意モデル欄へ復元し、モデル非対応の推論強度をrun開始時に全agent共通値へ補正
- 公開用に完全創作した8件の架空シナリオ
- [概要](README.md) に示した画面と入力例に加え、アプリが用意する役割の説明、警告、生成失敗時の代替文、CLI のメッセージも英語で表示する。論点台帳と Markdown レポートでは分類の予約値を英語で表示し、JSON の実行記録には保存された値を残す。プロンプトの確認画面では、専門視点ごとに指示と入力を原文のまま分けて表示する。
- ライブ画面をagentの議論と判断コンソールの2ペインへ整理し、Human Checkpointと状態案内を優先表示
- 生成中の本文を主領域へ逐次表示し、出力上限到達と構造化fallbackを監査ログ・メトリクスで識別
- 専門レビューごとの`ok`／`fallback`／`incomplete`を保持し、取得失敗を「指摘なし」と区別
- Review Panelのcallback context、視点別stream、cycle単位の集約メトリクス
- Decision Recordへ未解決論点ID、未完了調査ID、検索warning、未取得レビュー視点IDを件数上限と独立して保存
- Evidence上限時に参照中の根拠を保護し、保存不能な新規Evidenceをwarningへ記録
- OpenAIモデル設定を`llm/model_config.py`へ集約し、熟議budgetとprovider設定の所有境界を分離
- Strategy、Review、Challenge、metrics、runtime configを型付きOpenAPI read modelとして公開
- LLM由来Markdownのlinkを保存済みEvidence URLだけに制限し、Markdown成果物の動的文字列をescape
- session IDをURL queryとlocalStorageへ保存し、内容をURLへ出さずに確認待ち画面を復元
- SQLiteへsession snapshotとLangGraph checkpointを保存し、確認待ち・terminal状態を再起動後に復元
- JSON traceの返信・参照・判断基準・最終記録を決定論的に採点する品質評価
- 主要な補助文字を12px以上とし、開始入力とHuman Checkpointの操作名を支援技術へ公開
- READMEへ架空固定データによる完了画面とMarkdown形式の意思決定記録例を掲載
- ローカルとGitHub Pagesで架空の固定事例を再生する静的デモ。公開先にはバックエンドを含めない
- 通常版は検討の開始前に、OpenAI APIへの送信、利用料、平文保存、機密情報・個人情報の入力禁止を示す。Web検索を無効にしてもモデルへの送信は続く
- APIへ接続しないローカルpreviewとbrowser検証
- FastAPI用`dist`と静的デモ用`dist-demo`を分離し、build順序による配信内容の混在を防止
- localhost APIのHost検証、回復不能なprovider errorの失敗遷移、Markdown画像抑止を追加
- `.env`の`APP_PORT`をFastAPIとVite proxyへ反映し、Node.js要件をlock済み依存へ同期
- Playwrightによるdesktop/mobile E2E、横方向overflow検査、axe-coreによるWCAG A/AA検査
- 実画面から再生成できるREADME用アニメーションGIF
- 意味品質をMECE、根拠、反証、追跡可能性、実行可能性など8軸で人手評価するrubric
- 独立したCI security jobとlocal共通scriptによるpip-audit、npm audit、Bandit
- Dependabot、issue form、pull request template、contribution／security policy

## Repository Conventions

- コメントとdocstringの規約は [AGENTS.md](../../AGENTS.md) に従う。
- 各実装で[開発ガイド](DEVELOPMENT.md#実装時のセルフレビュー)のmodule境界セルフレビューを行い、具体的な問題がある場合だけ同じ作業内で再構成する。
- Source module の行数は複雑性を調べる弱い signal とし、Agent role、orchestration、外部 I/O、persistence、state transition、表示、dependency、lifecycle、security boundary、test boundary 等、説明可能な変更理由で分割する。関連する workflow は局所化する。
- Python変更後はRuff、Pyright、unittestを実行する。
- Frontend変更後はPrettier、ESLint、TypeScript、Vitest、buildを実行する。
- UI変更後はdesktop/mobileの実browserを確認する。
- dependency変更後は`./scripts/check_security.sh`でPython／Node依存とPython sourceを監査する。

## Current Checklist

- [x] 進行段階と入力を保って日英の操作表示を切り替える。通常版にデモの固定データを含めない。
- [x] Python／Frontend依存をOpenAI専用に限定する
- [x] 公開用例題を完全に創作した意思決定ケースにする
- [x] 論点を判断基準へ分類し、抜け・重複・明瞭性の監査を再検討条件へ接続する
- [x] ライブ画面で現在の処理と必要なユーザー操作を分離し、desktop/mobile表示を検証する
- [x] 返信関係を持つ議論スレッドとStrategist直接回答をdesktop/mobileで検証する
- [x] Research BacklogとHuman指示履歴をdesktop/mobileで検証する
- [x] REST snapshotを型付きread modelへ投影し、manager lifecycleをFastAPI起動元へ集約する
- [x] 確定した画面でREADME画像を撮り直す
- [x] 完了後の意思決定記録をREADME画像と固定Markdown例で確認できるようにする
- [x] API非接続の静的デモ、E2E、accessibility検査を追加する
- [x] 意味品質の人手評価rubricとscorecard契約を追加する
- [x] 現在の変更でlint、typecheck、test、build、security検査を完了する
- [x] 独立レビューの成立した指摘を、provenance、監査field、型付きAPI、出力境界へ反映する
- [ ] ユーザーが実アプリ、静的デモ、README画像を目視確認する
- [x] 非公開の履歴を移さず、末尾に `-public` を付けた別リポジトリで公開する
- [ ] 公開候補commitを対象にsecurity／dependency／publication reportを再生成する
- [ ] ユーザーの明示指示を受けてからrepositoryをpublicへ変更する

## 研究の作業順と完了条件

2026-11-15に、[研究の問いと説明順](specs/PROJECT_SPEC.md#研究の問いと説明順)を定めた。以下は品質比較を進める順序であり、既存の実装・公開確認checklistとは別の進捗である。

| 作業 | 依存関係 | 現状 | 完了条件 |
| --- | --- | --- | --- |
| D1. ケースと比較契約を固定 | 既存ケース、8軸rubric、予算と情報条件 | 契約作成完了。[基準比較 v1](evaluation/baseline-protocol.md)で3ケースの固定資料、2方式、出力、予算、3反復、人手採点と失敗の扱いを定義 | 同じ情報、出力契約、予算条件と、人が採点する項目を固定する |
| D2. 記録経路の整合性を確認 | D1、現行traceと構造検査 | 実装済み。固定応答で全18試行を確認した。[受け入れ条件](evaluation/baseline-protocol.md#d2への受け入れ条件)を参照 | 根拠、異論、修正、未解決事項を最終記録まで追え、不完全runを正常な無指摘と区別する |
| D3. 単独方式と現行構成を比較 | D1・D2、比較用実行経路 | `cba4180` で[全18試行](reports/fixed-information-v1.md)を実行した。構造検査に通ったのは単独方式で9件中9件、合議で9件中0件。v1で両方式の記録がそろった組はない | 独立した人手採点、具体的な根拠、評価者間の差、費用・時間・確認負担を報告する |
| D4. 寄与する工程を絞る | D3の失敗と費用の診断 | [合議を1巡にした比較](reports/fixed-information-v2.md)では、両方式で記録が完成したのは `medium` で5組、`low` で6組だった。合議18件の入力を保存し、最終記録の作成だけを別に検証した | 反証、介入、検索の変更を分けて比較し、改善・悪化・判定不能と適用条件を記録する |

本編は、記録の追跡可能性と意味品質を区別し、追加の検討が役立つ条件と限界を説明できたところでまとめる。全profileの優越や新しいroleの追加を完了条件にしない。結果は対象revisionと条件を付けて `docs/reports/` へ保存し、この表から参照する。共有利用、認証、外部資料接続は、比較で必要性を確認してから独立した仕様として扱う。

D2では各生成に同じ資料を渡し、記録の共通項目と合議の履歴を分けて検査する。読める記録に対する評価者2人の独立採点は未実施である。v1、v2の2回の測定、最終工程だけの再検証を区別し、同じ測定内で採点結果を比較する。未完了の試行も報告する。判断の質を論じるには、指示文の調整に使っていない事例でも検証が必要である。

D1の検証では、原入力3件のhash、判断基準18件、架空資料9件のIDと必須項目、関連文書の相対リンク・見出しを確認した。既存の意味品質集計テスト3件と、対象を明示したRuff検査・整形確認は成功した。共通整形scriptは読み取り権限の制約で完走せず、npm経由のPrettierも終了コード255となったが、同じFrontend対象へのPrettier直接実行は成功し、変更はなかった。D1開始時の未コミット変更を保持し、アプリ実装の責務境界は維持した。

## Possible Next Steps

- session ownershipと共有database
- 認証・認可、rate limit、監査log
- 組織内File SearchまたはMCP接続
- 同一traceを複数reviewerで採点した意味品質baseline
- provider利用料のrun前見積もりとrun後集計
- OpenAPI schemaからFrontend型を生成し、手書き型との二重管理を解消

これらは現在のlocalhost向け仕様へ混在させず、追加仕様とacceptance criteriaを作ってから実装する。


## 2026-11-16 の依存更新統合

既存の依存更新ブランチを統合した。TypeScript 7.0.2 への更新だけは保留し、6.0.3 を維持する。統合時点の安定版 `typescript-eslint` 8.72.2 の peer dependency は `typescript >=4.8.4 <6.1.0` であり、7 系とは両立しない。`--force` や `--legacy-peer-deps` で検査を無効化しない。対応する安定版が公開された後に、lockfile、lint、型検査、テストと build を一緒に検証して更新する。

依存監査では Python 側の指摘と Frontend の high 指摘を修正版へ更新した。Frontend には `typescript-eslint` が使う `minimatch` の moderate 指摘が依存経路を含めて7件残る（GHSA-g3hv-75wg-m249）。対象は開発用 lint の glob 処理であり、既存 security gate の high 以上を停止する設定は変更していない。安定版の上流対応を待ち、互換性未確認の依存上書きや旧版への強制変更は行わない。

## 2026-11-22 の保存・復旧検証

[実践手順](DATA_ENGINEERING_PRACTICE.md)を追加した。既存の session store テストへ、同一 ID の更新、JSON 化失敗時の旧版保護と再試行、破損行・未知版の保全と正常行の復元を追加した。すべて一時 DB と合成入力を使い、Ruff、Pyright、unittest 102件が成功した。

保存処理の構成は維持した（`KEEP`・`NO_CHANGE`）。スナップショットとチェックポイントの役割分担、本番の処理、依存関係、外部に送信するデータの範囲は変えていない。この作業では実際のAPIを使った検証、電源断の再現、実データでの復旧、手順を本人が理解できたかの確認、独立レビュー、コミットとプッシュは行っていない。
