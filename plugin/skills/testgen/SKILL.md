---
name: testgen
description: Generate and run tests: module mode (/devrail:test), ticket mode (--tests), and qa-init.
---
# Test generation

Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/devrail.py check` first. If it exits non-zero, show the developer the list it prints (each line says PLEASE SET), tell them to run `/devrail:setup`, and stop. Never guess a missing setting.

## Module mode: two phases with a hard gate
1. **Discover** (read-only): find the module's routes, handlers, models and screens with the code map, then explore the running app with the Playwright MCP without changing data. Write `<kb.path>/testing/<repo>-<module>.md` with `## Acceptance criteria (DRAFT)`: each criterion `<MODULE>-AC-nn`, Given/When/Then, layer (`unit`, `api`, `ui`), category (functional, validation, security, performance, contract).
2. **Gate**: show the criteria and ask: approve, amend or cancel. Repeat on amend. Nothing is written to test folders before approval. On approval change the heading to `APPROVED <date>`.
3. **Build**: tests only, never production code. One or more tests per approved criterion, the criterion ID in the test title. If a needed case is missing from the criteria, stop and ask for an amendment.
4. **Run**: use the pack's test command for unit tests and `npx playwright test --project=<repo>-<layer>` in `tests.dir` for e2e. Check any environment guard your project defines first.
5. If a run fails for a reason that is not an obvious mistake in the test you just wrote, or leaves data behind, stop and tell the developer what failed, where the report is and what they can do. Do not delete data or retry in a loop.

## API baseline for every endpoint under test
A check that does not apply is listed with the reason, never dropped silently.
- Authentication: no, invalid or expired token gives 401 or 403 and no data.
- Authorization: a user without the permission gets 403; another tenant's or another user's record is refused; state restrictions are enforced.
- Validation with the UI bypassed: required, type, length, range, enum, duplicate, malformed body; the app's error shape and status.
- Security: injection payloads stored or rejected safely, mass assignment ignored, no sensitive fields or stack traces in responses.
- Performance, light and single request: list and detail under a budget set in `.devrail/local.json` as `tests.api_budget_ms`, pagination cap respected. Never load tests.
- Contract: status codes and shapes match the API file in the knowledge base or the OpenAPI document.

## Ticket mode
Same as module mode with the spec's acceptance criteria as the approved list (already approved). Unit tests join the implementation commit; e2e files are left uncommitted for the developer.

## qa-init
Read `repos`, `tests.dir`. Copy `${CLAUDE_PLUGIN_ROOT}/templates/qa/` into `tests.dir`, then generate `playwright.config.ts` with one project per repo and layer, fill `.env.example` from the questions the developer answers (base URLs, login strategy: form, token, storage-state or none; test-data strategy: name prefix with cleanup, transaction, or none). Credentials go only in a git-ignored `.env`. Agents may read the test `.env` for values but never print or copy them.

## Test data
Anything created outside a transaction carries the prefix `AUTO-<KEY>-` and is removed by a cleanup that exists before the first test that needs it.
