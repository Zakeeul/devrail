# Test runner adapters

Each pack's `pack.json` names its unit test command. End-to-end tests use Playwright from the folder in `tests.dir`. To support another runner, add the command to a pack's `commands.unit` and make sure it writes JUnit XML so results can be read the same way.
