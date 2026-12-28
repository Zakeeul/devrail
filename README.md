# devrail

A Claude Code plugin that gives any project the same careful path from ticket to reviewed commit: analyse, ask, spec, approve, implement test-first, verify independently, review, hand off. It works with Jira, GitHub issues, GitLab issues or tickets you type in, on GitHub or GitLab, in any language that has a pack.

Status: **v0.1, early**. The setup wizard, settings, branching rules, guard hook, secret scan and code map have automated tests. The skills, agents and commands are written but have not yet been run end to end on a real ticket. Treat it as a base to try and improve.

## What you get

| Part | What it does |
|---|---|
| Setup | Detects repositories, asks one question at a time, creates the knowledge base and the project context, checks tools. `/devrail:doctor` lists what is missing.
| Settings | Saved at once, never defaulted. **No defaults**: an unset choice shows as `PLEASE SET` and the flow will not start. |
| Stage flow | intake, analyze, clarify, design, spec (you approve), implement, verify, review, handoff, learn |
| Branching strategies | `fixed`, `trunk`, `ticket-field` (fix version, milestone, label), `gitflow`, `release-branch`, `ask`. See `docs/branching.md`. |
| Trackers | Jira (Atlassian MCP), GitHub issues (`gh`), GitLab issues (`glab`), manual |
| Git hosts | GitHub, GitLab, none. Handoff is local commits, push, or pull/merge request, always after you confirm. |
| Knowledge base | In a repo or in its own git repository. Scaffold, guide, templates, pull and push with a sensitive-data check, drafts seeded from the code map, freshness check. See `docs/knowledge-base.md`. |
| Language packs | Guide, verify rubric and commands per stack. Included: Laravel, Angular, .NET. Add your own. |
| Code map | Symbols and references from a git ref into SQLite. Providers: `regex` (built in), `ctags`. |
| Testing | Two-phase `/devrail:test` (approved acceptance criteria first, tests second), API baseline checks, Playwright project generator |
| Guard hook | Blocks force pushes, pushes to protected branches, piped installs, destructive git and SQL, credential reads and credentials in written files. Projects can add rules, never remove the core ones. |

## First run on a new project

1. Install the plugin (below), open Claude Code in the project folder.
2. `/devrail:setup`. It asks one question at a time and saves each answer:
   - which repositories you have (it detects them and suggests packs),
   - tracker, git host, what happens at the end of a ticket,
   - how the base branch is chosen, branch and commit naming,
   - where the knowledge base lives: **inside a repo** or **its own git repository** with its own remote,
   - code map, end-to-end tests.
3. It then checks your tools (`gh`, `glab`, Jira connection, ctags, npm), creates the knowledge base (and clones or pushes it for a separate repository), and interviews you about the project: purpose, how repositories relate, backend and frontend structure, data, safe environments, commands, risky areas, hard rules. The answers become `.devrail/architecture.md` and `.devrail/rules/`.
4. `/devrail:doctor` lists anything still missing. Commit `.devrail/` so teammates get the same setup.
5. `/devrail:start KEY` or `/devrail:task "..."`.

## Install

Requires Claude Code, Python 3.8 or newer and git. Tracker and host CLIs (`gh`, `glab`) or the Atlassian MCP only if you use them.

```
/plugin marketplace add Zakeeul/devrail
/plugin install devrail@devrail
/devrail:setup
```

To try it from a clone: `claude --plugin-dir ./plugin`. The hooks call `python3`; on Windows make sure `python3` resolves, or edit `plugin/hooks/hooks.json`.

## Use

```
/devrail:setup                     once per project, answer each question
/devrail:start PROJ-12             a ticket from your tracker
/devrail:start PROJ-12 --quick     small, clear work
/devrail:task "add CSV export"     no tracker
/devrail:resume PROJ-12            after product answers or approval
/devrail:test api "orders list"    test a module without a ticket
/devrail:index build               build the code map
/devrail:kb-init                   create the knowledge base
/devrail:guide-add docs/style.md   turn a coding standard into a project guide
/devrail:qa-init                   generate the Playwright project
/devrail:status
/devrail:doctor                     what is missing for this project
/devrail:kb-sync pull|push         knowledge base repository (separate-repo mode)
/devrail:kb-add modules orders     fill a knowledge base card by interview
/devrail:kb-seed                   draft module cards from the code map
/devrail:kb-check                  cards whose code changed since verified
```

Without Claude, `python3 plugin/scripts/devrail.py setup` runs the same wizard in a terminal.

## Where project facts live

In your repository, under `.devrail/`:

```
.devrail/project.json    settings written by the wizard (commit it)
.devrail/local.json      your own values, git-ignored
.devrail/guard.json      extra deny patterns and protected branches (optional)
.devrail/rules/*.md      your rules (optional)
.devrail/guides/*.md     your language or framework guides (optional)
```

Settings are documented in `docs/configuration.md`; the schema is `plugin/schema/project.schema.json`.

## Layout

```
plugin/            what Claude Code installs
  commands/ skills/ agents/ hooks/ scripts/
  adapters/        tracker, git host, test runner contracts
  packs/           laravel, angular, dotnet
  templates/       ticket, handoff, knowledge base, Playwright project
  schema/
tests/             unit tests (standard library only)
tools/             repository checks
docs/
```

## Licence

MIT. See `LICENSE`.
