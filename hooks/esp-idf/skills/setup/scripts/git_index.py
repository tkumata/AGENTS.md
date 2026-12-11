import os
import subprocess


def read_git(command, *args, reason=None):
    environment = os.environ.copy()
    if "--bare" in command:
        environment.pop("GIT_WORK_TREE", None)
    result = subprocess.run([*command, *args], env=environment, capture_output=True)
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise ValueError(f"{reason or 'Git の読み取りに失敗しました。'} {detail}".rstrip())
    return result.stdout


def index_command(project, *, dry_run):
    command = ["git", "-C", project, "--no-optional-locks", "-c", "core.fsmonitor=false"]
    if dry_run:
        command.append("--no-lazy-fetch")
    directory = os.fsdecode(read_git(command, "rev-parse", "--absolute-git-dir").rstrip(b"\n"))
    # Skip Git's worktree-presence check, which can expand a sparse index during a read.
    return [*command, "-c", "sparse.expectFilesOutsideOfPatterns=true", f"--git-dir={directory}", "--bare"]


def indexed_files(command):
    entries = read_git(command, "ls-files", "--sparse", "--cached", "--stage", "-t", "-z")
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        status, mode, blob, stage = metadata.split()
        blob = blob.decode("ascii")
        if status == b"S" and stage == b"0" and mode == b"040000":
            directory = name.rstrip(b"/") + b"/"
            tree = read_git(
                command, "ls-tree", "-r", "-z", blob,
                reason=f"スパースディレクトリ {os.fsdecode(directory)} の Git ツリーを読み取れません。必要なオブジェクトが手元にあるか確認してください。",
            )
            for child in tree.split(b"\0"):
                if child:
                    metadata, relative = child.split(b"\t", 1)
                    _, kind, oid = metadata.split()
                    yield directory + relative, oid.decode("ascii") if kind == b"blob" else None
        else:
            skipped = status == b"S" and stage == b"0" and mode in (b"100644", b"100755", b"120000")
            yield name, blob if skipped else None
