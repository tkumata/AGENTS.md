from collections.abc import MutableMapping

import tomlkit
from tomlkit.items import InlineTable
from toml_settings import add_missing


def lint_table(parent, key):
    if key not in parent:
        parent[key] = tomlkit.inline_table() if isinstance(parent, InlineTable) else tomlkit.table()
    table = parent[key]
    if not isinstance(table, MutableMapping):
        raise ValueError(f"Expected {key} to be a table")
    return table


def merge_manifest(original, template):
    manifest = tomlkit.parse(original)
    defaults = tomlkit.parse(template)
    if "package" not in manifest and "workspace" in manifest:
        return original, [], "Kept Cargo.toml: virtual workspace. No package settings were added."
    package = manifest.get("package")
    if not isinstance(package, MutableMapping):
        raise ValueError("Expected a Cargo package or workspace manifest")

    additions = []
    add_missing(package, defaults["package"], additions, "package")
    lints = lint_table(manifest, "lints")
    notice = None
    if lints.get("workspace") is True:
        notice = "Kept Cargo.toml [lints]: settings are inherited from the workspace."
    else:
        for tool, rules in defaults["lints"].items():
            add_missing(lint_table(lints, tool), rules, additions, f"lints.{tool}")

    if not additions:
        return original, additions, notice
    updated = tomlkit.dumps(manifest).encode("utf-8")
    tomlkit.parse(updated)
    return updated, additions, notice
