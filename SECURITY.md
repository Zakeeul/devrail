# Security

Report a vulnerability privately through the repository's security advisory page ("Report a vulnerability") rather than a public issue. Include what you found, how to reproduce it and the version.

The plugin runs commands through a guard hook and reads project files. The guard is a safety net against mistakes, not a sandbox: do not rely on it to contain untrusted code.
