---
name: brain-dump-docs
description: >
  このスキルは、開発文書 (PRD、要件定義書、設計書、仕様書、ADR、Active Plan) の作成・更新ルール。
  ユーザか issue-workflow スキルが、この Skill を明示的に指定した場合のみ使用する。
---
# Brain Dump Docs Skill

* この Skill は、ユーザや `issue-workflow` スキルが `brain-dump-docs` スキルを明示的に指定した場合のみ使用し、自動選択や文脈推定によって使用しない。
* ユーザの意図を保ったまま開発に必要な文書だけを作成または更新する。ソースコードは変更しない。
* 相談や方針確認だけの依頼では文書を生成しない。
* ユーザの目標が何だと思うか、そしてユーザが解決しようとしている問題が何かを、あなた自身の言葉で言い換えて最初に回答する。
* `typesafe-ai` スキルを使用して TypeSafe AI へ接続することを許可する。0.05 米ドルまでは使用を許可する。

## Rules

* 開発文書はリポジトリ規約に従い、指定がなければ日本語で作成する。
* ユーザの明示的な指示とリポジトリ固有の文書規約を優先する。
* 確定事項、仮定、候補、未決定事項を区別する。
* 実装結果を左右し、既存情報から解決できない不明点だけを Open Questions に残す。
* 依頼に必要な文書とコードだけを確認し、無関係な履歴や過去の計画を網羅的に調査しない。
* 変更した文書と直接参照する仕様の範囲で確認する。
* 実装後の再計画、完了処理、Finalization は行わない。
* 規則が競合する場合は依頼範囲を広げない。
* 一文には一つの要求または一つの操作だけを書く。
* 主語と対象を省略しない。
* 指示語 (これ、それ、あれ) を原則として使用しない。
* 「場合」「とき」「際」の使い分けを統一する。
* 「〜することができる」ではなく、「〜できる」と書く。
* 同一概念には常に同一の用語を使用する。
* 同義語を使い分けない。
   例: 削除 / 消去 / クリア → 「削除」に統一
* 「適切に」「必要に応じて」「なるべく」など、判定基準が不明確な表現を使用しない。
* 条件を先に書き、その後に動作を書く。
* 否定を重ねない。
* 長い修飾節を避ける。
* 一文は原則として60文字以内とする。
* 箇条書きを使用できる場合は長い並列表現を避ける。
* MUST / SHOULD / MAY に相当する要求レベルを明示する。
* 用語集に登録されている語を優先し、造語は絶対に使用しないこと。
* 日本語と英語の間は半角空白文字を入れる。
* 記号は原則半角文字を使用する。
* Markdown lint に従い警告が出ないように記述すること。

## Artifacts

リポジトリに文書の名称、配置、形式、承認規約がある場合はそれに従う。規約がない場合は以下を既定とする。

1. `docs/current/PRD.md`: 背景、対象ユーザ、ゴール、スコープ、成功指標
2. `docs/current/REQUIREMENTS.md`: 要求、制約、受け入れ条件
3. `docs/current/SPECIFICATIONS.md`: 外部動作、入出力、状態、エラー、境界条件
4. `docs/current/DESIGN.md`: 責務、依存関係、外部境界、主要データ構造
5. `docs/adr/NNNN-short-title.md`: 長期的な変更コストを持つ設計判断
6. `docs/plans/active/YYYY-MM-DD-short-name.md`: 小規模変更は会話で範囲を提示できるようにし、active plan は明示的な要求・複数段階・別セッションへの引き継ぎに限定する

ADR は上書きせず、判断を変更する場合は新しい ADR を作成する。

## Active Plan

* 各タスクに対象範囲、必要な仕様、受け入れ条件、検証方法を記載する。
* 未決定事項は、解決するための提案を3つ作成し、`typesafe-ai` スキルを使用して TypeSafe AI Jev に choice で問い合わせ、どれがいいか確認する。TypeSafe AI Jev の回答から、どの案を採用するかを決定し、ドキュメントに反映する。
* 独立して実装・検証できる単位で分割する。
* 既存 plan は既存構造を優先し、テンプレート適合だけを目的に書き換えない。
* active plan が完成したら、`typesafe-ai` スキルを使用して、TypeSafe AI Jev に active plan を渡し、妥当性を yes/no で確認する。TypeSafe AI Jev の回答が yes ならユーザの承認をスキップしメインエージェントに実装を進める。no なら、ドキュメントを修正し再度 TypeSafe AI Jev に確認する。TypeSafe AI Jev の回答が yes になるまで繰り返す。

## Templates

新規作成時は以下のテンプレートに従うこと。

* `references/prd-template.md`: PRD のテンプレート
* `references/requirements-template.md`: 要件定義のテンプレート
* `references/specifications-template.md`: 仕様のテンプレート
* `references/design-template.md`: 設計のテンプレート
* `references/adr-template.md`: ADR のテンプレート
* `references/active-plan-template.md`: Active Plan のテンプレート
