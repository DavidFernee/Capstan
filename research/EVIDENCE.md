# Initial claim-to-evidence register
All rows are leads from repository documentation, not fresh experimental verification. Freeze exact commits and rerun before publication.

| ID | Candidate claim | Existing lead | Limitation / next evidence |
|---|---|---|---|
| E01 | C-free x86-64 Linux native fixpoint | docs/NATIVE-BACKEND.md; N4 | Reproduce binary hashes from pinned build; distinguish default C path |
| E02 | Native differential conformance | docs/STATUS.md; N6 | Freeze corpus; report platform and unsupported cases |
| E03 | Model compiler HOL correctness for scalar fragment | docs/architecture/E2E-SLICE.md; lib/hol | Kernel trusted; no production compiler theorem; replay and premises |
| E04 | Selected CWE checks and safe stops | docs/CWE-COVERAGE.md; docs/CWE-CATALOGUE.md | Diagnostic is not exclusion theorem; audit mapping |
| E05 | CVE classification study | docs/K0-KERNEL-CVES.md | AI relabel is not two-human review; collect independent labels |
| E06 | Seachest service constraints and integrity | docs/seachest/ | Resolve audit stack; fresh entropy assessment; no FIPS validation claim |
| E07 | Classification-directed controls | PR #832 | Draft only; implementation and proof required |

For each subsequent record: claim ID, exact statement, scope, proof/test/analysis type, source commit, artefact digest, reproduction command, outcome, reviewer identity/type, date, limitations, disposition. Use an explicit pending state when evidence is absent.
