# Multi-Agent Deliberation Specifications

[English](../../../specs/README.md) · [文書一覧](../index.md)

Multi-Agent Deliberation の実装を決めるときは、以下の仕様と受け入れ条件を確認する。実装と仕様が競合する場合は、仕様変更を明示してからコードを更新する。

- [PROJECT_SPEC.md](PROJECT_SPEC.md): プロジェクトの目的、対象範囲、ロール、実行モード
- [WORKFLOW_SPEC.md](WORKFLOW_SPEC.md): 状態、ワークフロー、ツール、Human Checkpoint
- [API_SPEC.md](API_SPEC.md): REST resource、HTTP status、介入、SSE契約
- [ACCEPTANCE_CRITERIA.md](ACCEPTANCE_CRITERIA.md): リリース判定に使う受け入れ条件

## 決定済み事項

- アプリ名とリポジトリ名は`Multi-Agent Deliberation` / `multi-agent-deliberation`で統一する。
- 経営・企画判断と日常的な業務判断の両方を対象にする。
- OpenAI APIのみをサポートし、Web検索は既定で有効にする。
- システムは比較だけでなく推奨案まで提示する。
- Human CheckpointはDecision Brief確認と最終判断の2か所を基本とする。
- 最終判断時に追加検討を選べるようにし、上限内でワークフローを再開できるようにする。
