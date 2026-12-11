# Language assurance audit — evidence freshness and promotion

**Reviewed revision** `9574493a3a7d7d42984ba755e8075f06701ec026` on 11 December 2026. Codex reviewed the validator from its path checks through its CLI exit status, the claim schema, the assurance policy and the freshness unit tests. This is a source audit of the evidence gate. The pinned manifest lists two claims, MEM-001 and CFT-001, both proposed. The findings below do not establish that either claim was promoted incorrectly.

## 1. A read error can leave a boundary digest unchecked

The CLI checks that each listed artifact resolves to a regular file. It then hashes the file in a separate operation. If opening or reading that file raises an OS error, the digest checker continues without returning a diagnostic. A regular-file check can succeed even when the subsequent read fails. If all other checks succeed, the validator can report success without comparing that digest. [Digest checker](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/scripts/assurance-validate.py#L102-L117) · [CLI checks](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/scripts/assurance-validate.py#L264-L280)

**Closure criterion.** Treat a failed digest read as a validation error naming the affected path. Add a test that makes an existing regular file raise a read error during hashing and asserts a nonzero CLI exit. Retain the successful unchanged-file case.

## 2. Claim freshness can miss changes behind an internal symlink

For claim coverage and evidence artifacts, the CLI resolves paths for containment and existence. The history check then compares the original literal Git paths. For a tracked symlink, Git stores the link destination as text. If only the destination file changes, the link entry stays the same. A claim that lists only that link can therefore retain a fresh result after the reviewed content changes. Boundary-register digests use a separate content check. [History comparison](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/scripts/assurance-validate.py#L164-L174) · [Claim and evidence paths](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/scripts/assurance-validate.py#L304-L355)

**Closure criterion.** Require symlink-free tracked paths for claim freshness, or establish the identity of both link and destination across the compared revisions. Exercise covered paths and evidence artifacts, including paths beneath a symlinked directory. An unchanged ordinary tracked file should remain fresh.

## 3. A GitHub URL alone satisfies the reference-shape check

The policy calls for an immutable verification reference. The schema requires a URI, and the validator checks its GitHub prefix. Neither check identifies a run, review or immutable artifact. A repository landing page therefore meets the URL condition even though it identifies no particular verification event. The separate commit-equality check is valuable, but cannot establish which event the URL refers to. [Policy §3–4](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/docs/assurance/ASSURANCE-CASE.md) · [Claim schema](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/docs/assurance/assurance.schema.json) · [Verification checks](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/scripts/assurance-validate.py#L356-L366)

**Closure criterion.** Specify the accepted immutable reference forms for each evidence kind. Test acceptance of a specific supported run or review and rejection of a repository homepage or mutable branch page. Record separately who verified the event, its outcome and its association with the claimed revision.

## Verification and scope

Ran the existing [freshness unit suite](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/tests/unit/assurance_freshness.py) with the pinned validator and claim schema in an isolated workspace. All 26 tests passed. The suite covers ordinary tracked-file changes, unrelated changes, ancestry and path containment. The three findings above follow from source inspection. The proposed regression cases and the full repository CI suite were not run in this audit. Compiler semantics, runtime behavior and proof correspondence remain outside this pass.
