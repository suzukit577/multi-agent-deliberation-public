# セキュリティポリシー

[English](../../SECURITY.md) · [文書一覧](index.md)

## 脆弱性の報告

GitHubの**Security**タブに**Report a vulnerability**が表示される場合は、そのprivate reporting flowを使用してください。表示されない場合は、詳細を書かずにprivateな連絡手段を求めるIssueだけを作成してください。公開Issueには、脆弱性の詳細、実行可能なexploit、API key、非公開prompt、個人情報、機密入力、取得したtraceを記載しないでください。

報告には、影響するrevision、影響範囲、架空データによる最小再現手順、提案する緩和策を含めてください。内容を確認し、再現と修正が可能になった段階で公開方法を調整します。

## 対象範囲

Security修正は現在の`main` branchを対象とします。このrepositoryはlocalhost上の単一利用者を前提としています。静的デモは架空の固定データだけを含み、FastAPI applicationを公開しません。

Trust model、実装済み対策、既知risk、監査command、共有環境へ移す前の要件は[セキュリティ設計](SECURITY.md)に記載しています。
