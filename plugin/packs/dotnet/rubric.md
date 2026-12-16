# .NET rubric (added to verify)

- Every new endpoint declares authorization and validates its input.
- Every change to an entity that adds a column has a migration in the owning project.
- No sync-over-async, no `async void`, no `DbContext` shared across threads.
- No query inside a loop on a list path; reads that do not update use `AsNoTracking`.
- The touched project builds without new warnings.
