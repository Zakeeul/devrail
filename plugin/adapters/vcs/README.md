# Git host adapters

Used only by the handoff stage and by `/devrail:status`. The host is `vcs.type`; what happens at the end is `vcs.handoff`.

| `vcs.handoff` | Behaviour |
|---|---|
| `local` | commits stay local; the handoff text goes to the ticket or to `handoff.md` |
| `push` | after the developer confirms, push the working branch |
| `pr` | after the developer confirms the push and confirms again, open a pull or merge request |

The tool never merges, never pushes to a protected branch and never force-pushes; the guard hook enforces this too. Tokens come from the CLI's own login or from environment variables, never from files in the repository.
