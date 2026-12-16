# Contributing

Thanks for helping. The aim is a workflow that fits any project, so changes should not assume a language, tracker or host.

- Core (`plugin/skills`, `plugin/agents`, `plugin/hooks`, `plugin/scripts`) names no framework, tracker or company. Put stack knowledge in a pack, tracker or host knowledge in an adapter.
- No defaults for project choices. A missing setting is reported as PLEASE SET; the setup wizard asks for it.
- The guard's core checks can be added to by a project but never removed.
- Python code is standard library only and must run on Python 3.8.
- Add or update a test in `tests/` for any change to `devrail.py`, the guard, the secret scan or the code map.
- Run before opening a pull request: `python3 -m unittest discover -s tests -v` and `python3 tools/check_names.py`.
- Keep skills short. Every line is loaded into someone's context.

New pack: see `docs/writing-a-pack.md`. New tracker or host: copy an adapter file and follow the contract in the folder's README.
