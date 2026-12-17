---
name: issue-workflow
description: >
  ユーザが明示的に当スキルを指定した場合に gh-issues-triage コマンドで取得した GitHub Issue から
  開発用の文書を作成し、承認後に実装するワークフロー。
---
# GitHub Issues を起点として開発する

ユーザが `orvex:issue-workflow` スキルを明示的に指定した場合のみ使用する。

Codex CLI / Codex Desktop App の既存セッション内で実行する。Codex を新規起動しない。

## Workflow

1. **Issue を特定する。** 非対話型 CLI の `~/.cargo/bin/gh-issues-triage next <owner/repo> --format json` で開発候補を取得する。引数の `<owner/repo>` は基本的にユーザが指定するが、指定がない場合は現在のプロジェクトから入手する。現在のプロジェクトから取得もできない場合は終了する。
2. **Issue を取得する。** 取得した JSON から、タイトル、本文、ブランチ名の候補文字列を抽出する。JSON を取得できない場合は終了する。
3. **ブランチを作成する。** 抽出したブランチ名の候補文字列を使用して、ローカル上で新しいブランチを作成する。既存のブランチ名と重複する場合は、ユーザに通知して終了する。
4. **文書化する。** 抽出したタイトルと本文を `orvex:braindump-docs` スキルに渡して文書化を開始する。
5. **承認を確認する。** `orvex:braindump-docs` スキルで得られた TypeSafe AI Jev の承認結果を確認する。承認済みでない場合は、承認が得られるまで文書を `orvex:braindump-docs` スキルに渡して修正する。False なら最大2回再評価する。上限に達した場合や回答を取得できない場合は、理由を報告して停止する。
6. **実装する。** 承認済み文書を参照して実装する。独立した `codex exec` や新規セッションを起動しない。コード品質はグローバル `AGENTS.md` に従う。

## Boundaries

- `gh-issues-triage` は Issue の選定・取得を担当し、Codex やスキルを起動しない。
- `orvex:braindump-docs` は開発文書の作成・更新を担当し、ソースコードを変更しない。
- `orvex:issue-workflow` は処理順序と承認境界だけを担当する。既存スキルと Stop hook の処理を重複実装しない。
- 未決定事項を補完して実装判断しない。文書承認なしに実装を始めない。
- `typesafe:typesafe-ai` は計画の妥当性を確認し、承認を担当する。実装判断はしない。
