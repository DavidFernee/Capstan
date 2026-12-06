- Assurance (#871, first increment): one production native artifact pinned with its evidence
  record. `verification/artifacts/a871/` holds an integer-only, call-free function with a checked
  addition and a conditional return, and `EVIDENCE.json` records the compiler revision, the
  source, compiler, runtime and artifact digests, the exact build command, the covered bytes of
  `f`, and each byte the end-to-end model leaves open with what it must resolve to (two rel32
  targets, four data addresses, two immediates). `tools/artifact_evidence.py` rebuilds the
  artifact, checks every recorded fact and the model's agreement with the covered bytes, and
  shows it refuses a changed byte and a stale record. Evidence inputs for the in-logic
  correspondence, not a theorem.
