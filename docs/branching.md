# Branching strategies

The base branch is not assumed. `branching.strategy` says how it is found; `branching.feature_template` names the working branch.

| Strategy | Base branch comes from | Settings asked |
|---|---|---|
| `fixed` | one branch you name | `branching.base` |
| `trunk` | the trunk, with short-lived branches | `branching.base` |
| `ticket-field` | a ticket field turned into a branch name | `branching.field`, `branching.base_template` |
| `gitflow` | `develop`, or the main branch for hotfixes | `branching.develop`, `branching.main` |
| `release-branch` | the newest remote branch matching a pattern | `branching.release_pattern` |
| `ask` | the developer, every time | none |

## Ticket field (fix version, milestone, label)

Teams that target a release branch from a ticket field use `ticket-field`.
Example: field `fixVersions`, template `release/{value}`; a ticket with fix version `2.4` branches from `release/2.4`.
If the ticket has no value, or several, the flow stops and asks the developer. It also stops if `origin/<base>` does not exist.

## Release branch

`release-branch` lists remote branches matching the pattern (for example `release/*`) and takes the highest by natural version order, so `release/1.10` beats `release/1.9`.

## Gitflow

Tickets of type `hotfix`, or labelled `hotfix`, branch from the main branch; all others from develop.

## Working branch and commits

- `branching.feature_template` must contain `{key}`; `{slug}` is the ticket title in lower case with dashes. Example: `feature/{key}`, `{key}-{slug}`.
- `commit.format`: `conventional` (`feat(scope): summary`), `template` (for example `{type}({module}): {summary} [{key}]`), or `free`.
- One commit per touched repository for the whole piece of work. Fix-loop changes are folded into it while it is unpushed.

## Protected branches

The guard always protects `main`, `master`, `develop` and `release/*`. Add more in `.devrail/guard.json`:

```json
{ "protected_branches": ["live", "hotfix/*"] }
```

## Check it

```
python3 plugin/scripts/devrail.py base-branch --field 2.4
python3 plugin/scripts/devrail.py branch-name --key PROJ-12 --slug "Fix the thing"
python3 plugin/scripts/devrail.py commit-check "feat(api): add export"
```
