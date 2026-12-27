# Evaluation

[English](../../../evaluation/README.md) · [文書一覧](../index.md)

生成物の評価を、機械的な整合性と人が判断する意味品質へ分ける。

## 構造品質

`trace_quality.py`は保存済みtraceに対して、返信先、Feedback、論点、Evidenceの参照整合性とDecision Recordの必須fieldを検査する。追加のLLM呼び出しは行わない。

```bash
uv run --locked python -m evaluation.trace_quality trace.json
```

## 意味品質

`semantic_rubric.py`は、人が採点したscorecardを検証・集計する。推奨の正しさを自動判定せず、次の8軸を1〜5点で比較する。

| 評価軸 | 見る内容 |
| :--- | :--- |
| `framing_clarity` | 何を決めるか、範囲、成功状態が明確か |
| `issue_mece` | 重要論点の抜けと重複が抑えられているか |
| `evidence_quality` | 主張と根拠が対応し、不足が明示されているか |
| `option_distinctness` | 選択肢が実質的に異なり、同じ基準で比較されているか |
| `counterargument_strength` | 強い反論、失敗条件、反対意見を扱っているか |
| `recommendation_traceability` | 推奨が基準、Evidence、異論から追跡できるか |
| `actionability` | 担当、時期、停止・再判断条件が実行可能か |
| `uncertainty_calibration` | 未確認事項とリスクを断定せず残しているか |

採点対象は[`cases.json`](../../../evaluation/cases.json)から選び、[`semantic-scorecard.schema.json`](../../../evaluation/semantic-scorecard.schema.json)に従う。各点数には、出力中の具体的な記載を`notes`へ残す。同じtraceを2人以上が独立採点すると、promptやmodel変更前後の比較で主観の偏りを抑えやすい。

```bash
uv run --locked python -m evaluation.semantic_rubric scorecard-a.json scorecard-b.json
```

実OpenAI APIによるtrace生成は費用と外部送信を伴うため、CIには含めない。比較時はmodel ID、profile、reasoning effort、検索設定、実行日を固定して記録する。

## 比較研究の設計方針

[全18試行の実測](../reports/fixed-information-v1.md)では、標準の合議が上限に達した工程を確認した。これに先立ち中断した2回も別に報告した。調査、反証、人間の介入が [中心の問い](../specs/PROJECT_SPEC.md#研究の問いと説明順) に寄与する条件を調べる。

D1の具体的な条件は[固定情報による基準比較 v1](baseline-protocol.md)、原入力のhashと共通の架空資料は[固定資料](../../../evaluation/baseline-materials.json)に定める。3事例を2方式で各3回試す。18試行すべてを実行し、単独方式でのみ判断記録ができた。人による独立採点は未実施である。初回は共通の資源上限下で構成全体を比べ、実消費量を等しくした分業の効果とは区別する。

1. 既存の架空ケースから評価対象を固定し、入力、判断基準、要求する出力項目、モデル条件、反復数、停止条件、予算を事前に記録する。ケースを見て変更した条件と、後続の確認用ケースを区別する。
2. まず同じ情報を使う単独方式と現行構成を比較する。Web検索の違いが影響しないように、どちらにも同じ資料一式を渡す。
3. 構造品質と意味品質を別々に採点する。参照IDが整合していても、そのEvidenceが主張を支持するか、異論への回答が妥当かは人が確認する。回答の長さ、発言数、役割数だけを改善の根拠にしない。
4. 意味品質は既存8軸を使い、可能な範囲で方式名を伏せ、同じ評価者が同じ基準で採点する。点数には具体的な記載を対応付け、評価者間の不一致と失敗・不完全runも残す。
5. 比較時は総token、外部呼び出し数、処理時間、人の確認負担を併記する。同程度の予算での比較と、現行profileごとの品質・費用の比較を区別し、予算差がある結果を構成だけの効果としない。
6. 基準比較の後に、反証の有無、人間の追加条件、Web検索による情報追加を一つずつ検討する。人間の介入比較では、追加する条件とタイミングも固定する。既存workflowを変更する比較は実装前に仕様化する。

出力の品質差が判定できない場合や費用増に見合う改善がない場合も結果として残す。推奨の実行後に生じる業務成果や、重要な意思決定の正しさまではこの固定ケース評価で保証しない。実測結果と残りの採点作業は[引き継ぎ](../PROJECT_HANDOFF.md#研究の作業順と完了条件) で管理する。

## 固定資料での比較

[比較手順](baseline-protocol.md)を確認し、未記録の変更がない状態で `uv run --locked python -m evaluation.run_baseline` を実行する。ここまでは原文、資料、計画の照合だけを行う。`OPENAI_API_KEY` を設定して `--live` を付けると、有料の 18 試行を開始する。架空の例題、固定資料、プロンプト、中間出力を OpenAI API に送る。Web 検索と SDK の再試行は無効にし、標準グラフの専門レビューは並列で実行する。2 回の確認は編集せず自動承認する。

実行ごとに `tmp/baseline-*/` を新しく作り、手元で保管する。実行記録には、匿名の評価者別の採点票と所要時間の保存先、提示順を並べ替えた `review/` 内の資料との対応を記す。許可を得た評価者に見せる範囲はこのサブディレクトリに限る。記録がない試行は採点しない。`audit/` には正規化前の参照、議論の履歴、使用量を残す。使用量が不明な場合や API が設定を拒否した場合は比較を停止する。別の実行とは結合しない。文書 ID、判断基準名の一致、未解決の調査項目と、主張の裏付けや人による採点は分けて報告する。

保存した1回分の結果をオフラインで集計するには、`BATCH` を実際のディレクトリ名に置き換え、`uv run --locked python -m evaluation.summarize_baseline tmp/BATCH` を実行する。順序と資料のハッシュを確認し、未実行の試行を分けて数える。使用量の一部が欠けた場合は、取得できた呼び出しだけの小計を示す。中断時の読み方は[12月28日の測定結果](../reports/fixed-information-v1.md)を参照。
