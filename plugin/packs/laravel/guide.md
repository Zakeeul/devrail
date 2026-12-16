# Laravel pack guide

- Follow the layering the project already uses (controller, request, service, repository, resource). Look at the nearest existing feature and copy its shape.
- Validation lives in Form Requests. Controllers stay thin. Authorization through policies or gates, never inline role checks.
- Database changes are migrations only, reversible when the project does that, never edited after they have shipped. Check who else reads a table before changing it.
- Eloquent: eager-load relations used in lists, avoid N+1, use `chunkById` for large jobs, transactions around multi-write operations.
- Money and quantities use integer minor units or decimal casts, never floats.
- Queued jobs are idempotent. Mail, notifications and events are faked in tests.
- Tests: Pest or PHPUnit as the project does; feature tests hit routes; wrap in transactions or use the project's refresh strategy.
- Check the PHP version of each repo before using newer syntax (enums, readonly, match, named arguments, nullsafe).
