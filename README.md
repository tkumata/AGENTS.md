# Orvex

生成 AI 技術 (以下 AI) の性能が驚くような速度で進歩している状況でも、「何を解決するのか」「誰に届けるのか」「開発者に依存しない開発速度」など原始的かつ根本的なエンジニアの本質は何も変わってないと思います。昔のエンジニアは課題・問題を解決するための一つの手段としてプログラムを書いてたわけですが、あくまでも手段の一つなだけでプログラムを書くこと自体が仕事というわけではないと個人的には考えています。それゆえ AI で開発する時代だからこそ以下が必要であると考えます。

- ドキュメントの管理・運用 (AI のためではなく人のため)
- ソースコードの品質 (AI や人のため)

解決するために、何を作ろうとしてるのか、何をしたいのかなどを人間が理解するためにドキュメントは必要です。可読性・保守性のあるコードも AI が勘違いしないためには必要です。

本プロジェクトは、人のあーしたいこーしたいという要望から開発文書を作成し、それを基にコーディングするような Codex 向けハーネスで、プロジェクトに依存しない汎用的なルール、ドキュメント作成・管理スキル、ソースコードの品質を一定に保つフックから構成されています。アーキテクチャ概要は下記のとおりです。

![architecture](./docs/images/orvex-architecture.png)

## 🔷 Codex CLI でスキルをインストールする

Orvex をインストールすると、`$orvex:setup`、`$orvex:issue-workflow`、`$orvex:braindump-docs`、`$orvex:audit-docs` の4つのスキルが一緒にインストールされます。

```sh
codex plugin marketplace add tkumata/AGENTS.md
codex plugin add orvex@orvex
```

インストール後は、新しい Codex セッションでスキルを使えます。グローバルの `AGENTS.md` を使う場合は、`$orvex:setup` を実行してください。環境別フックは必要に応じて個別に導入してください。

## 🔷 Codex CLI で環境別フックをプロジェクトに配置する

マーケットプレイスを未登録の場合は、`codex plugin marketplace add tkumata/AGENTS.md` で登録してください。登録済みの場合は、`codex plugin marketplace upgrade orvex` で一覧を更新できます。

| 選ぶ環境 | セットアップ用プラグインの追加 | 対象プロジェクトで実行するスキル |
| --- | --- | --- |
| Rust | `codex plugin add orvex-hooks-rust@orvex` | `$orvex-hooks-rust:setup` |
| ESP-IDF | `codex plugin add orvex-hooks-esp-idf@orvex` | `$orvex-hooks-esp-idf:setup` |
| Pico SDK | `codex plugin add orvex-hooks-pico-sdk@orvex` | `$orvex-hooks-pico-sdk:setup` |

コミットが1件以上ある Git リポジトリで新しい Codex セッションを開き、選んだスキルに配置を依頼します。セットアップには Python 3 が必要です。配置後は Codex セッションを開き直し、`/hooks` でプロジェクトのフックを確認して信頼してください。

セットアップは `.agent-hooks/` に必要なスクリプトを配置します。`.codex/hooks.json` では既存のフックとタイムアウトなどの個別設定を保持し、選んだ環境の不足分だけを追加します。同じ条件で動くフックがすでにあれば、その登録を使います。旧形式の相対パスを検出したときは、登録をそのまま保持し、サブディレクトリでも実行できる `command` への変更方法を表示します。異なる内容のフックスクリプトや不正なフック設定が見つかった場合は、配置前に止まります。

ルートの `.gitignore` には、不足するルールを既存ルールより前に追加します。既存のルールやコメントは保持します。Git の `core.ignoreCase` とサブディレクトリの `.gitignore` を考慮し、既存の除外解除を妨げる可能性があるルールは追加しません。スパースチェックアウトで Git がインデックスから読む `.gitignore` も確認します。

- **Rust** は [Makefile](./hooks/rust/Makefile) の `check` や `build` など、不足するターゲットだけを末尾に追加します。既存のルール、コメント、既定ターゲットは保持します。インクルードや変数で定義されるターゲットがあり、不足分を判定できない場合は、配置前に止まります。`clippy.toml` と `.vscode/settings.json` には既存の値やコメントを保持し、不足する設定だけを追加します。Git ルートにパッケージの `Cargo.toml` があれば、既存の値やコメントを保持し、不足する Rust バージョンと lint 設定だけを追加します。ワークスペースから継承している設定と、パッケージを持たない仮想ワークスペースのマニフェストはそのまま使います。

  `Cargo.toml` と `clippy.toml` の設定を確認・追記するには、Python の [TOML Kit](./hooks/rust/skills/setup/scripts/requirements.txt) が必要です。

- **ESP-IDF** は SDK を用意し、標準と異なる配置先を使う場合は `IDF_PATH` を設定してください。
- **Pico SDK** は SDK と `clang-format` を用意してください。SDK の配置先とボードは必要に応じて `PICO_HOME` と `PICO_BOARD` で指定できます。

セットアップスクリプトの `--dry-run` では、配置予定のファイル、設定のキーと値、追加するフックのイベントとコマンド、Makefile ターゲット、Git 除外ルールを表示します。セットアップによるファイルの配置や設定の変更は行いません。Git のスパースインデックスを展開せず、必要な Git オブジェクトが手元にない場合は取得せずに停止し、確認できなかった項目を表示します。このプレビューには `--no-lazy-fetch` をサポートする Git が必要です。分割インデックスを使うリポジトリでは、Git の読み取りによって `.git/sharedindex.*` の更新時刻が変わります。

検証状態とログは `.agent-hooks/state/` に保存します。このディレクトリには専用の除外ルールを置きます。ログは `.agent-hooks/state/logs/` に検証ごとの最新分だけ残します。

## 🔷 ルール・スキル・フック

### 🔹 setup スキルでグローバル AGENTS.md を設定する

`$orvex:setup` は、すべてのプロジェクトに適用する [開発ルール](./global-agents.md) を配置します。Python 3 が必要です。

初回は `global-agents.md` を `~/.codex/orvex/global-agents.md` にコピーし、`~/.codex/AGENTS.md` からそのコピーへシンボリックリンクを張ります。`CODEX_HOME` を設定している場合は、そのディレクトリを `~/.codex` の代わりに使います。

既存の `AGENTS.md` が通常ファイルや別のリンクの場合は、変更せずに停止します。移行する場合は、既存のファイルまたはリンクを退避してから再実行してください。

プラグインを更新してもリンクとコピーはそのまま残ります。新しいルールを反映するには、更新後に新しい Codex セッションで `$orvex:setup` を再実行してください。内容が同じ場合はコピーを変更しません。差分がある場合は、承認後にコピーを更新します。変更したルールは次のセッションから使えます。

### 🔹 issue-workflow スキル

このスキルを使う場合は [GH Issues Triage](https://github.com/tkumata/gh-issues-triage) のインストールが必要です。[GitHub Releases](https://github.com/tkumata/gh-issues-triage/releases) から対応するアーカイブを入手し、展開した `gh-issues-triage` を `$PATH` に置いてください。

GitHub Issues を Jev でトリアージして、その中から重要な一つを抽出し、`$orvex:braindump-docs` スキルに渡してドキュメントを作成します。

このスキルを利用することで、アイデア・課題・brain dump を GitHub Issues に集約することができます。チームで開発している中で「xxx について、どこ見ればいいの？」ということが減るのではないかと思っています。また、GitHub Issues が仮に増えても、このトリアージツールが重要度順に並べ替えますし、CLI 版なら必要な issue を1つ抜き出してくれるので問題ないと思います。

### 🔹 braindump-docs スキル

ユーザの曖昧なアイデアや brain dump を基に具体的な仕様などの開発に必要なドキュメント群 (PRD、要件定義書、設計書、仕様書、ADR、Active Plan) を作成します。

Active Plan は、エージェントに働かせるセッションに対して一つのファイルになります。この中に Task を割り振っており、なんらかの原因でエージェントが止まっても途中から作業を再開できます。また、品源に作業を引き継ぐ場合にも利用できます。

環境変数 TYPESAFE_API_KEY に TypeSafe AI Jev の API Key を設定してください。TypeSafe AI Jev は、Active Plan の妥当性を確認するために利用します。

### 🔹 audit-docs スキル

開発文書を監査し、不用な文書・文章を削除します。コンテキストを削減することで AI の負担を減らすことを目的としています。
詳細は [audit-docs/SKILL.md](./skills/audit-docs/SKILL.md) を参照してください。

### 🔹 フック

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

## 🔷 コンポーネント

[GH Issues Triage](https://github.com/tkumata/gh-issues-triage): GitHub Issues をトリアージするツールです。ローカル PC で TUI として実行できますし、スキルから呼び出しても CLI としても利用できます(†1)。

## 🔷 使い方

1. GitHub Issues に Issue を起票
2. プロジェクトディレクトリで codex を起動し、`$orvex:issue-workflow $typesafe:typesafe-ai` を入力

あとは勝手に計画を立てて、計画の妥当性を確認し実装します。Issue には、細かい仕様ではなく何をしたら何になるというのを書くと上手く行きます。例えば「xxx に yyy すると zzz になる」と。

## 🔷 活用事例

<https://tkumata.github.io/orvex-gh-issues-triage/>

## 🔷 補足

†1: macOS の場合 Keychain.app の認証が必要です。認証ダイアログが毎回出現します。

## 🔷 募集

当初プロジェクト名を AGENTS.md として汎用的なルールだけ書いていたのですが、スキルやフックなども増えて、プロジェクト名と思想が乖離してきたので新しいプロジェクト名にしたいと考えています。
