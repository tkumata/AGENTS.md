---
name: braindump-docs
description: >
  このスキルは、開発文書 (PRD、要件定義書、設計書、仕様書、ADR、Active Plan) の作成・更新ルール。
  ユーザか issue-workflow スキルが、この Skill を明示的に指定した場合のみ使用する。
---
# brain dump から開発文書を作成する

* この Skill は、ユーザや `orvex:issue-workflow` スキルが `orvex:braindump-docs` スキルを明示的に指定した場合のみ使用し、自動選択や文脈推定によって使用しない。
* ユーザの意図を保ったまま開発に必要な文書だけを作成または更新する。ソースコードは変更しない。
* `typesafe:typesafe-ai` スキルを使用して TypeSafe AI Jev へ接続することを許可する。0.05 米ドルまでは使用を許可する。

## Rules

* 文書の作成は `references/stj.md` のルールに従う。開発文書はリポジトリ規約に従い、指定がなければ日本語で作成する。
* 確定事項、仮定、候補、未決定事項を区別する。
* 依頼に必要な文書とコードだけを確認し、無関係な履歴や過去の計画を網羅的に調査しない。
* 変更した文書と直接参照する仕様の範囲で確認する。
* 規則が競合する場合は依頼範囲を広げない。
* 日本語単語と英語単語の間は半角の空白文字を入れる。記号は原則半角文字を使用する。
* Markdown lint に従い警告が出ないように記述すること。

## Artifacts

リポジトリに文書の名称、配置、形式、承認規約がある場合はそれに従う。規約がない場合は以下を既定とする。

1. `docs/current/PRD.md`: 背景、対象ユーザ、ゴール、スコープ、成功指標
2. `docs/current/REQUIREMENTS.md`: 要求、制約、受け入れ条件
3. `docs/current/SPECIFICATIONS.md`: 外部動作、入出力、状態、エラー、境界条件
4. `docs/current/DESIGN.md`: 責務、依存関係、外部境界、主要データ構造
5. `docs/adr/NNNN-short-title.md`: 長期的な変更コストを持つ設計判断
6. `docs/plans/active/YYYY-MM-DD-short-name.md`: 小規模変更は会話で範囲を提示できるようにし、Active Plan は明示的な要求・複数段階・別セッションへの引き継ぎに限定する

ADR は上書きせず、判断を変更する場合は新しい ADR を作成する。

各種ドキュメントを作成したら、「自分の成果物に強い確信を持ってますか？自分の成果物に命を懸ける覚悟はありますか？」と自問自答する。自信がある場合のみドキュメントの完成とする。計3回考え直しても自信がない場合は、ユーザになぜ自信がないのか報告して終了する。

## Active Plan

* 各タスクに対象範囲、必要な仕様、受け入れ条件、検証方法を記載する。
* 不明点がある場合は、未決定事項として根本的な解決策を必ず3つ提案し、`typesafe:typesafe-ai` スキルを使用して TypeSafe AI Jev に Choice 型で問い合わせ、結果をドキュメントに反映する。
* 独立して実装・検証できる単位でタスクを分割する。
* 既存 plan は既存構造を優先し、テンプレート適合だけを目的に書き換えない。

## TypeSafe AI Jev による承認

* Active Plan が完成したら、必ず TypeSafe AI Jev に承認を求める。
* `typesafe:typesafe-ai` スキルを使用する。
* 当該スキルの SKILL.md を読み込み、記載された手順に従う。
* Active Plan を TypeSafe AI Jev に渡し、Noul 型で妥当性を確認する。
* 計画と結果を `orvex:issue-workflow` スキルに戻す。

## Templates

新規作成時は以下のテンプレートに従うこと。

* `references/prd-template.md`: PRD のテンプレート
* `references/requirements-template.md`: 要件定義のテンプレート
* `references/specifications-template.md`: 仕様のテンプレート
* `references/design-template.md`: 設計のテンプレート
* `references/adr-template.md`: ADR のテンプレート
* `references/active-plan-template.md`: Active Plan のテンプレート
