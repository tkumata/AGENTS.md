# AGENTS.md

生成 AI 技術 (以下 AI) の性能が驚くような速度で進歩している状況でも、「何を解決するのか」「誰に届けるのか」「開発者に依存しない開発速度」など原始的かつ根本的なエンジニアの本質は何も変わってないと思います。昔のエンジニアは課題・問題を解決するための一つの手段としてプログラムを書いてたわけですが、あくまでも手段の一つなだけでプログラムを書くこと自体が仕事というわけではないと個人的には考えています。それゆえ AI で開発する時代だからこそ以下が必要であると考えます。

- ドキュメントの管理・運用 (AI のためではなく人のため)
- ソースコードの品質 (AI のため人のための可読性や保守性)

解決するために、何を作ろうとしてるのか、何をしたいのかなどを人間が理解するためにドキュメントは必要です。可読性・保守性のあるコードも AI が勘違いしないためには必要です。

本プロジェクトは、人のあーしたいこーしたいという要望から開発文書を作成し、それを基にコーディングするような Codex 向けハーネスで、プロジェクトに依存しない汎用的なルール、ドキュメント作成・管理スキル、ソースコードの品質を一定に保つフックから構成されています。アーキテクチャ概要は下記のとおりです。

![architecture](./docs/images/orvex-architecture.png)

## Codex CLI でスキルをインストールする

Orvex プラグインには、`$orvex:issue-workflow`、`$orvex:braindump-docs`、`$orvex:audit-docs` の3つのスキルが含まれます。

```sh
codex plugin marketplace add tkumata/AGENTS.md
codex plugin add orvex@orvex
```

インストール後は、新しい Codex セッションでスキルを使えます。グローバル AGENTS.md と環境別フックは、必要に応じて個別に導入してください。

## ルール・スキル・フック

### グローバル AGENTS.md

`global-agents.md` はコードの書き方やエージェントの挙動について定義したファイルです。

```shell
ln -s /path/to/global-agents.md ~/.codex/AGENTS.md
```

### issue-workflow スキル

このスキルは [GH Issues Triage](https://github.com/tkumata/gh-issues-triage) が必要です。

GitHub Issues を Jev でトリアージして、その中から重要な一つを抽出し、`$orvex:braindump-docs` スキルに渡してドキュメントを作成します。

このスキルを利用することで、アイデア・課題・brain dump を GitHub Issues に集約することができます。チームで開発している中で「xxx について、どこ見ればいいの？」ということが減ります。しかも GitHub Issues が増えてもトリアージツールが必要な issue だけ抜き出してくれるので問題ないと思います。

### braindump-docs スキル

ユーザの曖昧なアイデアや brain dump を基に具体的な仕様などの開発に必要なドキュメント群 (PRD、要件定義書、設計書、仕様書、ADR、Active Plan) を作成します。

Active Plan は、エージェントに働かせるセッションに対して一つのファイルになります。この中に Task を割り振っており、なんらかの原因でエージェントが止まっても途中から作業を再開できます。また、品源に作業を引き継ぐ場合にも利用できます。

環境変数 TYPESAFE_API_KEY に TypeSafe AI Jev の API Key を設定してください。TypeSafe AI Jev は、Active Plan の妥当性を確認するために利用します。

### audit-docs スキル

開発文書を監査し、不用な文書・文章を削除します。コンテキストを削減することで AI の負担を減らすことを目的としています。
詳細は [audit-docs/SKILL.md](./skills/audit-docs/SKILL.md) を参照してください。

### フック

sudo や破壊的な git や rm など危険な CLI コマンドを、`PreToolUse hook` でエージェントが動く前に検知して止め、フォーマッタ、リンタ、テスト、ビルド、レビューを `Stop hook` で条件を満たすまでループします。ESP-IDF や Pico SDK、Rust 環境に対応しています。

#### Pico-SDK の場合

`.h`, `.c`, `.cpp`, `.hpp`, `.cmake` などソースコードファイルの fingerprint を見て、違いがあればフォーマットチェックとビルドを行い、結果をエージェントに返します。これにより、多純な質問などではハーネスが発火せずソースコードなどを編集した時だけハーネスが発火します。

#### ESP-IDF の場合

外部ツール (clang-formatter, cppcheck, clang-tidy など) で Format, Lint チェックすると誤検知が多い (ESP-IDF が想定している記述と違うっぽい) ので `idf.py` を経由してチェックするために `idf.py build` と `idf.py size` を実施するようにしました。

C/C++、assembly、ESP-IDF のビルド設定、component manifest、partition table、ハーネス設定に変更がある場合だけ、`Stop hook` は build と size を順番に実行します。両方の成功後、現在の未コミット変更を正しさ、回帰、セキュリティ、テスト、ドキュメント整合性の観点でコードレビューするよう自然言語で指示します。質問や Markdown のみの変更、および同一の検証済み差分では何も出力しません。レビューで関連ファイルを変更した場合は、次の `Stop hook` で build から再検証します。

なお、`idf.py clang-format` は開発中のため除外しました。

#### Rust の場合

依存関係チェックと clippy linter を設定してコード品質をチェックするようにしています。依存関係チェックには `cargo-deny` を利用してるのでインストール (`cargo install --locked cargo-deny`) してください。

Rust 関連ファイルに変更がある場合、`Stop hook` は fingerprint の変化に応じて `make check` と `make build` を実行します。検証成功後は、現在の未コミット変更を正しさ、回帰、セキュリティ、テスト、ドキュメント整合性の観点でコードレビューするよう自然言語でエージェントへ指示します。

レビューで Rust 関連ファイルを変更した場合は、次の `Stop hook` で検証をやり直します。

## コンポーネント

[GH Issues Triage](https://github.com/tkumata/gh-issues-triage): GitHub Issues をトリアージするツールです。ローカル PC で TUI として実行できますし、スキルから呼び出しても CLI としても利用できます(†1)。

## 使い方

1. GitHub Issues に Issue を起票
2. プロジェクトディレクトリで codex を起動し、`$orvex:issue-workflow $typesafe:typesafe-ai` を入力

あとは勝手に計画を立てて、計画の妥当性を確認し実装します。Issue には、細かい仕様ではなく何をしたら何になるというのを書くと上手く行きます。例えば「xxx に yyy すると zzz になる」と。

## 補足

†1: macOS の場合 Keychain.app の認証が必要です。認証ダイアログが毎回出現します。

## 募集

当初プロジェクト名を AGENTS.md として汎用的なルールだけ書いていたのですが、スキルやフックなども増えて、プロジェクト名と思想が乖離してきたので新しいプロジェクト名にしたいと考えています。
