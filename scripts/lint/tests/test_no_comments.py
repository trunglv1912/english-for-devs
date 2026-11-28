"""Tests for no_comments."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import no_comments


def quiet_main(argv):
    with contextlib.redirect_stderr(io.StringIO()):
        return no_comments.main(argv)


def lines(findings):
    return [line for line, _ in findings]


class PythonTest(unittest.TestCase):
    def test_flags_plain_comment(self):
        self.assertEqual(lines(no_comments.python_findings("x = 1\n# note\n")), [2])

    def test_allows_directives_and_why(self):
        source = (
            "#!/usr/bin/env python3\n"
            "import os  # noqa: F401\n"
            "x = []  # type: ignore[var-annotated]\n"
            "y = 1  # pragma: no cover\n"
            "# ruff: noqa: E501\n"
            "# WHY: the driver needs a sync session\n"
        )
        self.assertEqual(no_comments.python_findings(source), [])

    def test_shebang_only_on_first_line(self):
        self.assertEqual(lines(no_comments.python_findings("x = 1\n#!/bin/sh\n")), [2])

    def test_hash_inside_string_is_not_a_comment(self):
        self.assertEqual(no_comments.python_findings('url = "https://example.com/#top"\n'), [])

    def test_module_docstring_allowed_elsewhere_flagged(self):
        source = '"""Module."""\n\n\ndef f():\n    """Doc."""\n    return 1\n'
        self.assertEqual(lines(no_comments.python_findings(source)), [5])

    def test_unparsable_source_is_reported(self):
        self.assertEqual(len(no_comments.python_findings("def (:\n")), 1)


class ScriptTest(unittest.TestCase):
    def find(self, source, css=False):
        return lines(no_comments.script_findings(source, css))

    def test_flags_line_and_block_comments(self):
        self.assertEqual(self.find("const a = 1;\n// note\n/* block\n more */\n"), [2, 3])

    def test_urls_in_strings_and_templates(self):
        source = "const a = 'https://example.com';\nconst b = \"//x\";\nconst c = `see https://example.com ${a}`;\n"
        self.assertEqual(self.find(source), [])

    def test_comment_inside_template_expression(self):
        self.assertEqual(self.find("const t = `a ${b /* c */} d`;\n"), [1])

    def test_nested_template_and_braces(self):
        source = "const t = `x ${f({ a: `y ${z}` })} // still text`;\nconst u = 1; // real\n"
        self.assertEqual(self.find(source), [2])

    def test_regex_is_not_a_comment(self):
        source = "const r = /\\/\\//g;\nconst s = x.replace(/[/]/, '');\nreturn /a\\/b/.test(v);\n"
        self.assertEqual(self.find(source), [])

    def test_division_then_comment(self):
        self.assertEqual(self.find("const q = a / b; // half\n"), [1])

    def test_jsx_closing_tag_and_comment(self):
        source = "return <div>{x}</div>; // c\nconst e = <p>{/* jsx */}</p>;\n"
        self.assertEqual(self.find(source), [1, 2])

    def test_allowed_directives(self):
        source = (
            "#!/usr/bin/env node\n"
            '/// <reference types="next" />\n'
            "// eslint-disable-next-line no-console\n"
            "/* eslint-disable */\n"
            "// @ts-expect-error -- the generated type lacks the field\n"
            "// WHY: the browser fires twice in dev\n"
        )
        self.assertEqual(self.find(source), [])

    def test_ts_expect_error_needs_reason(self):
        self.assertEqual(self.find("// @ts-expect-error\n// @ts-ignore\n"), [1, 2])

    def test_css(self):
        source = (
            "a { background: url(https://example.com/x.png); }\n"
            "/* stylelint-disable */\n"
            'b { content: "/* no */"; }\n'
            "/* note */\n"
        )
        self.assertEqual(self.find(source, css=True), [4])


class MainTest(unittest.TestCase):
    def test_explicit_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp, "bad.ts")
            bad.write_text("// x\n", encoding="utf-8")
            good = Path(tmp, "good.py")
            good.write_text('"""Doc."""\n', encoding="utf-8")
            ignored = Path(tmp, "notes.md")
            ignored.write_text("# title\n", encoding="utf-8")
            self.assertEqual(quiet_main([str(good), str(ignored)]), 0)
            self.assertEqual(quiet_main([str(bad)]), 1)

    def test_skips_vendored_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            vendored = Path(tmp, "node_modules", "x.js")
            vendored.parent.mkdir()
            vendored.write_text("// x\n", encoding="utf-8")
            self.assertEqual(quiet_main([str(vendored)]), 0)


if __name__ == "__main__":
    unittest.main()
