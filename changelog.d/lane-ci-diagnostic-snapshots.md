- Every reject and diagnostics test now has a `.err` file holding the compiler's complete output for it,
  and `tests/run.sh` and the compiler-mutation oracles compare against it. Before, only the `// expect:` message
  was checked, so a change that added, dropped or reworded any other message passed unnoticed.
  `python3 -I tests/snapshots.py write` regenerates the files (`docs/TESTING.md`, "Adding a test").
