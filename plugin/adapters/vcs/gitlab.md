# GitLab

Needs the `glab` CLI, logged in. Self-hosted: set `GITLAB_HOST`.

- Push: `git push -u origin <branch>`.
- Open a merge request: `glab mr create --source-branch <branch> --target-branch <base> --title "<title>" --description "$(cat handoff.md)" --yes`.
- CI status: `glab ci status --branch <branch>`.
- Review comments: `glab mr view <n> --comments`.
