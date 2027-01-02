# SafarGo Git Workflow

**Project:** SafarGo — *Your journey. Your way.*  
**Module:** SafarGo (Project-wide)  
**Version:** 1.0 (verified against live repository)  
**Date:** 2027-01-02  
**Owner / final decision-maker:** Project Lead

> **Evidence basis:** Verified directly against `https://github.com/dinkesh1234/SafarGo.git` and local branch state. Permanent agent workflow rules are also mirrored in repository root [AGENTS.md](../AGENTS.md).

## Document purpose
Permanent Git workflow and branch safety rules for SafarGo development.

## Branching
Status: IMPLEMENTED
- `main`: Protected integration branch. Never start new development directly on `main`.
- `dinkesh`: Active primary development branch for Dinkesh's changes.
- `samruddhi` / `develop`: Team / staging branches — never overwrite, force-push, or delete without coordination.
- Sync strategy: Fetch `origin` before every task, switch to `dinkesh`, integrate `origin/dinkesh` and `origin/main` using `--ff-only` whenever possible. If diverged, inspect both histories and preserve all legitimate team contributions.

## Commit messages
Status: IMPLEMENTED
- Use clear, scoped, descriptive commit messages summarizing what changed and why.
- Never commit unverified edits, build artifacts, secrets, or unintended modifications to frozen `AI/` or `AI Data/` paths.

## Code review & verification
Status: IMPLEMENTED
- Before every task: check remote identity, current branch, working tree status, fetch `origin`, preserve local work, switch to `dinkesh`, sync with `origin/dinkesh` and `origin/main`, and verify latest features.
- After every task: review diffs, run relevant Backend (`lint`, `build`, `vitest`), Firestore emulator rules tests, and Android (`lint`, `testDebugUnitTest`, `assembleDebug`) checks.
- Integrate into `main` only when authorized and fully validated, then return to `dinkesh` with a clean working tree.

## No force-push to protected branches
Status: IMPLEMENTED
- Never use `git push --force`, `git reset --hard`, `git clean`, or blind checkout to discard work.
- All updates to `main`, `dinkesh`, and team branches must preserve full commit history and legitimate contributions.

