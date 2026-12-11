from pathlib import Path


def add_missing(target, defaults, additions, section=None):
    from tomlkit import item

    for key, value in defaults.items():
        if key not in target:
            target[key] = value
            label = f"[{section}] {key}" if section else key
            additions.append(f"{label} = {item(value).as_string()}")


def merge_clippy(original, template):
    try:
        import tomlkit
    except ModuleNotFoundError as error:
        if error.name != "tomlkit":
            raise
        requirements = Path(__file__).with_name("requirements.txt")
        raise ValueError(f"clippy.toml updates require TOML Kit. See {requirements}") from error

    settings = tomlkit.parse(original)
    defaults = tomlkit.parse(template)
    additions = []
    add_missing(settings, defaults, additions)
    if not additions:
        return original, additions

    updated = tomlkit.dumps(settings).encode("utf-8")
    tomlkit.parse(updated)
    return updated, additions
