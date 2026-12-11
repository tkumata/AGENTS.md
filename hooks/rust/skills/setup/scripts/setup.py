#!/usr/bin/env python3
import argparse
from functools import partial
import os
from pathlib import Path
from stat import S_IMODE
import subprocess
import sys
import tempfile

# Loading setup helpers must not write to the plugin, even during a preview.
sys.dont_write_bytecode = True

from gitignore_settings import merge_gitignore, project_ignore_context
from hook_settings import merge_hooks
from makefile_settings import merge_makefile
from toml_settings import merge_clippy
from vscode_settings import merge_settings


def publish(target, contents, mode, previous=None):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
        staged = Path(temporary.name)
        try:
            temporary.write(contents)
            temporary.close()
            staged.chmod(mode)
            if previous is None:
                os.link(staged, target)
            else:
                if target.is_symlink() or target.read_bytes() != previous:
                    raise ValueError(f"{target} changed during setup. Run the preview again.")
                os.replace(staged, target)
        finally:
            staged.unlink(missing_ok=True)


def update_cargo_manifest(target, template, dry_run):
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError(f"{target} must be a regular file")
    if not target.exists():
        print("Skipped Cargo.toml: no existing manifest at the Git root.")
        return

    try:
        from cargo_manifest import merge_manifest
    except ModuleNotFoundError as error:
        if error.name != "tomlkit":
            raise
        requirements = Path(__file__).with_name("requirements.txt")
        raise ValueError(f"Cargo.toml updates require TOML Kit. See {requirements}") from error

    original = target.read_bytes()
    try:
        updated, additions, notice = merge_manifest(original, template.read_bytes())
    except ValueError as error:
        raise ValueError(f"{target}: {error}") from error
    if notice:
        print(notice)
    if additions and not dry_run:
        publish(target, updated, S_IMODE(target.stat().st_mode), previous=original)
    for addition in additions:
        print(f"{'Would add' if dry_run else 'Added'}: Cargo.toml {addition}")
    if not additions and not notice:
        print("Unchanged: Cargo.toml")


def main():
    parser = argparse.ArgumentParser(description="Set up the selected Orvex hooks in a Git project")
    parser.add_argument("project", type=Path, help="Path to the target Git project")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    result = subprocess.run(
        ["git", "-C", args.project, "rev-parse", "--show-toplevel"],
        check=True, stdout=subprocess.PIPE, text=True,
    )
    project = Path(result.stdout.rstrip("\n")).resolve()
    source = Path(__file__).resolve().parents[3]

    files = {}
    for script in sorted((source / ".agent-hooks").glob("*.sh")):
        files[script.relative_to(source)] = (script.read_bytes(), 0o755, True)
    state_ignore = Path(".agent-hooks/state/.gitignore")
    files[state_ignore] = (b"*\n", 0o644, True)
    for setting in (".gitignore", "Makefile", "clippy.toml", ".vscode/settings.json"):
        template = source / setting
        if template.is_file():
            files[Path(setting)] = (template.read_bytes(), 0o644, False)
    hook_config = Path(".codex/hooks.json")
    files[hook_config] = ((source / hook_config).read_bytes(), 0o644, True)
    gitignore = Path(".gitignore")
    ignore_case, nested_exceptions, indexed_gitignore = project_ignore_context(project, dry_run=args.dry_run)
    mergers = {
        gitignore: partial(merge_gitignore, ignore_case=ignore_case, nested_exceptions=nested_exceptions),
        hook_config: partial(merge_hooks, report_legacy=print),
        Path("Makefile"): merge_makefile,
        Path("clippy.toml"): merge_clippy,
        Path(".vscode/settings.json"): merge_settings,
    }

    pending = []
    conflicts = []
    for relative, (contents, mode, required) in files.items():
        target = project / relative
        parents = target.relative_to(project).parents
        if any((project / parent).is_symlink() or
               ((project / parent).exists() and not (project / parent).is_dir())
               for parent in parents):
            if required:
                conflicts.append(relative)
            else:
                print(f"Kept existing parent for: {relative}. Compare with the bundled template if needed.")
        elif not target.is_symlink() and not target.exists():
            if relative == gitignore:
                contents, additions = mergers[relative](indexed_gitignore or b"", contents)
                if not additions:
                    continue
            else:
                additions = mergers[relative](b"", contents)[1] if relative in mergers else []
            pending.append((target, contents, mode, None, additions))
        elif target.is_file() and not target.is_symlink() and target.read_bytes() == contents and (
            not mode & 0o111 or target.stat().st_mode & 0o100
        ):
            print(f"Unchanged: {relative}")
        elif relative in mergers and target.is_file() and not target.is_symlink():
            original = target.read_bytes()
            try:
                updated, additions = mergers[relative](original, contents)
            except ValueError as error:
                raise ValueError(f"{target}: {error}") from error
            if additions:
                pending.append((target, updated, S_IMODE(target.stat().st_mode), original, additions))
            else:
                print(f"Unchanged: {relative}")
        elif required:
            conflicts.append(relative)
        else:
            print(f"Kept existing: {relative}. Compare with the bundled template if needed.")
    if conflicts:
        raise ValueError("Existing paths require manual review: " + ", ".join(map(str, conflicts)))

    update_cargo_manifest(project / "Cargo.toml", source / "Cargo.toml", args.dry_run)
    for target, contents, mode, original, additions in pending:
        if not args.dry_run:
            publish(target, contents, mode, previous=original)
        relative = target.relative_to(project)
        if original is None:
            print(f"{'Would create' if args.dry_run else 'Created'}: {relative}")
        for addition in additions:
            print(f"{'Would add' if args.dry_run else 'Added'}: {relative}: {addition}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        sys.exit(str(error))
