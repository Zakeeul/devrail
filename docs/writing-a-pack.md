# Writing a pack

A pack is a folder under `plugin/packs/<name>/` (or copy it next to your project and point `repos[].pack` at the name).

| File | Purpose |
|---|---|
| `pack.json` | `name`, `language`, `detect` (marker files), `commands` (`syntax`, `unit`, `format`, with `{file}`, `{path}`, `{project}`, `{filter}` placeholders), `notes` |
| `guide.md` | conventions the agents follow while implementing: layering, naming, data access, error handling, security habits |
| `rubric.md` | extra verify checks, each one specific enough to pass or fail |

Guidelines
- Describe how to find the project's own conventions before stating a rule: "copy the nearest existing feature" beats a generic style.
- Keep each file under about 60 lines. They are loaded into context.
- A command must be fast. Prefer checking the touched project or files over a full build.
- Do not name a company, product or internal host.

Add a golden test for the code map when your language needs the `regex` provider extended: add a case in `tests/test_devrail.py` that parses a small snippet and asserts the types, methods and base types.
