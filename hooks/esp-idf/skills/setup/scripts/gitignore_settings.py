from fnmatch import fnmatchcase
import os
from pathlib import Path
import subprocess

from git_index import index_command, indexed_files, read_git


BOM = b"\xef\xbb\xbf"


def rules(contents):
    if contents.startswith(BOM):
        contents = contents[len(BOM):]
    return [
        rule for line in contents.splitlines()
        if (rule := line.rstrip(b" ")) and not rule.startswith(b"#")
    ]


def exclusions(contents):
    return [rule[1:] for rule in rules(contents) if rule.startswith(b"!") and len(rule) > 1]


def ignore_files(project, command, ignore_case):
    normalize = bytes.lower if ignore_case else bytes
    files = {}
    for name, blob in indexed_files(command):
        normalized = normalize(name)
        if normalized == b".agent-hooks/state" or normalized.startswith(b".agent-hooks/state/"):
            raise ValueError("Git already tracks files under .agent-hooks/state. Untrack them before setting up the hooks.")
        if normalized.rsplit(b"/", 1)[-1] == b".gitignore":
            files[name] = blob

    def walk_error(error):
        raise error

    # Include ignored and untracked .gitignore files without consulting the sparse index.
    for base, directories, names in os.walk(project, onerror=walk_error):
        directory = Path(base)
        metadata = [name for name in directories if normalize(os.fsencode(name)) == b".git"]
        if directory != project and (metadata or any(normalize(os.fsencode(name)) == b".git" for name in names)):
            directories.clear()
            continue
        directories[:] = [name for name in directories if name not in metadata]
        for name in names:
            if normalize(os.fsencode(name)) == b".gitignore":
                relative = (directory / name).relative_to(project).as_posix()
                files.setdefault(os.fsencode(relative), None)
    return files


def project_ignore_context(project, *, dry_run=False):
    case = subprocess.run(
        ["git", "-C", project, "config", "--bool", "--get", "core.ignoreCase"],
        stdout=subprocess.PIPE,
    )
    if case.returncode not in (0, 1):
        case.check_returncode()
    ignore_case = case.stdout.strip() == b"true"
    command = index_command(project, dry_run=dry_run)
    nested = []
    indexed_root = None
    for name, blob in ignore_files(project, command, ignore_case).items():
        relative = Path(os.fsdecode(name))
        if any((project / part).is_symlink() for part in (relative, *relative.parents)):
            continue
        path = project / relative
        if relative.parent == Path(".") and (name != b".gitignore" or path.exists()):
            continue
        if path.is_file():
            contents = path.read_bytes()
        elif blob is not None and not path.exists():
            # Git uses the index copy when a skip-worktree ignore file is absent.
            contents = read_git(
                command, "cat-file", "blob", blob,
                reason=f"{relative} の Git オブジェクトを読み取れません。必要なオブジェクトが手元にあるか確認してください。",
            )
        else:
            continue
        if relative.parent == Path("."):
            indexed_root = contents
        else:
            scope = os.fsencode(relative.parent.as_posix())
            nested.extend((scope, exception) for exception in exclusions(contents))
    return ignore_case, nested, indexed_root


def can_hide_exception(rule, scope, exception):
    parents = scope.split(b"/") if scope else []
    exception_parents = exception.strip(b"/").split(b"/")[:-1]
    variable_path = not exception_parents and not exception.startswith(b"/")
    for part in exception_parents:
        if any(mark in part for mark in (b"*", b"?", b"[", b"\\")):
            variable_path = True
            break
        parents.append(part)

    pattern = rule.strip(b"/")
    if not rule.startswith(b"/") and b"/" not in pattern:
        return variable_path or any(fnmatchcase(parent, pattern) for parent in parents)

    prefixes = [b"/".join(parents[:length]) for length in range(1, len(parents) + 1)]
    if any(fnmatchcase(prefix, pattern) for prefix in prefixes):
        return True
    # An unanchored exception stays inside its .gitignore scope.
    return variable_path and (not prefixes or pattern.startswith(prefixes[-1] + b"/"))


def merge_gitignore(original, template, *, ignore_case=False, nested_exceptions=()):
    normalize = bytes.lower if ignore_case else bytes
    prefix = BOM if original.startswith(BOM) else b""
    content = original[len(prefix):]
    existing = rules(content)
    present = {normalize(rule.strip(b"/")) for rule in existing if not rule.startswith(b"!")}
    root_exceptions = exclusions(original)
    protected = {normalize(exception.strip(b"/")) for exception in root_exceptions}
    exceptions = [(b"", normalize(exception)) for exception in root_exceptions]
    exceptions.extend((normalize(scope), normalize(exception)) for scope, exception in nested_exceptions)
    template_rules = rules(template)
    added = []
    for rule in template_rules:
        pattern = normalize(rule)
        name = pattern.strip(b"/")
        if name in present or name in protected:
            continue
        if any(can_hide_exception(pattern, scope, exception) for scope, exception in exceptions):
            continue
        added.append(rule)
        present.add(name)
    if not added:
        return original, []
    additions = [rule.decode("utf-8") for rule in added]
    if not original and added == template_rules:
        return template, additions

    # Keep existing rules later in the file so Git gives them precedence.
    newline = b"\r\n" if b"\r\n" in content else b"\n"
    defaults = newline.join(added) + newline
    separator = newline if content and not content.startswith((b"\r\n", b"\n")) else b""
    return prefix + defaults + separator + content, additions
