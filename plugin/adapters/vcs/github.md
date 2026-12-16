# GitHub

Needs the `gh` CLI, logged in.

- Push: `git push -u origin <branch>`.
- Open a pull request: `gh pr create --base <base> --head <branch> --title "<title>" --body-file <handoff.md>`; add `--draft` if the developer asks.
- CI status: `gh pr checks <branch>`; failed runs: `gh run view <id> --log-failed`.
- Review comments: `gh pr view <n> --comments`.
