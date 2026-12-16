# Laravel rubric (added to verify)

- Every new route has authorization and a Form Request.
- Every model change that adds a column has a migration (and a rollback if the project uses `down`).
- No query inside a loop on a list endpoint; relations are eager-loaded.
- No raw SQL built from request input; no `$guarded = []` on a model that takes request data.
- Syntax of every changed `.php` file passes `php -l`.
