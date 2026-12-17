# Code Review Policy

## 目的

Multi-Agent Deliberationの独立reviewで、requirement、workflow、LLM・tool境界、state、REST／SSE、SQLite、公開条件を照合するための基準を定める。Review中は原則としてfileを変更しない。

## Reviewの入力

1. Requirementとacceptance criteria。
2. Baseとhead、または対象Git diff。
3. 関連するspec、architecture、security文書。
4. 実行済みのtest／evalと未確認領域。

## Review dimensions

1. **Requirement correctness**：期待する挙動、failure behavior、上限、完了条件を満たすか。
2. **Workflow and state**：node、routing、interrupt、resume、Issue Ledger、state ownership、idempotencyが仕様と一致するか。
3. **Human control**：Human Checkpoint、停止、追加指示、最終承認を迂回できないか。
4. **LLM and tool boundary**：prompt／context、structured output、Web検索、citation、retry、timeout、termination、budgetが制御されるか。
5. **Evidence quality**：検索結果を未信頼入力として扱い、source、公開日、適用範囲、矛盾、不足を追跡するか。
6. **API and concurrency**：REST／SSE contract、公開read modelと内部stateの分離、resource lifecycle、thread、lock、worker、再接続、partial failure、公開errorが正しいか。
7. **SQL and persistence**：[SQLコーディング規約](docs/SQL_STYLE.md)に従い、parameter binding、transaction、schema、checkpointとの責務、日時、保存内容を守るか。
8. **Security and privacy**：API key、prompt injection、input／output／trace、SQLite、browser exposure、logの境界を守るか。
9. **Test adequacy**：expected、boundary、failure、restart、interrupt、budget、citation、SSE、databaseの回帰条件を検証するか。
10. **Documentation consistency**：README、spec、architecture、security、development、実装が一致するか。
11. **Maintainability and scope**：directory ownership、契約の所有module、moduleの凝集度、依存方向、互換re-export、重複invariant、test容易性が妥当で、不要なagent、abstraction、fallback、dependency、pass-through module、無関係なrefactorを追加していないか。

## Publication readiness

公開、release、外部source・data・画像・文書・生成物の追加時だけ適用する。

- Code、example、Web検索結果、citation、trace、SQLite、screenshot、model input／output、dependency、Agent設定をassetごとにinventoryする。
- Author／provider、source URL、取得・生成方法、license、利用規約、attribution、再配布条件を確認する。
- Exampleとscreenshotが完全な架空dataであり、実在案件、人物、組織、非公開数値から派生していないか確認する。
- Trace、SQLite、`.env`、log、request ID、local pathを公開物へ含めない。
- Current treeだけでなくGit history、tag、release、Git LFSに公開不可assetがないか確認する。
- 条件不明のassetを公開可能と推定しない。

## Finding format

各findingはID、severity、file／line、category、problem、failure scenario、evidence、recommended direction、confidenceを含める。Severityは`BLOCKER`、`MAJOR`、`MINOR`を使う。

Summaryにはoverall assessment、確認したrequirementとtest、未確認領域、残る不確実性を記載する。Styleの好みではなく、誤判断、安全性、回復性、公開可否へ影響する問題を優先する。

## Review artifact

Claude Codeは、findingがない場合も含め、完了したreviewを`.ai/reviews/current.md`へ保存する。独立性を保つため、repository、requirement、Git diff、test結果による分析が完了するまで、既存のreview artifactを読まない。

既存の`current.md`がある場合は、内容を判断材料にせず`.ai/reviews/archive/<YYYY-MM-DD-HHMM>.md`へ移してから新しい結果を書く。Artifactにはreview日時、base／headまたは対象diff、確認したrequirement・文書・test、summary、finding、未確認領域、残る不確実性を記録する。各findingには`Codex validation: UNREVIEWED`を付ける。

`.ai/reviews/`はlocal-onlyの一時成果物であり、Git管理しない。Credential、個人の絶対path、private data、不要なcode全文を転記しない。Codexは各findingを検証し、`VALID`、`PARTIALLY_VALID`、`INVALID`、根拠、対応、verification、resolution commitをartifactへ追記する。恒久的な設計判断だけをarchitecture、ADR、仕様、testへ反映し、raw reviewを正本にしない。

## Verification

```sh
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright
uv run --locked python -m unittest discover -v
uv pip check --python .venv/bin/python

cd frontend
npm run format:check
npm run lint
npm run typecheck
npm test
npm run build
```

UI変更ではdesktop／mobileの実browser表示を追加で確認する。Codexは各findingの妥当性を分類し、成立する部分だけを最小変更で修正する。

## 可読性と文章の意味の確認

[可読性と日本語の推敲](AGENTS.md#可読性と日本語の推敲)を、既存の対象範囲と severity に従って確認する。命名・コメント・テスト名の不一致は、呼び出し経路と仕様を根拠に、誤読や変更時の失敗を説明する。未確認事項を finding へ昇格させず、整形や好みだけの提案は分ける。

文章の修正では、主張、条件、否定、数量、確実性、許可・義務・保証と時制を原文に照合する。正確性・安全性・数値的妥当性などの既存レビューを、可読性の確認だけで代替しない。

## 設計説明と根拠の対応

[仕様の理解と階層化した説明](AGENTS.md#仕様の理解と階層化した説明)に従い、変更の要点から判断理由と根拠へたどれるか確認する。
特に、Human Checkpoint、停止・再開、内部状態と公開応答、REST／SSE、部分失敗と検証条件が、対象の仕様・コード・テストと一致するかを確認する。
計画と実装の差、根拠のない説明、未検証事項の完了扱いを区別する。
説明は案内として使い、独立レビューでは元の根拠を照合する。文書の長さ、図や HTML の有無、人間の理解確認への未回答だけを不具合の根拠にしない。

## データ処理の確認

[実践手順](docs/DATA_ENGINEERING_PRACTICE.md) の再実行・失敗・復旧の説明を、実際の保存処理、読取り側、合成入力の検証と照合する。旧版保持、復旧、無停止提供を別々に判断し、未実施の実運用や本人の理解を確認済みと扱わない。
