# Knowledge base guide

Write for a colleague who has never seen this project. Short, specific, checkable.

| Folder | What goes there | Template |
|---|---|---|
| `architecture/` | system map, layers, deployment, how repos relate | free |
| `domain/` | glossary, business rules, flows in the words the business uses | `glossary.md` |
| `modules/` | one card per module: purpose, entry points, data, dependants | `module-card.md` |
| `apis/` | one file per API area: routes, shapes, errors, auth | `api.md` |
| `data-model/` | the tables or entities that matter and who uses them | free |
| `adr/` | one decision per file, dated, with the alternatives rejected | `adr.md` |
| `patterns/` | "how we do X here", with a pointer to a real example in the code | `pattern.md` |
| `testing/` | approved acceptance criteria per module | generated |
| `tickets/<KEY>/` | working files of one ticket | generated |
| `rca/`, `onboarding/` | root-cause notes, how to get started | free |

Rules
- Every card has `verified_at` and `commit` in its front matter. `/devrail:kb-check` lists cards whose code changed since.
- A card in `status: draft` is a lead, not a fact. Check the code.
- Never put credentials, real customer data or personal data in the knowledge base.
- Follow `kb.write_policy`.
