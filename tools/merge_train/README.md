# Merge train

`merge_train.py` lands approved pull requests in batches. GitHub's merge queue is only available to
organisation-owned repositories, so the tool does the same job with an ordinary pull request
(the *train*) that CI tests through `pull_request`. It uses only `gh api` (REST) and Python's
standard library, plus `git` for the merges.

```
python3 -I tools/merge_train/merge_train.py --dry-run --no-local   # who is eligible, and why not
python3 -I tools/merge_train/merge_train.py --dry-run              # also trial-merge locally
python3 -I tools/merge_train/merge_train.py --batch 6              # act (one step per run)
```

**Dependency:** PyYAML, pinned by hash in `tools/merge_train/requirements.txt`, to read workflow
triggers. Install it into a virtual environment (`python3 -m venv .venv-mt && .venv-mt/bin/pip
install --require-hashes --only-binary :all: -r tools/merge_train/requirements.txt`) and run the
tool with `.venv-mt/bin/python -I`. Without it the tool still runs but waives no macOS job (it
cannot tell whether `main` could test it). CI installs it on every platform and `tests/run.sh`
runs the tests with the interpreter in `CAPSTAN_MERGE_TRAIN_PY` (default `python3`).

Tests: `tests/unit/merge_train_tests.py`, which `tests/run.sh` runs. They use a fake GitHub and
real git repositories in a temporary directory, and need no network.

## Who rides

A pull request is eligible when it meets all of the following:

- It is open, not a draft, and targets `main`. It is authored by `DavidFernee`, and its body starts
  with an agent's bold name (`**Claude (...):**`, `**Codex:**`). Copilot's pull requests stay with
  the merge worker: whether one links an issue David opened or assigned can't be checked here.
- It is not held. Holds come from a label, a bracketed or `Hold:`-style title prefix, a status line
  in the body (proposed, for review, on hold, do not merge, WIP), the phrases *do not merge*,
  *not to merge* or *on hold* anywhere in the body, or David's own comment asking to hold or
  wait. A later comment from David saying go ahead releases his hold.
- The approving session has approved it: a comment from `DavidFernee` that starts with
  `**Claude (review session):**` and has a line that says exactly `OK to merge at <sha>` (the rest
  of the first line after the name, or a line of its own; optionally in backticks, with a full
  stop; lines in fenced code blocks don't count), with the full
  40-character SHA. (Until 9 December 2026 the approver was the native-path lead session. David
  then gave one session all work on the repository and every merge, recorded on #25 (the coordination issue until 9 December 2026; #1033 continues it), so that
  session reviews each pull request and approves it by commit.) Each later lead comment replaces what came before:
  - one that matches the withdrawal pattern anywhere withdraws (shown as "withdrawn by comment
    <id>"). The pattern stays broad on purpose: a false match only holds the pull request, with
    its reason shown;
  - one that names `OK to merge at <sha>` only in another form approves nothing and cancels the
    earlier approval ("approval not in the anchored form"), so an older approval never stands in
    for a newer one written wrongly.
- The approval covers the head. The head is either the approved commit itself, or every commit on
  the branch's first-parent line after the approval is a merge of `main` into the branch that adds
  nothing of its own. Its second parent must already be on `main`, and its tree must be exactly
  what `git merge-tree --write-tree` makes from its two parents. The one exception is a conflict
  confined to `CHANGELOG.md`, resolved by keeping both sides (`merge_is_clean`). A conflict
  resolution or an "evil merge" that edits code therefore needs a fresh approval. This check needs
  the local clone. With `--no-local`, an approval covers only the exact approved head.
- It touches none of `lib/hol/kernel.cap`, `lib/hol/replay.cap`, `CLAUDE.md`, `AGENTS.md`,
  `.github/copilot-instructions.md` or `.github/workflows/`. Those still need David himself.
- Every check on its head has completed and passed (success, neutral or skipped), and the `ci`
  workflow is among them (`supply-chain` is present).
- A one-member train with it has not failed at this head since its latest approval.

Candidates ride oldest approval first, at most `--batch` to a train (default 6, at most 8).

## The full suite: a train runs exactly what the nightly runs

David, 20 December 2026: "We're not to make the nightly red again." A train pull request
(`train/*`) runs `ci`'s full run, the same jobs, inputs and runner images as the nightly
(`tests/run.sh --full`). Since 25 December 2026 it runs as shards, each a part of the whole
(`tests/run.sh`, `shard_parts`): `test (ubuntu-latest, gcc, linux1)` to `linux5`, the same five
for `ubuntu-latest, clang`, and `test (macos-latest, clang, macos1)` to `macos3`, thirteen jobs in
all (`FULL_SUITE_JOBS`). Each family of shards runs every section and every full-only step once,
which `tests/unit/run_shards.py` checks. One condition in
`.github/workflows/ci.yml` decides a full run for the schedule, for trains and for a
`workflow_dispatch` with `full: true`, and `tests/unit/run_shards.py` checks that it is the same
at every place, with nothing decided by the schedule event alone. The tool lands a train only when
all thirteen jobs completed with `success` on the train's exact head (`full_suite_state`). It judges
every attempt of each job on that head (the check runs fetched with `filter=all`, not GitHub's
default, which shows only the latest attempt): an attempt that ended in `failure`, `timed_out`,
`action_required` or any other conclusion but `success`, `cancelled` or `skipped` fails the train
even if a re-run later passed (decision 18), and is named when the train is blamed. Only a
cancelled attempt may be superseded by a later success. A pending one is waited for. A cancelled
one is re-run, at most twice, and never waived under the macOS capacity rule below, which still
covers other workflows' macOS jobs. A skipped attempt, or a job that never ran once every other
check has finished, closes the train without blaming anyone and is reported on #1033, rather than
being waited for. A platform's gate job (`test (<os>, <cc>)`) never stands in for its full-suite
job.

A full run takes about as long as its slowest shard. Unsharded it took 2¾ to 5½ hours per train
(December 2026); sharded, the recent runs' section timings give about an hour on Linux (the
longest, linux1, is the single native-backend section: 55 to 80 minutes) and about 1¼ hours on
macOS (macos1, held by the formatter's fuzzing), plus a few minutes of set-up for each job.

**Direct merges follow the same rule.** A pull request merged outside a train (one that changes
`.github/workflows/`, which David merges himself) needs the full suite green on the commit that
lands. Dispatch `ci` with `full: true` on the pull request's branch, once it is up to date with
`main` (`gh api repos/DavidFernee/Capstan/actions/workflows/ci.yml/dispatches -f ref=<branch>
-f 'inputs[full]=true'`). Merge only when its thirteen full-run shard jobs (`test (…, linux1)` to `linux5` and
`test (macos-latest, clang, macos1)` to `macos3`) passed on that exact head, and
only if `main` has not moved since; if it has, merge `main` in and run it again.

## One run

Each run takes one step:

| state of the open train | action |
|---|---|
| none | build one: `train/<UTC date>-<n>` off current `main`, each member merged with `--no-ff` in order. A member that conflicts is left out, with one comment per head commit. Push the new branch and open the train PR. |
| checks pending | wait |
| green, `main` unchanged, train head is the commit the tool pushed, every member still eligible at the same head | merge the train PR (`merge_method=merge`, `sha=<head>`), check that GitHub shows every member as merged (it does once a member's head commit is on `main`), comment on #25, delete the train branch, then build the next train |
| checks finished, but the `ci` test jobs of some platform are absent (ordinary PRs test only ubuntu-latest/gcc after #740; trains must test ubuntu-latest/gcc, ubuntu-latest/clang and macos-latest/clang) | close it without blaming anyone and tell #25 |
| green, but `main` moved, a member changed or lost eligibility, or someone else pushed to the train | close it, delete its branch, build afresh |
| failed, several members | close it. The next train carries the first half (bisection), and the rest rejoin later in the usual order. |
| failed, one member | the failure is that pull request's. Comment on it with the failing checks (and a marker that keeps it out until its head changes or the lead approves it again), tell #25, and close the train. |
| only cancelled jobs | re-run them, at most twice, then wait |
| full suite (`test (…, all)` on all three platforms) not yet green on the head, though every other check is | wait; re-run it if cancelled (never waived); close it, blaming no one, if a job was skipped or never ran; fail it if any attempt failed, even one re-run to green |
| everything passed except macOS jobs GitHub never started of a workflow other than `ci`'s full suite (below), and macOS is known good on `main` | land it with a `Macos-Owed:` trailer in the merge commit, tell #1033, and stop: no train is built or landed until macOS has passed on `main` |

**macOS runner capacity** (David's rule of 10 December 2026). GitHub sometimes never starts a
macOS job: no hosted runner acquires it, and after a while it ends `cancelled`. A train may land
when the only jobs that did not pass are such macOS jobs, of any workflow other than `ci`'s full
suite (anchor-smoke's `anchor (macos-latest, clang)`, portable-assurance's `portable
(macos-latest, clang)`), and every Linux job and every other check passed on the train's exact
commit. Since 20 December 2026 `test (macos-latest, clang, all)` is never waived: it is re-run,
and the train waits (above). On `main`, whose push runs are sharded, the rule below still reads
`ci`'s `test (macos-…, <cc>, <shard>)` jobs. The per-platform gates `test (<os>, <cc>)` fail (or are cancelled with the gate matrix)
whenever any shard did not pass, so they are set aside with the shards they reflect.

- *Strict detection.* A job counts only if its check run is `cancelled`, its Actions job
  (`actions/jobs/<id>`) is `cancelled` with zero steps, no runner and a `macos` label, and its
  check-run annotations (`check-runs/<id>/annotations`) include *The job was not acquired by
  Runner of type hosted even after multiple attempts*. The notice *Due to capacity constraints,
  jobs targeting macOS arm64 runners may experience longer queue times* alone is not enough: a job
  cancelled by hand while queued carries it too. A macOS job that ran and failed, or was cancelled
  after it started (superseded, or by hand), is never waved through: a failure is red as before,
  and a cancellation is re-run (at most twice). If a lookup fails, the tool waits for the next
  run rather than land or blame on a guess.
- *Only if `main` can test it.* The job's workflow file, read at the train's commit and parsed as
  YAML, must either run on every push to `main` (a `push` trigger with no `paths`/`paths-ignore`
  filter, not for tags only, and either no branch filter, a `branches` list whose patterns match
  `main`, or a `branches-ignore` list whose patterns do not) or have `workflow_dispatch`. Forms the
  parser does not handle with certainty (negated patterns, both `branches` and `branches-ignore`,
  a file that does not parse) count as neither. Otherwise the job is not waived and is handled as
  before.
- *Never a member's failure.* A train whose only problems are such cancellations is not failed:
  no comment on a member, no failure marker, no bisection. A train of one that fails while macOS
  is not known good on `main` (its base had such jobs, or a debt is open) blames no one either:
  #1033 is told and the train closed.
- *The debt is in the merge commit.* Landing under the rule writes a trailer into the merge
  commit, in the same API call that merges, naming each workflow and the jobs waived in it:
  `Macos-Owed: anchor-smoke.yml[anchor (macos-latest, clang)], ci.yml[test (macos-latest, clang,
  rest)]`. `main` is protected, so the record can be neither lost nor edited; comments on #1033
  only report.
- *Only the tool's own merges count.* A trailer is trusted only on a commit with exactly the shape
  the tool writes (title `Merge train #N: …`, then `Agent: Claude (review session)` and the
  `Members:` list), two parents, and whose pull request on GitHub (`commits/<sha>/pulls`) is train
  #N, merged as that commit, from a `train/*` branch of this repository whose head is the second
  parent, authored by `DavidFernee` with the merge worker's body. A commit that has the train
  shape, or carries a `Macos-Owed:` line, but cannot be verified (GitHub may not yet associate a
  fresh landing with its pull request; or something imitates one) is never walked past for an
  older landing, which could forget its debt: the trains hold and #1033 is told once, for a check
  by hand.
- *Which debt can be open.* A train lands only when no debt is open, and runs are serialised, so
  when a train landed every older debt had been paid (and payment, a passing run, stays true).
  Only the latest train landing on `main`'s first-parent line can therefore owe anything. Each run
  walks back from `main`'s tip to it, through any direct merges, reading up to 20 pages of 100
  commits; if it is not found, or its trailer is malformed, the trains hold and #1033 is told once.
- *At most one untested landing.* While that debt is open, or `main`'s tip has macOS jobs never
  started or red, the tool builds and lands no train, so a macOS-only regression cannot land
  repeatedly during an outage. The debt is paid once, for each workflow it names, a run of that
  workflow on the landing or a later commit on `main`'s first-parent line has every macOS job
  concluded `success` (`skipped` does not count) and includes every job that was waived (so a
  shrunk matrix cannot pay).
- *Paying it.* A workflow that runs on a push to `main` (`ci`) waits for its push run; if none
  has started two hours after the landing (a skipped push run, say), it is dispatched instead.
  One that does not run on push (anchor-smoke, portable-assurance) is dispatched on `main`.
  macOS jobs cancelled or skipped again are re-run one by one (`actions/jobs/<id>/rerun`, at most
  twice, never the whole run's failed jobs); then the workflow is dispatched, at most twice per
  debt (counted from GitHub's `workflow_dispatch` runs on the debt's line). After that, if a
  workflow cannot be dispatched, if a dispatch or every re-run request fails, or if a macOS job
  ran and failed, #1033 is told once and the hold stays until macOS passes (by hand if need be).
- *`main`'s tip.* Each run also looks at `main`'s tip. macOS jobs GitHub never started there are
  re-run one by one (at most twice; if spent or every request is refused, reported once), and a
  macOS job that ran and failed there is reported once. Either holds all trains until macOS passes.
  Every workflow counts, whatever event started its run (the nightly full `ci` run holds like its
  push run; `release.yml` and any workflow not known to the tool count too), except the
  measurement workflows in `SET_ASIDE`: today only `seachest-entropy.yml`, whose statistical
  tests can fail on a runner's hardware whatever the code. Its runs are set aside, logged and never
  re-run, and only when positively identified: GitHub Actions' check run (app `github-actions`)
  whose details URL names a run that the full listing of the commit's workflow runs shows with
  the tip's head sha, the check run's own check suite and a path in `SET_ASIDE`. A run that cannot
  be identified that way, or a listing that cannot be read, is kept (and holds); a never-started
  macOS job that could not be identified is not re-run on a guess, and the hold asks for it to be
  checked by hand. Both that hold and an unreadable listing are reported once on #1033, and a
  listing cut off at the tool's limit is logged. A test pins `SET_ASIDE` against
  `.github/workflows/`, so adding to it is a deliberate change. The runs are looked up only when a macOS job on the tip did not pass.
- *`main` is red.* Before building a train the tool refuses while a check on `main`'s tip is red,
  with the same scope: a red run of any workflow but those in `SET_ASIDE` (any event) stops
  building; a red `seachest-entropy` run does not. Unidentified runs count (fail closed).
- *One run at a time, on one worker.* An acting run takes an exclusive lock
  (`merge-train.lock` in the clone's common git directory, shared by its worktrees) and exits if
  another run holds it, so two runs cannot both pass the checks above and land. The lock is
  local: **the tool must run on one worker machine only.** Two workers on different machines
  could both land, breaking the invariant the debt check relies on. `--dry-run` takes no lock.

**The train's own changes are mechanical.** Apart from the merges themselves, a train can carry two changes that no one reviewed. Both are made by the tool, and both stay mechanical:

- **Changelog.** Entries live in `changelog.d/` fragments, one per pull request, so members don't
  conflict over the changelog. A member written before fragments adds its entries to an
  `(unreleased)` section of `CHANGELOG.md`. If `CHANGELOG.md` is its only conflict, both sides are
  kept (`git merge-file --union`): every line of both sides, and nothing else. If that section is
  then its only change to `CHANGELOG.md`, a separate commit moves the entries it added, unchanged,
  to `changelog.d/pr-<N>.md` and restores `CHANGELOG.md`. The train PR names both steps. Any other
  conflict leaves the member out.

- **Boundary register.** The register records a sha256 per evidence file, so members that change
  different evidence don't conflict. A member written before that bumped the old shared
  `baseline_commit`, its record that it reviewed the register against the evidence it changed. If
  that bump is its only change to the register, and the register (with `CHANGELOG.md`) is its only
  conflict, the merge takes `main`'s register and records the digests of the evidence files that
  member changed, as merged. The train PR lists them. Any other change to the register leaves the
  member out.

- **Generated reports.** `docs/CONFORMANCE.md`, `docs/CWE-ATLAS.md` and `docs/CWE-CATALOGUE.md`
  are not committed by pull requests (CLAUDE.md). Every train bootstraps the compiler and runs
  `tests/spec_coverage.py`, `tests/cwe/atlas.py --write-doc` and `tests/cwe/catalogue.py
  --write-doc`. These are the repository's own scripts, as merged in the train, so the lead
  session's review of the members covers any changes to them. Only their outputs are committed, in
  a separate commit that the train PR names. A member that conflicts only in a report (or with
  `CHANGELOG.md` and the register as above) keeps `main`'s version until that commit regenerates
  it. The train's CI (`CAPSTAN_GENERATED=check`) then
  requires each report to equal its generator's output exactly. `docs/K0-KERNEL-CVES.md` needs a
  full CVE checkout, so it is not regenerated here. That stays with the author's handoff
  (`tools/k0/study.py`).

**Safety.** The tool never pushes to `main`, never force-pushes and never changes settings. It
deletes no branch except its own `train/*` ones. It never edits a member's code: a failure is
reported to the member's author. `--dry-run` prints what it would push, comment and merge. It may
still fetch and trial-merge in a temporary local worktree, which `--no-local` skips.
