- Seachest has a policy manifest, `docs/seachest/policy/manifest.json`: the release's
  standards and revisions, its 17 algorithms with implementation files, self-tests,
  strengths and the algorithms each uses, its services with their algorithms, key purposes
  and refusal bounds, the hybrid compositions, the approved-indicator conditions and retired
  algorithms. `tests/seachest/policy/check.py` derives what it can from `lib/seachest/`
  and requires the manifest to agree: each service's self-tests from what its functions
  demand, the files it reaches, each bound as a comparison the code makes, strengths from
  SP 800-57 and the key lengths, key purposes from the key types, the hybrids from
  `seachest_sig_casts`/`seachest_kem_casts`, and the CAVP registration within the bounds.
  The file must be in canonical form, so its SHA-256 is its identity. Fifty-two broken
  manifests must each be refused for their reason; the fixed tables and the completeness and hash rules catch edits to the manifest alone.
