# Knowledge base

The knowledge base is plain markdown in git. Agents read it before analysing a ticket and add to it when a ticket ends.

## Two places it can live

| | in-repo | separate-repo |
|---|---|---|
| Where | a folder inside one of your repositories | its own git repository with its own remote |
| Shared how | with the code, through normal commits and pull requests | pulled before and pushed after every ticket |
| `tickets/` working files | git-ignored | committed, so teammates see ticket state |
| Pushed automatically | never | yes, the knowledge base repository only; never a source repository |
| Good for | one repository, or a team that wants knowledge reviewed with code | several repositories, or knowledge shared across projects |

Choose with `/devrail:setup` (`kb.mode`). With `separate-repo`, give the remote URL, or type `none` to start local and add it later with `devrail.py set kb.remote <url>`. A new teammate runs `/devrail:setup` (or `/devrail:kb-init`) and the repository is cloned from the remote.

## Commands

- `/devrail:kb-init`: create the folders, guide and templates; set up the git repository for `separate-repo`.
- `/devrail:kb-sync pull|push|status`: normally run by the flow. Push scans changed files first and refuses real-looking email addresses and credentials.
- `/devrail:kb-add [folder] [name]`: fill one card from its template by interview. Each section is drafted from the code first, then you confirm, edit or skip it, one at a time. Every folder except `tickets/` has a template (see `KB-GUIDE.md`); the `<!-- ask: ... | look: ... -->` comments in a template are the questions and where to look.
- `/devrail:kb-seed`: draft module cards from the code map. Drafts are marked `status: draft`.
- `/devrail:kb-check`: list cards whose code changed since they were verified.
- `/devrail:guide-add`: turn an existing coding standard into a project guide.

## Exit codes of `kb_sync.py`

0 ok. 10 rebase conflict: resolve it in the knowledge base folder, `git rebase --continue`, push again. 11 a file looks sensitive: fix it and push again. 12 remote unreachable or push failed: the commit stays local. 2 not configured.

## Write policy

`ticket-keyed` (agents write only new files named for their ticket or topic), `lead-curated` (agents propose in `proposals/`, a lead merges), `open`. Set during setup.
