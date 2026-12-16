# Angular pack guide

- Match the project's Angular style: standalone components or NgModules, signals or RxJS, whichever the surrounding code uses. Do not mix in a new style.
- Smart components fetch and hold state; presentational components take inputs and emit outputs. Keep templates free of logic beyond simple conditions.
- Unsubscribe or use `takeUntilDestroyed` / the async pipe. No manual subscribe inside subscribe.
- Forms: typed reactive forms; validation messages come from the translation files, not hard-coded text.
- All user-visible text goes through the project's i18n mechanism; check right-to-left layout if the product supports it.
- HTTP calls only in services; one service per API area; map responses to typed models.
- Accessibility: labels on controls, keyboard operation, focus handling in dialogs, no colour-only status.
- Tests: the project's runner (Karma, Jest or Vitest) for the touched component or service only.
