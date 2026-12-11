# Repository working rules

- When creating a new CrystEngKit tool, follow `tools/NEW_TOOL_TEMPLATE.md`.

- Treat all pre-existing files and directories under `tmp/` as user-owned.
- Put all Codex-generated temporary files, disposable probes, test outputs,
  and build artifacts under `C:\UT\CodexScratch`. Keep scratch files out of
  OneDrive, including the repository's `tmp/` directory. If the local scratch
  directory requires filesystem approval, request it before writing.
- Never clean or remove content outside the local Codex scratch directory unless the user
  explicitly identifies the exact target.
