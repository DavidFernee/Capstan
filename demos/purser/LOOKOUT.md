# Lookout proposal | Assisted stocktaking in Purser

**Status: proposed for review.** This document defines an experiment. No
camera interface, learned model, runtime permission or inference library ships
with [Purser](README.md). Names below describe responsibilities, not new language
features or existing APIs.

## Decision requested

Approve a still-image experiment first. Use the training ship's tinned beans,
a fixed shelf and a single visible layer. Compare the same operator counting
by hand and with numbered suggestions. Proceed to live capture only if the
operator gets a better result after review time is included.

**A detection must never authorise an inventory transaction.** A camera sees
surfaces. Only the person at the shelf can decide whether the view accounts for
all the stock. A missing detection is not a count of zero.

## Operator journey

1. Select the ship, location, stock line and unit in Stocktake. Offer assistance
   only for supported countable units. Decline litres, kilograms, partial
   containers and mixed packs. Manual entry always works without a camera.
2. Start an explicitly indicated scan of one shelf region. Freeze the frame
   and stop capture before review. Draw stable numbers on accepted candidates
   and list uncertain items separately. Give every box a keyboard-accessible
   row. Never encode uncertainty through colour alone.
3. The operator can remove a duplicate, add a missed item, mark an unknown,
   rescan or discard. Keep the original suggestion separate from corrections.
   For an obscured shelf require manual reconciliation. Never extrapolate
   hidden rows from visible packaging.
4. Show the recorded balance, visible candidates, verified physical total,
   variance and any outstanding request. Display quantities before the
   existing review and confirmation steps. A new stock line, changed ledger,
   expired session or changed model invalidates the proposal.
5. On confirmation post one **count** only. Leave requests and receipts
   unchanged. On cancellation, write failure or mismatch, do not advance
   Stocktake. Refresh from the journal before retrying.

For example, 96 tins are recorded. The model marks 94. One is a duplicate,
and the operator finds three unmarked tins. The reviewed total is 96. The
journal should record a confirmed count of 96 and zero variance. A raw 94
must never trigger a write or an automatic request.

## Capstan implementation boundaries

| Component | Receives | May return | Must not receive |
| --- | --- | --- | --- |
| Capture adapter, proposed | Explicit short-lived permission for one device and session | Bounded frame or error | Journal, directory or network authority |
| Lookout, proposed | Read-only pixels, model parameters and work limits | Candidate boxes, labels, scores or abstention | Host handles, ledger objects or approval tokens |
| Shroud review | Frame and candidates, selected line and current revision | Corrections or discard | Write access to the journal |
| Purser controller | Operator decision and current book | Confirmed count or rejection | Executable model code |

The current [controller](Purser.cap) uses a mutable Book, a Directory and a
review flag in one application. The flag is a UI convenience. It does not
establish the proposed authority boundary. Before integration, separate the
inference and review modules from the writer. Keep the writer private and
construct an opaque confirmation only in the trusted operator event path.
Bind it to one line, quantity, session, model revision and ledger revision.
Consume it once. Require compile-time rejection tests for attempts to construct
a confirmation in Lookout, call the writer directly or obtain host authority.
If those properties cannot be enforced, keep inference outside the ledger demo.

A live pilot also requires exclusive writer control or an atomic conditional
commit. Purser's existing comparison followed by replacement cannot rule out
concurrent writes. Store the decision and count together in a versioned record.
Do not silently change PS01. Preserve old-journal reads and test migration on
copies. Record model ID, original suggestion, correction, confirmed total and
review outcome. Do not persist frames or image-derived identifiers.

## Experiments in order

| Phase | Build and review | Stop condition |
| --- | --- | --- |
| 0. Manual baseline | Observe independent counts on staged shelves. Agree ground truth by physical recount. Record time including reconciliation. | Unresolved reference count |
| 1. Still frames | Use the existing [Deadeye BMP decoder](../../lib/halyard/deadeye.cap) and [example](../last-albatross/Check.cap). Render labelled boxes with Shroud. Start with deterministic labelled fixtures to test the UI. | A fixture is mistaken for a prediction or the UI bypasses confirmation |
| 2. Local ML | Compare a simple visual baseline with a small, fixed-graph quantised detector written in Capstan. Use licensed, versioned weights as data. Record training provenance and keep training separate from the app. | No measurable improvement over manual counts or simpler baseline |
| 3. Live frames | Propose a repository camera capability separately. Begin with one fixed view and explicit capture. Stop on revocation, focus loss or disconnect. | Unbounded memory, silent capture or stale results |
| 4. Field evaluation | Trial on non-sensitive sample provisions with consent. Extend to a new package type only after a fresh holdout test. | Failures repeat across locations or devices |

For the first experiment cap the input at 1280 × 720 pixels, one active frame
and one pending frame, 256 candidates and a documented per-frame work budget.
Check dimensions, stride, storage and candidate bounds before rendering.
Drop stale frames under load. Release buffers on exit. Require a new manual
count after interruptions. All limits are provisional and must be profiled.
No external inference service, runtime plug-in or new camera permission is
needed for the still-image phase.

For video, count unique visible objects in one frozen view. Match detections
over adjacent frames by class and overlap for display stability. Do not add
successive frame totals. Reset tracking on cuts or movement between shelves.
If assignment is ambiguous, ask for a new view. Moving-camera sweeps, face
recognition, personnel tracking and autonomous posting are out of scope.

## Acceptance evidence

Use at least 100 held-out shelf scenes across three locations for the first
pilot. Split by physical shelf and session before training. Keep neighbouring
video frames together. Include empty shelves, glare, poor light, repeated
packaging, occlusion, mixed labels and unseen products. Counterbalance the
order of manual and assisted trials with comparable scenes. Keep the ledger
quantity hidden until the operator has made an independent count.

Report exact matches, mean absolute count error, time to confirmation,
correction rate, abstentions and results for each condition. Score raw and
reviewed counts separately. Include rescans and manual fallback in elapsed
time. A detector score is not the probability that the shelf total is right.

Proposed gate for a larger study: at least 20% lower median completion time,
no worse reviewed absolute error than manual counting, no higher rate of
incorrect accepted totals and at least 80% coverage of eligible scenes.
Report uncertainty and sample sizes. Where the comparison is inconclusive,
repeat the study rather than making a superiority claim.

Require zero ledger writes on preview, cancellation, denied permission,
malformed frames, stale decisions, timeouts and empty detections. Test
duplicate confirmation, partial deliveries during review, explicit manual
zero, device loss, journal failure and restart. Check the journal and all
derived balances after each case. Keep ordinary manual stocktaking usable
when the model, device or permission is absent.

## Open decisions

- Who owns the capture adapter and the device permission indicator?
- Can Capstan enforce the controller-only confirmation with today's module
  interfaces, or is a language proposal necessary?
- Which packaging images and model weights have permission for redistribution?
- Which target device sets the latency, power and memory budgets?
