import argparse
import difflib
import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description="Orvex のグローバル設定を配置します。")
    parser.add_argument("--update", metavar="ID", help="承認した差分の ID")
    args = parser.parse_args()

    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").absolute()
    link = home / "AGENTS.md"
    target = home / "orvex" / "global-agents.md"
    source = Path(__file__).resolve().parents[3] / target.name

    if target.parent.is_symlink() or target.is_symlink():
        raise SystemExit(f"コピー先にシンボリックリンクがあります。処理を中止します。{target}")
    if target.exists() and not target.is_file():
        raise SystemExit(f"コピー先が通常ファイルではありません。{target}")
    if link.is_symlink():
        if link.parent / os.readlink(link) != target:
            raise SystemExit(f"別のリンクを保持しました。{link} -> {os.readlink(link)}")
    elif link.exists():
        raise SystemExit(f"既存のパスを保持しました。{link}")

    new = source.read_bytes()
    old = target.read_bytes() if target.exists() else None
    if old is not None and old != new:
        # 承認後にどちらかのファイルが変わった場合は再確認する。
        change_id = hashlib.sha256(old + b"\0" + new).hexdigest()
        if args.update != change_id:
            diff = difflib.unified_diff(
                old.decode().splitlines(True), new.decode().splitlines(True),
                fromfile=str(target), tofile=str(source),
            )
            print("".join(diff))
            raise SystemExit(f"変更していません。承認後に --update {change_id} を指定してください。")

    if old != new:
        target.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=target.parent) as directory:
            staged = Path(directory) / target.name
            staged.write_bytes(new)
            if old is None:
                os.link(staged, target)
            else:
                staged.replace(target)
        print(f"コピーしました。{target}")
    if not link.is_symlink():
        link.symlink_to(target.relative_to(home))
        print(f"リンクを作成しました。{link}")
    print(f"設定済みです。{link} -> {target}")


if __name__ == "__main__":
    main()
