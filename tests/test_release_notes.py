import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from release_notes.cli import build_parser, main
from release_notes.generate import ValidationError, render_release, validate_changes

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "sample" / "changes.json"

EXPECTED_SAMPLE = """# Release Notes

## Features

- Add JSON release draft generation (#12)
- 支持通过标准输出打印发布说明 (#15)

## Fixes

- 修正时区解析在 UTC+8 下少一天的问题 (#18)
- Reject empty summaries before rendering

## Docs

- Document the change record schema
"""


class RenderTests(unittest.TestCase):
    def test_sample_groups_in_section_order_and_keeps_input_order(self):
        records = validate_changes(json.loads(SAMPLE.read_text(encoding="utf-8")))
        self.assertEqual(render_release(records), EXPECTED_SAMPLE)

    def test_same_records_always_render_the_same_markdown(self):
        records = validate_changes(
            [
                {"category": "docs", "summary": "Note the flag"},
                {"category": "fix", "summary": "Close the gap", "pr": 3},
            ]
        )
        first = render_release(records, title="1.0.0")
        second = render_release(list(records), title="1.0.0")
        self.assertEqual(first, second)
        self.assertIn("## Fixes\n\n- Close the gap (#3)", first)
        self.assertLess(first.index("## Fixes"), first.index("## Docs"))

    def test_empty_list_renders_a_placeholder(self):
        self.assertEqual(
            render_release([]),
            "# Release Notes\n\n_No changes._\n",
        )

    def test_omits_empty_sections_and_optional_pr(self):
        markdown = render_release(
            validate_changes([{"category": "Docs", "summary": "  Write the guide  ", "pr": None}])
        )
        self.assertNotIn("## Features", markdown)
        self.assertNotIn("## Fixes", markdown)
        self.assertIn("- Write the guide\n", markdown)
        self.assertNotIn("(#", markdown)


class ValidationTests(unittest.TestCase):
    def test_reports_every_record_problem(self):
        with self.assertRaises(ValidationError) as caught:
            validate_changes(
                [
                    {"summary": "Missing category"},
                    "not-an-object",
                    {"category": "chore", "summary": "   ", "pr": 0, "author": "a"},
                    {"category": "fix", "summary": "Ok", "pr": True},
                ]
            )
        messages = caught.exception.messages
        self.assertTrue(any("changes[0]: category is required" in msg for msg in messages))
        self.assertTrue(any("changes[1]: expected an object" in msg for msg in messages))
        self.assertTrue(any("changes[2]: unknown field 'author'" in msg for msg in messages))
        self.assertTrue(any("changes[2].category:" in msg for msg in messages))
        self.assertTrue(any("changes[2].summary:" in msg for msg in messages))
        self.assertTrue(any("changes[2].pr:" in msg for msg in messages))
        self.assertTrue(any("changes[3].pr:" in msg and "true" in msg for msg in messages))

    def test_rejects_non_array_and_non_string_summary(self):
        with self.assertRaises(ValidationError) as caught:
            validate_changes({"category": "fix", "summary": "nope"})
        self.assertEqual(
            caught.exception.messages,
            ["expected a JSON array of change records"],
        )
        with self.assertRaises(ValidationError) as caught:
            validate_changes([{"category": "fix", "summary": 12}])
        self.assertIn("non-empty string", caught.exception.messages[0])


class CliTests(unittest.TestCase):
    def test_help_documents_schema_and_example(self):
        help_text = build_parser().format_help()
        self.assertIn("Features, Fixes, and Docs", help_text)
        self.assertIn("category", help_text)
        self.assertIn("python -m release_notes sample/changes.json", help_text)

    def test_cli_writes_utf8_markdown_and_prints_validation_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "RELEASE.md"
            status = main([str(SAMPLE), "-o", str(output), "--title", "Week 1"])
            self.assertEqual(status, 0)
            written = output.read_text(encoding="utf-8")
            self.assertTrue(written.startswith("# Week 1\n"))
            self.assertIn("UTC+8", written)

            bad = Path(directory) / "bad.json"
            bad.write_text("{", encoding="utf-8")
            stderr = __import__("io").StringIO()
            with _redirect_stderr(stderr):
                status = main([str(bad)])
            self.assertEqual(status, 1)
            self.assertIn("error: invalid JSON at line 1", stderr.getvalue())

    def test_module_invocation_matches_sample(self):
        completed = subprocess.run(
            [sys.executable, "-m", "release_notes", str(SAMPLE)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, EXPECTED_SAMPLE)
        self.assertEqual(completed.stderr, "")


class _redirect_stderr:
    def __init__(self, buffer):
        self.buffer = buffer
        self._previous = None

    def __enter__(self):
        self._previous = sys.stderr
        sys.stderr = self.buffer
        return self.buffer

    def __exit__(self, exc_type, exc, tb):
        sys.stderr = self._previous
        return False


if __name__ == "__main__":
    unittest.main()
