# .NET pack guide

- Follow the solution's existing layering (for example endpoints or controllers, application services or handlers, domain, infrastructure). Read the nearest existing feature and copy its shape.
- Dependency injection through constructors; register new services where the project registers the others. No service locator.
- Async all the way: no `.Result` or `.Wait()`; pass `CancellationToken` through; no `async void` except event handlers.
- Nullable reference types are respected; do not silence warnings to make a build pass.
- Entity Framework: schema changes are migrations in the project that owns them; use `AsNoTracking` for reads; no queries in loops; project to DTOs on list endpoints; wrap multi-write operations in a transaction.
- Validation at the boundary (FluentValidation or data annotations, as the project does); return the project's problem-details or error shape.
- Authorization through policies or attributes on every endpoint, never skipped for "internal" routes.
- Logging with structured templates; never log secrets or personal data.
- Tests: xUnit (or the project's runner); unit tests for logic, integration tests for endpoints with the project's test host; use fake data only.
