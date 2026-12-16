# Configuration

`.devrail/project.json` is written by `/devrail:setup` or `devrail.py set KEY VALUE`. You can also edit it by hand. `python3 plugin/scripts/devrail.py status` lists every setting as `ok` or `PLEASE SET`.

There are no defaults. The wizard shows suggestions for text answers, but a suggestion is never applied unless you choose it.

| Key | Values | Asked when |
|---|---|---|
| `project.name` | text | always |
| `repos` | list of `{name, path, role, pack}`; role is backend, frontend, schema, library, infra or other; pack is a folder in `plugin/packs`, your own name, or `none` | always |
| `tracker.type` | jira, github, gitlab, manual | always |
| `vcs.type` | github, gitlab, none | always |
| `vcs.handoff` | local, push, pr | when `vcs.type` is a host |
| `branching.strategy` | fixed, trunk, ticket-field, gitflow, release-branch, ask | always |
| `branching.base` | branch name | fixed, trunk |
| `branching.field`, `branching.base_template` | field name, template with `{value}` | ticket-field |
| `branching.develop`, `branching.main` | branch names | gitflow |
| `branching.release_pattern` | glob such as `release/*` | release-branch |
| `branching.feature_template` | template with `{key}` | always |
| `commit.format` | conventional, template, free | always |
| `commit.template` | template with `{summary}` | commit.format is template |
| `kb.mode` | in-repo, separate-repo | always |
| `kb.repo` | name of one of your repositories | kb.mode is in-repo |
| `kb.path` | folder relative to the project root. in-repo: inside the repository's folder. separate-repo: where the knowledge base repository is created or cloned | always |
| `kb.remote` | git URL, or `none` to add it later | kb.mode is separate-repo |
| `kb.write_policy` | ticket-keyed, lead-curated, open | always |
| `index.provider` | regex, ctags, none | always |
| `tests.e2e` | playwright, none | always |
| `tests.dir` | folder | tests.e2e is playwright |

Resolution: `.devrail/project.json`, then `.devrail/local.json` on top (git-ignored, for one developer). Environment variable `DEVRAIL_PROJECT` points the tools at a project root other than the current folder.

## Extra files

- `.devrail/guard.json`: `{"deny": [{"pattern": "regex", "message": "why"}], "protected_branches": ["live"]}`. Adds to the core guard; cannot weaken it.
- `.devrail/rules/*.md`: one file per rule group. Suggested front matter: `applies_to` (globs), `stages`, `enforced_by` (guard, verifier or advisory), `severity` (hard or soft). A rule that nothing enforces is advice and should say so.
- `.devrail/guides/*.md`: guides for your languages and frameworks. `/devrail:guide-add` creates them from an existing standard.
- `.devrail/architecture.md`: the project context written by `/devrail:setup`: purpose, repositories, backend and frontend structure, data, environments, commands, high-risk areas.
- `.devrail/packs/<name>/`: your own packs (`pack.json`, `guide.md`, `rubric.md`). A project pack wins over a plugin pack of the same name.

## Environment

- `DEVRAIL_PROFILE=strict` makes the guard also flag `password = "..."` style assignments in written files.
