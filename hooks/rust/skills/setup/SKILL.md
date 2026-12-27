---
name: setup
description: ユーザが明示的に指定した Git プロジェクトに Rust 用の Orvex フックと設定を配置する。
---

# Setup

対象はユーザが指定した Git プロジェクトとする。環境は Rust とする。

1. この `SKILL.md` と同じディレクトリにある `scripts/setup.py` を `python3 <スクリプトの絶対パス> <対象プロジェクト> --dry-run` で実行する。
2. `Makefile` の追加ターゲットと、`Cargo.toml`、`clippy.toml` の追加予定を確認する。TOML Kit が利用できない場合は、同じディレクトリの `scripts/requirements.txt` を案内する。
3. 競合が報告された場合は、対象パスをユーザーに伝え、配置は中止する。問題がなければ、ユーザが配置を依頼した範囲で `--dry-run` を外して実行する。
4. 配置したファイルと保持した設定を報告する。新しい Codex セッションで `/hooks` を開き、プロジェクトのフックを確認するよう案内する。
