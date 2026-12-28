---
name: setup
description: First-run and repair setup for a project. Asks one question at a time, creates the project context and the knowledge base, checks the tools. Use for /devrail:setup and whenever a command reports PLEASE SET.
---
# Setup

There are no defaults. Ask, save each answer at once, and never pick for the developer. The developer can stop at any point; re-running continues where it stopped.

Scripts are in `${CLAUDE_PLUGIN_ROOT}/scripts`. Run them with `python3`.

## 0. Where are we
Confirm the project root with the developer: the folder that contains all repositories of the project, or the single repository for a monorepo. `.devrail/` is created there. If `.devrail/project.json` already exists, say so and continue with what is missing.

## 1. Settings, one question at a time
Loop:
1. `devrail.py next --json`. If it returns `{"done": true}`, go to step 2.
2. Ask that question with AskUserQuestion. A `choice` question offers its `choices` as options. A `text` question that has `suggest` offers the suggestion as one option and lets the developer type another. Explain each option in a short phrase when the question's prompt does.
3. `repos`: run `devrail.py detect` and show what it found (path, role, suggested pack). Ask per candidate whether it is a repository of this project, then its name, role and pack. A candidate whose pack is `none` has no pack yet: say so and let the developer choose none, or name a pack they will add under `.devrail/packs/<name>/` (see docs/writing-a-pack.md). Then ask whether any repository is missing from the list. Save each with `devrail.py add-repo --name N --path P --role R --pack K`.
4. Save with `devrail.py set KEY VALUE`. If it rejects the value, say why and ask again. Loop.

When asking `kb.mode`, explain both options plainly:
- **in-repo**: the knowledge base is a folder in one of your repositories and travels with the code. Ticket working files stay out of git.
- **separate-repo**: the knowledge base is its own git repository with its own remote. It is pulled before and pushed after every ticket, so a team shares what was learned. Choosing it authorises automatic pushes of the knowledge base repository only; source repositories are never pushed without a confirmation.

## 2. Tools
Run `doctor.py --offline` and fix each FAIL with the developer. Typical fixes: install or log in to `gh` or `glab` (tell them to type `! gh auth login` so it runs in this session), connect the Atlassian MCP for Jira (`/mcp`), install `universal-ctags`, run `npm install` in the tests folder.

## 3. Knowledge base
Run `kb_sync.py init`. Show its output. For `separate-repo` with a real remote, ask: "Push the new knowledge base repository to <remote> now?" On yes run `kb_sync.py push "chore(kb): scaffold knowledge base"` and report the result. Exit codes: 11 means a file looks sensitive (show the list), 12 means the remote is unreachable (explain the credentials fix), 10 means a conflict.

## 4. Project context
Goal: `.devrail/architecture.md` and optional rules, so every later ticket starts with the project's own facts.
1. Prefill. Build the code map if `index.provider` is not `none` (`devrail_index.py build`). Read each repository's README, any CLAUDE.md or docs folder, and its top-level layout. Draft each section of `${CLAUDE_PLUGIN_ROOT}/templates/context/architecture.md` from what you found. Mark anything you inferred as inferred.
2. Confirm section by section with AskUserQuestion: show the draft, options **Looks right**, **I will edit it** (take their text), **Skip for now**. Sections: purpose, repositories and relations, backend structure, frontend structure, data and schema ownership, environments (which are safe for development and tests, which are never to be touched), build/run/test commands per repository, high-risk areas, conventions.
3. Write `.devrail/architecture.md` with what was confirmed.
4. Rules: ask "Does the team have hard rules agents must follow (examples: schema changes only in one place, no direct pushes, money handling)?" For each one the developer gives, write `.devrail/rules/<id>.md` from `${CLAUDE_PLUGIN_ROOT}/templates/context/rule.md`, and ask what enforces it. If it is a command that must never run, also add a pattern to `.devrail/guard.json` (`{"deny": [{"pattern": "regex", "message": "why"}], "protected_branches": []}`) and test it with a harmless example.
5. Ask for existing coding standards (file or URL). For each, run the `kb` skill action guide-add.
6. Ask whether any branches besides main, master, develop and release/* must never be pushed to; add them to `protected_branches`.

## 5. Optional extras
Offer, one at a time: `/devrail:kb-seed` (draft module cards from the code map), `/devrail:kb-add` (fill architecture, domain, data-model or onboarding cards by interview), `/devrail:qa-init` (when `tests.e2e` is playwright).

## 6. Wrap up
Run `doctor.py`. Print the settings (`devrail.py status`). Tell the developer what to commit and where: `.devrail/project.json`, `architecture.md`, `rules/`, `guides/`, `guard.json` (never `local.json`), and for an in-repo knowledge base the knowledge folder. If the project root is not itself a git repository, say that these files will not be shared until they are committed in some repository. End with: "Start a ticket with /devrail:start <KEY>, or /devrail:task \"<what to do>\"."

The terminal wizard `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/devrail.py setup` covers step 1 and the knowledge base scaffold without Claude; the context interview needs Claude.
