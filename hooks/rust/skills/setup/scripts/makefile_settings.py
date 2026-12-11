import re


ASSIGNMENT = re.compile(rb"(?:(?:override|export|private)\s+)*([^\s:=]+?)\s*(?:::{0,2}|[?+!]?)=")
DEFINE = re.compile(rb"(?:(?:override|export|private)\s+)*define(?:\s|$)")
EVAL = re.compile(rb"\$[({]\s*eval(?:\s|[)}])")


def logical_lines(contents):
    pending = b""
    for line in contents.splitlines():
        pending += line
        escapes = len(line) - len(line.rstrip(b"\\"))
        if escapes % 2:
            pending = pending[:-1] + b" "
        else:
            yield pending
            pending = b""
    if pending:
        raise ValueError("Makefile ends with a line continuation")


def existing_targets(contents):
    if contents.startswith(b"\xef\xbb\xbf"):
        contents = contents[3:]
    targets = set()
    patterns = set()
    unresolved = set()
    definitions = 0
    conditionals = 0
    for line in logical_lines(contents):
        if line.startswith(b"\t"):
            continue
        code = line.split(b"#", 1)[0].strip()
        if not code:
            continue
        directive = code.split(maxsplit=1)[0]
        if DEFINE.match(code):
            definitions += 1
        elif directive == b"endef":
            definitions -= 1
        elif not definitions:
            if directive in (b"include", b"-include", b"sinclude"):
                unresolved.add("included makefiles")
                continue
            if directive in (b"ifeq", b"ifneq", b"ifdef", b"ifndef"):
                conditionals += 1
            elif directive == b"endif":
                conditionals -= 1
            if EVAL.search(code):
                unresolved.add("rules generated with eval")
            assignment = ASSIGNMENT.match(code)
            if assignment:
                if assignment[1] == b".RECIPEPREFIX":
                    unresolved.add("a custom recipe prefix")
                continue
            if directive in (b"ifeq", b"ifneq", b"ifdef", b"ifndef", b"else", b"endif"):
                continue
            header, separator, tail = code.partition(b":")
            if b"$" in header or b"\\" in header or any(mark in header for mark in (b"*", b"?", b"[")):
                unresolved.add("computed or wildcard targets")
                continue
            if not separator or ASSIGNMENT.match(tail.lstrip()):
                continue
            if header.rstrip().endswith(b"&"):
                header = header.rstrip()[:-1]
            for target in header.split():
                while target.startswith(b"./"):
                    target = target[2:]
                if b"%" in target:
                    patterns.add(target)
                else:
                    targets.add(target)
    if definitions or conditionals:
        raise ValueError("Makefile contains an unclosed conditional or define block")
    return targets, patterns, unresolved


def merge_makefile(original, template):
    targets, patterns, unresolved = existing_targets(original)
    missing = {}
    for block in template.strip().split(b"\n\n"):
        header, separator, _ = block.partition(b":")
        if not separator or len(header.split()) != 1:
            raise ValueError("Unexpected target in the bundled Makefile")
        if header != b".PHONY" and header not in targets:
            missing[header] = block
    if not missing:
        return original, []

    if b".DEFAULT" in targets:
        unresolved.add("a fallback recipe")
    for pattern in patterns:
        prefix, _, suffix = pattern.partition(b"%")
        if any(len(target) >= len(prefix) + len(suffix)
               and target.startswith(prefix) and target.endswith(suffix) for target in missing):
            unresolved.add(f"pattern target {pattern.decode('utf-8', errors='replace')}")
    if unresolved:
        raise ValueError("Cannot safely determine missing Makefile targets: " + ", ".join(sorted(unresolved)))

    newline = b"\r\n" if b"\r\n" in original else b"\n"
    rules = [b".PHONY: " + b" ".join(missing), *missing.values()]
    addition = (b"\n\n".join(rules) + b"\n").replace(b"\n", newline)
    separator = (newline if original.endswith(b"\n") else newline * 2) if original else b""
    return original + separator + addition, [f"target {name.decode('ascii')}" for name in missing]
