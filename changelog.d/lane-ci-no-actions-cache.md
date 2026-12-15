- CI no longer uses the GitHub Actions cache anywhere. `leanprover/lean-action` (in `formal.yml` and
  `native-memory-lifecycle.yml`) defaulted to caching `.lake` in `main`'s cache scope, and
  CodeQL's TRAP and dependency caching had automatic defaults. Both are now turned off, because
  the merge train's prepare job runs approved code that has not landed yet and could poison a
  shared cache.
- `tests/supply/workflows.py` enforces this: no `actions/cache`, no caching turned on in a setup
  action, opt-out inputs set on every action known to cache by default, and every other action
  must be on a reviewed list of actions that don't cache.
