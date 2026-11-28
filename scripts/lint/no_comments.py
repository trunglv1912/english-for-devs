"""Fail on comments in product code; only tool directives and WHY: notes are allowed."""

from __future__ import annotations

import ast
import io
import sys
import tokenize
from pathlib import Path

from repo_files import relative, repo_files, skipped

EXTENSIONS = frozenset({".py", ".ts", ".tsx", ".css", ".mjs", ".js"})
PYTHON_DIRECTIVES = ("noqa", "type:", "pragma", "ruff:", "WHY:")
SCRIPT_DIRECTIVES = ("eslint-", "stylelint-", "WHY:")
TS_EXPECT_ERROR = "@ts-expect-error"
REGEX_AFTER = frozenset("(,=:[!&|?{};+-*%~^")
REGEX_KEYWORDS = frozenset(
    {
        "return",
        "typeof",
        "case",
        "do",
        "else",
        "in",
        "of",
        "new",
        "delete",
        "void",
        "throw",
        "instanceof",
        "yield",
        "await",
    }
)

Finding = tuple[int, str]


def python_findings(source: str) -> list[Finding]:
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
        tree = ast.parse(source)
    except (tokenize.TokenError, SyntaxError) as error:
        return [(getattr(error, "lineno", None) or 1, f"cannot parse: {error}")]
    findings = [
        (token.start[0], token.string)
        for token in tokens
        if token.type == tokenize.COMMENT and not python_comment_allowed(token)
    ]
    first = tree.body[0] if tree.body else None
    findings += [
        (node.lineno, "docstring allowed only as the first statement of a module")
        for node in ast.walk(tree)
        if is_string_statement(node) and node is not first
    ]
    return sorted(findings)


def python_comment_allowed(token: tokenize.TokenInfo) -> bool:
    if token.start == (1, 0) and token.string.startswith("#!"):
        return True
    return token.string[1:].strip().startswith(PYTHON_DIRECTIVES)


def is_string_statement(node: ast.AST) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)


def script_comment_allowed(text: str) -> bool:
    if text.startswith("///"):
        return text[3:].lstrip().startswith("<reference")
    body = text[2:].lstrip(" \t*")
    if body.startswith(TS_EXPECT_ERROR):
        return bool(body[len(TS_EXPECT_ERROR) :].strip(" \t-:*/"))
    return body.startswith(SCRIPT_DIRECTIVES)


def quote_end(source: str, start: int) -> int:
    quote, i = source[start], start + 1
    while i < len(source):
        if source[i] == "\\":
            i += 2
        elif source[i] == quote:
            return i + 1
        elif source[i] == "\n":
            return i
        else:
            i += 1
    return len(source)


def template_end(source: str, i: int) -> tuple[int, bool]:
    while i < len(source):
        if source[i] == "\\":
            i += 2
        elif source[i] == "`":
            return i + 1, False
        elif source.startswith("${", i):
            return i + 2, True
        else:
            i += 1
    return len(source), False


def regex_end(source: str, start: int) -> int | None:
    i, in_class = start + 1, False
    while i < len(source):
        char = source[i]
        if char == "\\":
            i += 2
            continue
        if char == "\n":
            return None
        if char == "[":
            in_class = True
        elif char == "]":
            in_class = False
        elif char == "/" and not in_class:
            return i + 1
        i += 1
    return None


def is_identifier_char(char: str) -> bool:
    return char.isalnum() or char in "_$"


def script_findings(source: str, css: bool) -> list[Finding]:
    findings: list[Finding] = []
    template_depths: list[int] = []
    previous, word = "", ""
    i = source.find("\n") if source.startswith("#!") else 0
    i = len(source) if i < 0 else i
    while i < len(source):
        char = source[i]
        if source.startswith("/*", i) or (not css and source.startswith("//", i)):
            closer = "*/" if char == "/" and source[i + 1] == "*" else "\n"
            end = source.find(closer, i + 2)
            end = len(source) if end < 0 else end + (2 if closer == "*/" else 0)
            text = source[i:end]
            if not script_comment_allowed(text):
                findings.append((source.count("\n", 0, i) + 1, text.splitlines()[0]))
            i = end
            continue
        if char in "'\"":
            i, previous, word = quote_end(source, i), '"', ""
            continue
        if not css and (char == "`" or (char == "}" and template_depths and template_depths[-1] == 0)):
            if char == "}":
                template_depths.pop()
            i, opened = template_end(source, i + 1)
            if opened:
                template_depths.append(0)
            previous, word = ("(" if opened else '"'), ""
            continue
        if not css and char == "/" and (previous == "" or previous in REGEX_AFTER or word in REGEX_KEYWORDS):
            end = regex_end(source, i)
            if end is not None:
                i, previous, word = end, '"', ""
                continue
        if template_depths and char in "{}":
            template_depths[-1] += 1 if char == "{" else -1
        if not char.isspace():
            if is_identifier_char(char):
                word = word + char if i > 0 and is_identifier_char(source[i - 1]) else char
            else:
                word = ""
            previous = char
        i += 1
    return findings


def file_findings(path: Path) -> list[Finding]:
    source = path.read_text(encoding="utf-8")
    if path.suffix == ".py":
        return python_findings(source)
    return script_findings(source, css=path.suffix == ".css")


def checked(path: Path) -> bool:
    return path.suffix in EXTENSIONS and not skipped(path)


def main(argv: list[str]) -> int:
    paths = [Path(arg) for arg in argv] if argv else repo_files()
    problems = [
        f"{relative(path)}:{line}: comment not allowed (only tool directives or WHY:): {text.strip()[:80]}"
        for path in paths
        if checked(path)
        for line, text in file_findings(path)
    ]
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
