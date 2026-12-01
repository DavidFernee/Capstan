# K0 classifier checks

Labelled samples for the 2025 publication-year K0 kernel CVE study (`tools/k0/study.py`, `docs/K0-KERNEL-CVES.md`). Each row
is a CVE published in 2025 (some identifiers were allocated in earlier years) and the class assigned
from its CNA description, using the class names in `tools/k0/classify.py`. The study loader scans every CVE identifier-year directory,
because identifier year and publication year are not equivalent. Run the study only against a complete
CVE List V5 checkout with a clean Git working tree and a complete materialised JSON inventory; sparse checkouts are rejected by comparing tracked and on-disk records. Run from a clean Capstan Git checkout as well. The exact 40-character CVE List and Capstan source commits are recorded in the report and summary JSON. Generated reports explicitly state NOT INDEPENDENTLY VALIDATED / RESEARCH ONLY until blind human relabelling is complete. Incomplete checkouts and malformed Linux-published records are rejected.

- `labels.csv`: 60 CVEs drawn at random for development diagnostics.
- `labels-heldout.csv`: 40 further CVEs drawn at random for a nominal held-out diagnostic.

Both sets were labelled by the same AI assistant that developed the classifier. The labels are not
independent ground truth; their agreement figures are not classifier accuracy or validation evidence.
The study reports them only as internal diagnostics and runs these fixed samples only for the 2025
publication-year population. At least two independent human reviewers must relabel a frozen sample
before the classifier's accuracy or any replacement K0 headline can be asserted.

## Independent relabelling protocol

Before publishing replacement K0 figures:

1. Freeze the classifier source revision and the pinned CVE List commit. Give reviewers only CVE
   identifiers, publication dates, CNA titles and descriptions; hide automatic classes, existing
   review labels and projected outcomes.
2. Have at least two independent human reviewers label the existing held-out sample and a
   reproducibly selected, stratified sample of the previously reviewed population. Include every
   major class where practical and oversample rare classes; record the sampling seed and frame.
3. Record each reviewer's class, CWE, present-day outcome, rationale and uncertainty separately.
   Do not tune classifier rules against this blind sample.
4. Adjudicate disagreements after independent labels are frozen. Report raw agreement, per-class
   confusion matrices, outcome agreement and an appropriate inter-rater statistic for nominal
   labels (for example Cohen's kappa for two reviewers), with sample sizes and confidence intervals.
5. Re-run the study only after adjudication. Publish sensitivity ranges showing how disputed
   labels affect present-day prevention and K1 projections. Keep classifier agreement separate
   from human inter-rater agreement.

If two independent human reviewers or the source evidence are unavailable, mark the study's
validation status UNKNOWN; do not describe the AI-labelled samples as independent ground truth.


## Study implementation regressions

Run `python3 tests/k0/check.py` (also part of `tests/run.sh`) to verify that:
- a CVE assigned in an earlier identifier year but published in the study year is included;
- incomplete year-directory checkouts and malformed Linux-published records fail closed;
- source snapshots without Git provenance, with uncommitted/untracked changes, or with sparse/missing tracked records are rejected;
- K1.10 candidates are labelled proof-eligible projections, never as established proofs without implementation-linked machine-checked evidence;
- memory-safety consequences in the CNA body outrank non-memory causes in the title;
- teardown and data-race phrases match the K0 projection rule without matching ordinary prose;
- use-after-free and double-free remain outside today's kernel capability and project only conditionally on K1.1.

## AI blind relabel of the reviewed 2025 population (not independent human review)

`relabel-ai-2025.csv` holds a second labelling of all 588 CVEs in `tools/k0/data/reviewed-2025.csv`,
made on 1 December 2026 by a Claude session (Worker 5, kernel lane) that had not seen the existing
labels, the automatic classes or the outcomes. It saw only each record's CVE ID, CNA title and the
first 380 characters of its English description, fetched from `CVEProject/cvelistV5` `main` on that
date (not the pinned commit), and chose one class from the study's vocabulary per CVE. The labels
were frozen before comparison. It is a consistency check, not the two-human relabel step 2 above
requires, and it is not used by the study.

Against the existing review labels:

| Measure | Result |
|---|---|
| Same class | 392 of 588 (66.7%), Cohen's kappa 0.60 |
| Same class, excluding the 82 CVEs the relabel classed as "assertion or warning reached" | 392 of 506 (77.5%) |
| Same present-day outcome (class mapped to its modal outcome in the 2025 data) | 425 of 588 (72.3%) |

The largest disagreement is method, not judgement: the relabel classed 82 CVEs by their symptom
(a WARN or BUG reached), where the review classed 64 of them as logic errors and 9 as insufficient
validation. Other recurring differences: resource leak versus logic error (11), hardware fault
versus logic error (9), insufficient validation versus logic error (8). The headline shares are
close on prevented-at-compile-time (16.0% relabel, 16.2% review) and stopped-at-run-time (5.6%,
6.0%). Step 4 of the protocol (adjudication) applies to these disagreements as to any reviewer's.
