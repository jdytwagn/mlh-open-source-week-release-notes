# Release Notes CLI

Small Python command-line tool for MLH Global Hack Week: Open Source Week. It reads a UTF-8 JSON list of change records and writes a Markdown release draft. The draft always groups entries as **Features**, then **Fixes**, then **Docs**. Within a section, records stay in the order they appeared in the file.

Only the Python standard library is used.

Built in Grok Build with Grok 4.7 for the MLH Open Source Week mini-app
challenge. The sample input contains invented changes for demonstration.

## Run

From this directory:

```bash
python -m release_notes sample/changes.json
python -m release_notes sample/changes.json -o RELEASE.md --title "1.4.0"
python -m release_notes --help
```

Validation problems are printed to stderr, one `error:` line per problem, and the process exits with status 1.

## Change records

The file must be a JSON array. Each element is an object:

| Field | Required | Value |
| --- | --- | --- |
| `category` | yes | `feature` or `features`, `fix` or `fixes`, `docs` |
| `summary` | yes | non-empty string |
| `pr` | no | positive integer, or `null` |

```json
[
  {"category": "feature", "summary": "Add JSON release draft generation", "pr": 12},
  {"category": "fix", "summary": "修正时区解析在 UTC+8 下少一天的问题", "pr": 18},
  {"category": "docs", "summary": "Document the change record schema"}
]
```

## Tests

```bash
python -m unittest discover -s tests -v
```
