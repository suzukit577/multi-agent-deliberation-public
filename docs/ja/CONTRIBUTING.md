# コントリビューション

[English](../../CONTRIBUTING.md) · [文書一覧](index.md)

この個人開発プロジェクトでは、再現手順のある不具合報告と、目的を絞ったPull Requestを受け付けています。

## 変更前の確認

1. [仕様索引](specs/README.md)と、変更に関係する仕様を確認してください。
2. Workflow、state契約、外部tool、永続化、trust boundaryを変更する場合は、先にIssueで意図を共有してください。
3. Example、test、screenshot、traceには、完全な架空情報または再配布可能な公開情報だけを使用してください。
4. API key、非公開prompt、個人情報、機密入力、ローカルで取得した成果物を含めないでください。

## 開発と検証

[開発ガイド](DEVELOPMENT.md)に従って、環境構築、format、test、browser確認、依存監査を行ってください。変更は説明可能な責務に絞り、挙動や契約を変更する場合は、同じPull Requestで該当する仕様・文書も更新してください。

Pull Requestには次を記載してください。

- 対応する要件または不具合
- 影響する契約とmodule境界
- 実行した検証と未確認事項
- security、外部service、費用、公開方法への影響

## セキュリティ

脆弱性の疑いがある内容を公開Issueへ記載しないでください。[Security Policy](SECURITY_POLICY.md)の報告手順を使用してください。
