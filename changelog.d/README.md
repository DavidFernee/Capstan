# Changelog fragments

Each pull request adds its changelog entry as its own file here, so pull requests never conflict
over `CHANGELOG.md`. Name the file after your branch, for example `lane-ci-conflict-free.md` for
`lane/ci/conflict-free`; `python3 -I scripts/changelog.py name <branch>` prints the name.

A fragment holds one or more entries. Each entry starts with `- `, and its continuation lines are
indented by two spaces. A fragment has no headings and no blank lines.

At release, `python3 -I scripts/changelog.py assemble <version>` moves every fragment into a new
`## <version>` section of `CHANGELOG.md` and deletes the fragments. `scripts/release-check.sh` then
requires that no fragments remain. `tests/run.sh` checks the fragments on every run.
