import json
import re


STRING = r'"(?:\\.|[^"\\])*"'
COMMENTS = re.compile(STRING + r"|//[^\r\n]*|/\*[\s\S]*?\*/")
TRAILING_COMMAS = re.compile(STRING + r"|,(?=[ \t\r\n]*[}\]])")
SPACE = re.compile(r"[ \t\r\n]*")


def without_comments(match):
    token = match[0]
    if token.startswith('"'):
        return token
    return re.sub(r"[^\r\n]", " ", token)


def without_trailing_comma(match):
    if match[0] != ",":
        return match[0]
    previous = match.start() - 1
    while previous >= 0 and match.string[previous] in " \t\r\n":
        previous -= 1
    if previous < 0 or match.string[previous] in "{[,:":
        return ","
    return " "


def invalid_constant(token):
    raise ValueError(f"Invalid JSON value: {token}")


def merge_settings(original, template):
    defaults = json.loads(template)
    text = original.decode("utf-8-sig")
    newline = "\r\n" if "\r\n" in text else "\n"
    bom = b"\xef\xbb\xbf" if original.startswith(b"\xef\xbb\xbf") else b""
    uncommented = COMMENTS.sub(without_comments, text)
    clean = TRAILING_COMMAS.sub(without_trailing_comma, uncommented)
    decoder = json.JSONDecoder(parse_constant=invalid_constant)
    additions = []
    edits = []

    def plan_object(start, defaults, path=()):
        position = SPACE.match(clean, start + 1).end()
        first_key = position
        existing = {}
        while clean[position] != "}":
            key, key_end = decoder.raw_decode(clean, position)
            colon = SPACE.match(clean, key_end).end()
            value_start = SPACE.match(clean, colon + 1).end()
            value, end = decoder.raw_decode(clean, value_start)
            if key in existing:
                raise ValueError(f"Duplicate VS Code setting: {key}")
            existing[key] = (value, value_start)
            position = SPACE.match(clean, end).end()
            if clean[position] == ",":
                position = SPACE.match(clean, position + 1).end()

        missing = {}
        for key, value in defaults.items():
            if key not in existing:
                missing[key] = value
                label = " / ".join((*path, key))
                additions.append(f"{label} = {json.dumps(value, ensure_ascii=False)}")
            elif isinstance(value, dict) and isinstance(existing[key][0], dict):
                plan_object(existing[key][1], value, (*path, key))
        if not missing:
            return

        line_start = text.rfind("\n", 0, start) + 1
        indent = re.match(r"[ \t]*", text[line_start:start])[0]
        member_prefix = text[text.rfind("\n", 0, first_key) + 1:first_key]
        member_indent = member_prefix if existing and member_prefix.isspace() else indent + "  "
        lines = json.dumps(missing, ensure_ascii=False, indent=2).splitlines()[1:-1]
        block = newline + newline.join(member_indent + line[2:] for line in lines)
        if existing:
            block += ","
        if not re.match(r"[ \t]*(?:\r\n|\n)", text[start + 1:]):
            block += newline + (member_indent if existing else indent)
        edits.append((start + 1, block))

    if not clean.strip():
        separator = newline if text and not text.endswith(("\r", "\n")) else ""
        additions = [f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in defaults.items()]
        rendered = json.dumps(defaults, ensure_ascii=False, indent=2).replace("\n", newline)
        return bom + (text + separator + rendered + newline).encode("utf-8"), additions

    if not isinstance(decoder.decode(clean), dict):
        raise ValueError("Expected a JSON object for VS Code settings")
    plan_object(SPACE.match(clean).end(), defaults)
    for offset, addition in sorted(edits, reverse=True):
        text = text[:offset] + addition + text[offset:]
    return bom + text.encode("utf-8"), additions
