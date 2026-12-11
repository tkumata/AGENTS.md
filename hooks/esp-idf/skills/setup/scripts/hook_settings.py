import json
import re


PROJECT_SCRIPT = '"$(git rev-parse --show-toplevel)/.agent-hooks/'
ANY_MATCHER = (None, "", "*", ".*")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"Invalid JSON value: {value}")


def load_hooks(contents):
    config = json.loads(contents, object_pairs_hook=unique_object, parse_constant=invalid_constant) if contents.strip() else {}
    if not isinstance(config, dict) or not isinstance(config.setdefault("hooks", {}), dict):
        raise ValueError("Expected a JSON object for hooks configuration and its hooks property")
    for event, groups in config["hooks"].items():
        if not isinstance(groups, list):
            raise ValueError(f"Expected hooks.{event} to be an array")
        for group in groups:
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                raise ValueError(f"Expected a hook group with a hooks array under {event}")
            if group.get("matcher") is not None and not isinstance(group["matcher"], str):
                raise ValueError(f"Expected a string matcher under {event}")
            if any(not isinstance(handler, dict) for handler in group["hooks"]):
                raise ValueError(f"Expected hook objects under {event}")
    return config


def matcher_for(event, group):
    pattern = group.get("matcher")
    return None if event == "Stop" or pattern in ANY_MATCHER else pattern


def covers_matcher(existing, required):
    if existing is None or existing == required:
        return True
    if required is None or not re.fullmatch(r"[A-Za-z0-9_]+", required):
        return False
    try:
        return re.search(existing, required) is not None
    except re.error:
        return False


def same_handler(existing, required):
    if existing.get("type") != "command" or required.get("type") != "command":
        return existing == required
    command = required["command"]
    if existing.get("command") == command:
        return True

    # Recognize the project's earlier relative-path commands without running a shell.
    prefix, marker, rest = command.partition(PROJECT_SCRIPT)
    script, quote, arguments = rest.partition('"')
    if not marker or not quote:
        return False
    return any(
        existing.get("command") == prefix + (f'"{path}"' if quoted else path) + arguments
        for path in (f".agent-hooks/{script}", f"./.agent-hooks/{script}")
        for quoted in (False, True)
    )


def merge_hooks(original, template, *, report_legacy=None):
    config = load_hooks(original)
    defaults = load_hooks(template)["hooks"]
    additions = []
    reported = set()
    for event, groups in defaults.items():
        installed = config["hooks"].setdefault(event, [])
        for group in groups:
            matcher = matcher_for(event, group)
            missing = []
            for handler in group["hooks"]:
                matches = [
                    (matcher_for(event, current), registered)
                    for current in installed for registered in current["hooks"]
                    if same_handler(registered, handler)
                ]
                if not any(covers_matcher(pattern, matcher) for pattern, _ in matches):
                    missing.append(handler)
                if report_legacy is None or handler.get("type") != "command":
                    continue
                command = handler["command"]
                for _, registered in matches:
                    old = registered["command"]
                    key = (event, old, command)
                    if old == command or key in reported:
                        continue
                    reported.add(key)
                    report_legacy(
                        f".codex/hooks.json の旧フック（{event}）は相対パス {old!r} を使うため、"
                        "サブディレクトリから実行すると失敗します。"
                        f"個別設定を保持したまま、command を {json.dumps(command)} に変更してください。"
                        "同じ条件で新しいコマンドが登録済みの場合は、個別設定を引き継いで1件にまとめてください。"
                    )
            if not missing:
                continue

            # Keep each existing group intact and use the bundled matcher for new handlers.
            installed.append(dict(group, hooks=missing))
            label = f"{event} ({matcher})" if matcher is not None else event
            additions.extend(f"{label}: {handler['command']}" for handler in missing)

    if not additions:
        return original, []
    if not original.strip():
        return template, additions

    newline = "\r\n" if b"\r\n" in original else "\n"
    text = original.decode("utf-8-sig")
    indent_match = re.search(r'\n([ \t]+)"', text)
    indent = indent_match[1] if indent_match else (2 if "\n" in text.rstrip() else None)
    merged = json.dumps(config, ensure_ascii=False, indent=indent)
    if text.endswith("\n"):
        merged += "\n"
    bom = b"\xef\xbb\xbf" if original.startswith(b"\xef\xbb\xbf") else b""
    return bom + merged.replace("\n", newline).encode("utf-8"), additions
