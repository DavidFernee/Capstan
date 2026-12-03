- Seachest has a policy manifest, `docs/seachest/policy/manifest.json`: the release's
  standards and revisions, algorithms with their implementation files and self-tests,
  services with their algorithms, key purposes and parameter bounds, hybrid compositions,
  the approved-indicator conditions and retired algorithms. `tests/seachest/policy/check.py`
  admits it only with a closed schema and in agreement with the module: every public
  `api.cap` function in exactly one service, every bound equal to the `api.cap` constant it
  names, every `lib/seachest/` file claimed, and every CAVP registration entry owned by one
  algorithm and within the policy's bounds. Fifteen deliberately broken manifests must be
  refused. The manifest's identity is the SHA-256 of its canonical form.
