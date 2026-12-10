"""Validate change records and render a deterministic Markdown draft."""

import json
from pathlib import Path

SECTION_ORDER = ("feature", "fix", "docs")
SECTION_TITLES = {
    "feature": "Features",
    "fix": "Fixes",
    "docs": "Docs",
}
CATEGORY_ALIASES = {
    "feature": "feature",
    "features": "feature",
    "fix": "fix",
    "fixes": "fix",
    "docs": "docs",
}
ALLOWED_FIELDS = {"category", "summary", "pr"}


class ValidationError(Exception):
    """One or more problems with a release-notes input file."""

    def __init__(self, messages):
        self.messages = list(messages)
        super().__init__("\n".join(self.messages))


def load_changes(path):
    """Read UTF-8 JSON from *path* and return normalized change records."""
    file_path = Path(path)
    try:
        text = file_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ValidationError([f"file not found: {file_path}"]) from None
    except UnicodeDecodeError as exc:
        raise ValidationError(
            [f"file is not valid UTF-8: {file_path} ({exc.reason})"]
        ) from None
    except OSError as exc:
        reason = exc.strerror or str(exc)
        raise ValidationError([f"could not read {file_path}: {reason}"]) from None

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValidationError(
            [
                f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
            ]
        ) from None
    return validate_changes(data)


def validate_changes(data):
    """Return normalized records or raise ValidationError with every problem."""
    if not isinstance(data, list):
        raise ValidationError(["expected a JSON array of change records"])

    errors = []
    records = []
    for index, item in enumerate(data):
        prefix = f"changes[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix}: expected an object with category and summary")
            continue

        for field in sorted(set(item) - ALLOWED_FIELDS):
            errors.append(f"{prefix}: unknown field {field!r}")

        category = _parse_category(item, prefix, errors)
        summary = _parse_summary(item, prefix, errors)
        pr_number = _parse_pr(item, prefix, errors)
        if category is None or summary is None or pr_number is _INVALID:
            continue
        records.append(
            {"category": category, "summary": summary, "pr": pr_number}
        )
    if errors:
        raise ValidationError(errors)
    return records


_INVALID = object()


def _parse_category(item, prefix, errors):
    if "category" not in item:
        errors.append(
            f"{prefix}: category is required (feature, fix, or docs)"
        )
        return None
    raw = item["category"]
    if not isinstance(raw, str):
        errors.append(
            f"{prefix}.category: expected a string, got {_describe(raw)}"
        )
        return None
    canonical = CATEGORY_ALIASES.get(raw.strip().lower())
    if canonical is None:
        errors.append(
            f"{prefix}.category: expected feature, fix, or docs, got {_describe(raw)}"
        )
        return None
    return canonical


def _parse_summary(item, prefix, errors):
    if "summary" not in item:
        errors.append(f"{prefix}: summary is required")
        return None
    raw = item["summary"]
    if not isinstance(raw, str):
        errors.append(
            f"{prefix}.summary: expected a non-empty string, got {_describe(raw)}"
        )
        return None
    summary = raw.strip()
    if not summary:
        errors.append(f"{prefix}.summary: expected a non-empty string")
        return None
    return summary


def _parse_pr(item, prefix, errors):
    if "pr" not in item or item["pr"] is None:
        return None
    raw = item["pr"]
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        errors.append(
            f"{prefix}.pr: expected a positive integer or null, got {_describe(raw)}"
        )
        return _INVALID
    return raw


def _describe(value):
    return json.dumps(value, ensure_ascii=False)


def render_release(records, title="Release Notes"):
    """Group records into Features, Fixes, then Docs, preserving input order."""
    grouped = {key: [] for key in SECTION_ORDER}
    for record in records:
        grouped[record["category"]].append(record)

    lines = [f"# {title}", ""]
    emitted = 0
    for key in SECTION_ORDER:
        items = grouped[key]
        if not items:
            continue
        if emitted:
            lines.append("")
        emitted += 1
        lines.append(f"## {SECTION_TITLES[key]}")
        lines.append("")
        for item in items:
            bullet = f"- {item['summary']}"
            if item["pr"] is not None:
                bullet += f" (#{item['pr']})"
            lines.append(bullet)
    if emitted == 0:
        lines.append("_No changes._")
    lines.append("")
    return "\n".join(lines)
