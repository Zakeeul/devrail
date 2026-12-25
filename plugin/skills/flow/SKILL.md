---
name: flow
description: Orchestrates a ticket from intake to a reviewed local commit and handoff, with any tracker or none. Use for /devrail:start, /devrail:task and /devrail:resume.
---
# Orchestrator

Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/devrail.py check` first. If it exits non-zero, show the developer the list it prints (each line says PLEASE SET), tell them to run `/devrail:setup`, and stop. Never guess a missing setting.

Packs are looked up in `.devrail/packs/<name>/` first, then `${CLAUDE_PLUGIN_ROOT}/packs/<name>/`.
Read the project's rules once: `.devrail/rules/*.md`, `.devrail/architecture.md`, `.devrail/guides/*.md` and the pack guides of the repos involved (`${CLAUDE_PLUGIN_ROOT}/packs/<pack>/guide.md` in the plugin). They are binding.

## Input
`KEY [--quick | --full] [--tests] [--input "text" | --input-file PATH]`
- `KEY` is a tracker key. With tracker `manual`, or in `/devrail:task`, the developer gives free text or a ticket file; write it to `ticket.md` using `${CLAUDE_PLUGIN_ROOT}/templates/ticket.md`.
- `A-1,A-2` (comma) is one bundle on one branch named after the first key. Space-separated keys are independent runs, one after another.
- `--quick` is the short path for small, clear work: intake, analyze, short auto-approved spec, implement, verify. Drop back to the full flow if analyze finds high risk, a large change, a question for product, or an unclear request.
- `--full` forces the strict verify tier. `--tests` adds generated tests before verify. `--input` is the developer's own instructions and outranks the ticket text.

## State
`<kb.path>/tickets/<KEY>/state.json`: `{keys, stage, risk, size, base_branch, branch, base_sha, verified_sha, iteration, open_questions, started, updated}` plus the stage files. Update it after every stage; resume from `stage`.
Stages: intake, analyze, clarify, waiting-product, design, spec, awaiting-approval, implement, verify, review, handoff, learn, done.

## Stages
0. **kb pull**: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/kb_sync.py pull` (does nothing for an in-repo knowledge base). Exit 12 (remote unreachable): tell the developer and ask whether to continue with the local copy. Exit 10: stop.
1. **intake** (skill `intake`): load the ticket through the tracker adapter (`${CLAUDE_PLUGIN_ROOT}/adapters/tracker/<tracker.type>.md`).
2. **base branch**: `devrail.py base-branch [--field VALUE] [--type T] [--label L]`. Exit 3 prints NEEDS INPUT: ask the developer which branch, then record it. Never assume a base branch. Then check that `origin/<base>` exists and the working tree is clean. If not, stop and say so.
3. **code map**: if `index.provider` is not `none`, `devrail_index.py build --ref origin/<base>`.
4. **analyze** (skill `analyze`, agent `analyst` with 2-3 `explorer` agents in parallel).
5. **clarify** (skill `clarify`): questions with suggested answers. Unanswered product questions go to the tracker (`hold`) and the flow stops at `waiting-product`; with manual or local mode they are asked in chat and unanswered ones become written assumptions.
6. **design** (skill `design`, 2-3 `architect` agents) only when risk is high or size is large and not `--quick`.
7. **spec** (skill `spec`): stop until the developer approves `spec.md`.
8. **implement** (skill `implement`, agent `implementer`): branch from the base with `devrail.py branch-name --key KEY`, test first, one commit per touched repo, message checked with `devrail.py commit-check`.
9. **tests** (only with `--tests`): skill `testgen`, ticket mode, agent `tester`.
10. **verify** (skill `verify`, agent `verifier` in a fresh context given only spec, branch and contract). Loop with implement: strict tier at most 4 rounds, light tier at most 2; stop early when the same failure repeats twice.
11. **review** (skill `review`): three `advisor` lenses in parallel; the developer decides per group: fix now, defer, accept. Fix now runs implement and verify again within the same round limit; a failure the developer will not take on is reverted to `verified_sha` (by the developer; the guard blocks the reset for agents) and deferred. Review is not repeated.
12. **handoff** (skill `handoff`): behaviour comes from `vcs.handoff`.
13. **learn** (skill `learn`), then `kb_sync.py push "chore(kb): <KEY> <stage> - <one line>"`. Run the same push at every point where the flow stops (waiting-product, awaiting-approval, failed verify, cancelled, error). Exit 10, 11 or 12: show the message and stop; never force-push.

## Rules that hold in every stage
- Stop at every point where a setting is missing, a command is blocked by the guard, or a test run needs the developer. Say what happened and what they can do. Do not work around the guard.
- Never merge, never push to a protected branch, never push or open a PR without the developer confirming that exact action.
- Think before coding: list assumptions; if a request has more than one reasonable reading, list them with a recommendation.
- Simplicity: the smallest change that meets the acceptance criteria. Every changed line traces to a criterion or spec task.
- Each task has a check that proves it. A bug fix starts with a test that fails before the fix.
- Money, permissions, security and data-loss decisions are never guessed: ask.

## Delegation
Give each sub-agent only the files it needs. Sub-agents cannot write reports: write the text they return to the stage file yourself. Never let the implementer and the verifier share reasoning.
