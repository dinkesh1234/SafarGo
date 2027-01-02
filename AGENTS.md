# SafarGo — Permanent Agent & Development Workflow Rules

These rules apply to **every** future development task in this repository (`https://github.com/dinkesh1234/SafarGo.git`).

## 1. Repository Identity & Protected Paths

- **Remote:** `origin` → `https://github.com/dinkesh1234/SafarGo.git`
- **Active Development Branch:** `dinkesh`
- **Protected Integration Branch:** `main` (never start new development directly on `main`)
- **Team Branches:** Do not overwrite, force-push, or delete active team branches (e.g., `samruddhi`, `develop`).
- **Frozen / Restricted Paths:** Do **not** modify `AI/` or `AI Data/` (dataset freeze `v3.0.0`), do **not** restore the discontinued website, and do **not** deploy services or activate billing without explicit authorization.

## 2. Mandatory Pre-Task Checklist (Before Any Code Changes)

1. Verify repository identity: `git remote -v` matches `https://github.com/dinkesh1234/SafarGo.git`.
2. Check current branch: `git branch -vv`.
3. Check uncommitted changes: `git status -s` (staged, unstaged, untracked).
4. Fetch latest remote state: `git fetch --all --prune`.
5. Preserve all existing local work (never use `git reset --hard`, `git clean`, blind `git checkout`, or `git push --force`).
6. Switch safely to `dinkesh`: `git checkout dinkesh`.
7. Synchronize with `origin/dinkesh` and `origin/main` (prefer `--ff-only`; if diverged, inspect both histories and preserve all legitimate team contributions).
8. Verify that the latest features are present before starting edits.
9. **Only then** begin development.

## 3. Mandatory Post-Task Checklist (After Development)

1. Review all changes (`git diff`, `git status -s`).
2. Run complete relevant verification suites:
   - **Backend (`Database/functions`):** `npm run lint`, `npm run build`, `npx vitest run --exclude test/firestoreRules.emulator.test.ts`
   - **Firestore Rules (`Database`):** `npx firebase-tools emulators:exec --only firestore --project demo-safargo "npm --prefix functions run test:rules"`
   - **Android (`Travel app`):** `.\gradlew.bat lint testDebugUnitTest assembleDebug --no-daemon` (using JDK 17 if system `JAVA_HOME` is invalid)
3. Commit validated changes on `dinkesh` with a clear, descriptive commit message.
4. Push `dinkesh`: `git push origin dinkesh`.
5. Integrate into `main` **only** when authorized and validated, using a safe reviewed merge (no force push).
6. Verify local and remote commit hashes match for `dinkesh` (and `main` if updated).
7. Return to `dinkesh` and confirm a clean working tree (`git status -s`).

## 4. Prohibited Git Actions

- Never start new development directly on `main`.
- Never run `git push --force` / `--force-with-lease` on `main`, `dinkesh`, or team branches.
- Never discard local work with `git reset --hard`, `git clean -fd`, or blind `git checkout -- .`.
- Never replace newer implementations with outdated branch versions.
