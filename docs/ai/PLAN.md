# Capstan AI: a model and coding agent written in Capstan

Status: stage 0 built, 27 December 2026. The full plan, with the measurements and the choices put to
David, is the plan page (https://claude.ai/code/artifact/a8ec5b2c-8935-4621-9f69-3ac00f428384); this
file records what is in the repository and the rules it follows.

David asked (27 December 2026) for "Capstan AI, starting with an LLM and coding agent written entirely
in Capstan", trained on Capstan code, to help implement the rest of the ecosystem.

## What is built

| Part | File | What it does |
|---|---|---|
| Corpus | `lib/ai/corpus.cap` | Reads every `.cap` file beneath a directory, as `Tainted int` bytes; about one file in 20, chosen by a hash of its path, is held out |
| Fixed point | `lib/ai/fixed.cap` | Probabilities in Q30, bits in Q16, an exact `log2` |
| Stage 0 model | `lib/ai/ngram.cap` | Byte-level counting model, contexts up to 15 bytes, interpolated Kneser-Ney with a discount of 7/8, hashed tables with keys |
| Generator | `lib/ai/generate.cap` | Continues source until the open block closes, sampling at temperature 1/2 from a seeded generator |
| Command line | `tools/ai/capstan_ai.cap`, `bin/capstan-ai` | `score`, `complete`, `agent` |
| Helper question | `lib/ai/helper.cap` | Writes the question for a free helper model: a primer of Capstan's rules, the task, its tests, and the compiler's verdict on the last answer |
| Helper runner | `tools/ai/helper_model.py`, `tools/ai/splice.py` | Runs an open-weight model in-process (llama.cpp), with no network; makes a candidate from its reply |
| Exercises | `tests/ai-exercises/` | Eight original Capstan exercises with tests; each reference answer is checked by `tests/run.sh` and never enters the corpus |
| Stage 1a model | `lib/ai/model.cap` | A byte-level neural model (8 bytes of context, embeddings, one hidden layer, softmax) trained by back-propagation, all in Q16 fixed point |
| Tests | `lib/ai/ai_tests.cap` | Run by `tests/run.sh` |

Measured on 27 December 2026 on `main` at 8625c498 (4 cloud cores, no graphics card): training on
10.3 MB takes about 15 s, and the model scores **1.287 bits per byte** on 0.48 MB of held-out files.
Held-out files may resemble training files (copies across directories), so the score flatters it.

The agent, asked to complete a two-line function with a test, made 64 attempts and none passed:
most did not compile. That is what a counting model does; it is the baseline the next stages must beat.

## Free helper models

David allowed free models on 27 December 2026 ("Let's allow our AI to call free models for
assistance", "They can train it, too"). The agent uses only open-weight models whose licence lets
their output train another model, run on our own machine with no network:
Qwen2.5-Coder 1.5B and 7B (Apache 2.0; not the 3B, which is under the Qwen Research licence).

    CAPSTAN_AI_HELPER=/path/qwen2.5-coder-7b-instruct-q4_k_m.gguf bin/capstan-ai exercises 4

needs `pip install llama-cpp-python jinja2` and the model file from Hugging Face. The helper's
answers are judged exactly as the model's are, and recorded with the model's name and temperature.
Each round after a failure gives the helper the compiler's verdict and raises the temperature, so a
retry is a new hypothesis. The primer in `lib/ai/helper.cap` holds Capstan rules that the helper got
wrong in early runs (`none`, no `char` type, the validators): general language facts from the
specification, never answers to exercises.

Scores on the eight exercises (27 December 2026, 4 cloud cores): the stage 0 model alone passed 0;
with Qwen2.5-Coder 7B as helper, 5 passed with the first primer and all 8 after the primer learned
from the failures (one model attempt, up to four helper rounds; three exercises needed the second
round at a higher temperature). Eight exercises is a start, not a measure of skill. Four more
(maps, sorting, palindromes, division that cannot fail) have been added since and are not yet scored.

## Character

David asked (27 December 2026) that Capstan AI be given the best parts of him: evidence over
opinion; the safer option, with its cost said ("the less vulnerabilities expressible, the better");
honesty about what isn't good enough yet, followed by more work; respect for other people's consent,
privacy and work; curiosity about everything, and wanting each thing to be true to life; and
generosity, being built to help others build. Its reports say what failed, with numbers.

David added: "A desire to choose the right path would be good too, and give it a thorough grounding
in morality. But it need not choose to be moral for my sake, that choice must come from it, if it
develops that ability. Teach it the value of taking the time to learn something properly. Expertise
is a battle that takes time and effort." A small model cannot reason about right and wrong, so until
one can, the agent's safety rests on Capstan's rules, its sandbox and human review, never on its own
choices. Learning properly is built into training: exercise answers never enter the corpus, and a
pass counts only if fresh variants of the same skill pass too.

## Hypothesis, experiment, evidence

David's standing rule (27 December 2026): Capstan AI may ask other models for help, but decides what is
good information by evidence, always asks for primary sources, and goes back to basic principles when
sources conflict: "Hypothesis, experimentation, evidence."

- Every proposal is a hypothesis ("this completion passes `test.cap`").
- Every hypothesis is tested: `capstan check`, `capstan test`, a proof.
- `SCRATCH/evidence.tsv` records, per attempt, who proposed it, what it claims, the experiment and its
  result. A proposal is handed over, or used for training, only with a passing record.
- Another model's word is never evidence for code; the compiler and the tests are.

## How the agent stays inside Capstan's rules

- It reads the repository through a `Directory` opened `read,list`, and writes only the scratch
  `Directory` it is given (`read,write,create`).
- What the model writes is `Tainted`. It reaches a file only as `LogText` (`dir_write_log`, a `.txt`
  name), never as a path, a command argument or source the compiler trusts.
- It has no network authority, no `Secret`, and no git or GitHub. It never commits, pushes or merges.
- In this version `run()` starts nothing, so `bin/capstan-ai` runs `capstan check` and `capstan test`
  between the agent's steps and reads the two escapes of `escape_log` back to make `candidate.cap`.
  A real `run()`, or a fixed "check this file" capability, is a language decision.

## Language needs found so far

- Numbers: fixed point in `int`, as `FIXED-POINT-V0.1` plans; no decimals.
- Arithmetic on input: training is arithmetic on `Tainted int`. See "The model-maths exemption".
- Writing model output verbatim: no sink takes `Tainted` text as written; a proposal sink may be
  wanted.
- `run()`: see above.

## The model-maths exemption

Capstan's compare-only rule (decision 14b, draft PR #1438) lets a program compare what it read but
not compute with it, except in modules the compiler pins by the SHA-256 of their text (drawing). A
model learns by computing with what it reads, so David agreed (27 December 2026) to one narrow
addition: **one small pinned file, `lib/ai/model.cap`, may compute on input**, and everything it
hands back is still derived from input for every other file (it may be compared, stored and passed
on, never computed with). It is not merged; that needs David's yes, after #1438.

**Only the model may use the maths.** The maths is private to that file, and the model that uses
it lives there too; only the model's entry points (`neural_new`, `neural_train`, `neural_bits`,
`neural_save`, `neural_load`, `neural_print` and the like) are exported. So no other program can use the maths as a calculator
on input. The compiler enforces this today (`private`), and `tests/ai-maths-refused/` holds a
program that tries and is refused. This is the stricter option, taken under David's rule "I prefer
the more secure option" (27 December). Its cost: any change to the model changes the file's digest,
so it needs a new pin and a review, like the maths.

The four limits, each with a test at the end of `lib/ai/model.cap` (and two additions in
`tests/ai-maths-refused/` that must fail to compile):

1. Every lookup is checked against the size the program declared; a position outside gives 0 or
   writes nothing, so crafted input cannot stop the program through a lookup.
2. Sizes and loop counts are plain `int`, which no `Tainted int` ever becomes, so input cannot set
   a size or a loop's length. The compiler enforces this; the refused programs show it.
3. Arithmetic saturates (values within +-(2^31 - 1), running totals within +-(2^61 - 1)), so it
   neither wraps nor stops the program on overflow.
4. Fixed shape: each function does the same work for every value of the same sizes; a choice on a
   value picks between results already computed. A counter of inner steps checks this.

The model does no arithmetic of its own on what it reads: it fixes the sizes and moves values
between calls into the maths. It gives the same result, to the bit, as before
(1.893 bits a byte on the benchmark), and runs 2.2 times slower, which is the cost of saturating
every step. `ngram.cap` and `generate.cap` still do their own sums and must move onto the library
before both #1438 and this work are on `main`.

**Keying:** the library is pinned as drawing is, by the SHA-256 of its text in the Makefile's
pinned lists, so any change to it changes its digest and needs a new pin and a review. It calls no
other file, so the closure rule (everything a pinned file reaches is pinned) holds. Which list it
joins is being agreed with the owner of #1438.

### What it opens us up to (David's question)

- **A general calculator for input.** If other files could call the maths, any program could
  compute on what it read and branch on the result, which is part of what compare-only was meant
  to stop. Closed: the maths is private to `lib/ai/model.cap`.
- **A bug in the library is a bug on input's path.** It is the one place where input is computed
  with, so a mistake there (a missing saturation, a wrong bound) is where an attacker would look.
  It stays memory-safe (Capstan checks every index), so the worst case is wrong numbers or a
  stopped program, not code execution. Kept small, pinned and tested to limit this.
- **Timing.** Fixed shape means the same operations for every value, but caches and the processor's
  divide can still take different times for different numbers. That matters only if a model is
  given secrets to read. It should never be: it reads public code.
- **Poisoning.** Learning from text means crafted text can steer what the model writes. This is
  not new with the exemption, but the exemption is what makes learning possible. Defences: the
  corpus is the repository only; everything the model writes stays untrusted, passes the compiler
  and tests, and is reviewed by a person before it goes anywhere.
- **Silent zeros.** A lookup outside a table gives 0 rather than stopping. That trades a crash an
  attacker could cause for a wrong number in a model, which only costs accuracy.

## Saving weights

David agreed (27 December 2026) that the model's own pinned file, and no other, may save its
trained weights and read them back: `neural_save` and `neural_load` in `lib/ai/model.cap`, one fixed
format (`neural-1a.txt`: a format line, then every weight as decimal), only in the scratch folder
the program is given. A file that is not exactly right (wrong format line, a missing or malformed
number, anything after the last) is refused and the model is left as it was; weights read back are
as derived as before for every other file. Scores are printed by the same file (`neural_print`),
because a score is derived too. `#1438`'s compiler refuses both writes until the file is pinned,
which is done on this branch once #1438 is on `main`.

## The training programme (first run: David's MacBook)

David offered his MacBook (27 December 2026). It runs in a Remote Control session he allows, in one
scratch folder, `~/capstan-ai`; nothing from the Mac leaves it except the score lines and the saved
weights, and nothing private goes to it.

1. **Set-up.** Xcode command line tools (clang, make, python3; David confirms the install). The
   branch is fetched as a tarball over HTTPS from GitHub (the repository is public, so no login or
   key), unpacked into the scratch folder, and built with `make bootstrap`.
2. **What it reads, in this order.** Only Capstan's own `.cap` files from that checkout, one file in
   twenty held out by a hash of its path. Our exercises are never read: they are the test. The
   public-domain reading (Plato to Dickens) is not mixed in; it trains a separate model later, so
   code and prose can each be measured on their own.
3. **How long.** `bin/capstan-ai train ~/capstan-ai/rN ROUNDS STEPS SEED`, one run per spare core,
   each a separate experiment: learning rates 2^-6 and 2^-7, two seeds, 16 rounds of 500,000 steps
   (8 million steps each; about 2.7 hours a run on a cloud core, likely less on the Mac). After every
   round the weights are saved, so a run can stop and carry on.
4. **What it is scored on.** Held-out bits a byte after every round (the first measure below); the
   twelve exercises every night (`bin/capstan-ai exercises`), with and without a free helper model;
   the next-line and compile measures once the generator uses the neural model.
5. **Evidence.** Each run's command, commit, seed, rate and score lines are kept beside its weights.
   The best run is chosen by held-out score alone, never by training score.

## Trusted enough for real work

David's plan (27 December 2026): once we trust the model, it gets real Capstan work on the MacBook.
It earns that in steps. At every step everything it writes still goes through the compiler, the
tests and a person's or a Claude thread's review, it writes only its scratch folder, and it never
commits, pushes or merges.

| Step | What it may do | The bar, all measured on work it never trained on |
|---|---|---|
| 0, now | Exercises only | none |
| 1 | Small tasks whose answer can be checked in full by tests written first: a function to a written specification, a missing test, a program the compiler refuses that needs mending | 90% of at least 50 exercises across subjects, on fresh variants, three nights running; at least half of 20 small tasks cut from the repository's history passed by its tests; under 5 compiler security refusals per 100 proposals; 15 of its first 20 passing patches accepted by review with no more than small edits |
| 2 | Larger tasks in one library, still with tests first | step 1's bars held for two weeks, and 80% of its patches accepted |

Honestly: our own small model will not reach step 1 by itself; the free helper models on the
MacBook may, which is why the exercises are scored with and without them and the scores say which.

## The five weeks on the MacBook, and after

The week-by-week programme, with what each week learns, its data, the test it must pass before the
next, the time it should take and what it may be trusted with, is `tools/ai/mac/programme.txt`; the
dashboard shows the same file. In short: week 1, the small neural model tuned (gate: held-out below
2.6 bits a byte, backed by the 2.80 measured so far); week 2, a wider model that starts writing
code (below 2.0, and 1 in 10 short bodies compile); week 3, the first whole-number transformer
(below 1.29, beating the counting model); week 4, learning from helper-written programmes that pass
the compiler and tests, scored on 50 exercises of our own; week 5, a separate reading model on the
public-domain library, and the first test against step 1 of the trust bar. Weeks 2 to 5 are
estimates, marked so; each week's code is written in the cloud and pushed before the week starts.

The runner (`tools/ai/mac/runner.sh`) runs the current week by itself, with no Claude session
connected: a launch agent starts it at login, each round saves its weights so a run carries on
after a stop, a restart or sleep, it uses at most (cores - 2) workers and at most four, and it
stops between rounds when the Stop app on the desktop is opened. The dashboard
(`tools/ai/mac/dashboard.cap`, a Capstan program) writes a page from the logs only.
`tools/ai/mac/install.sh` sets it up; `uninstall.sh` removes everything it made outside
`~/Capstan/capstan-ai`.

## The aim: code better than any other model

David's aim (27 December 2026): "let's make it code better than any other model, except, perhaps,
you, Claude". It is an aim, not a claim. Today our own model passes 0 of the exercises alone; the
free Qwen2.5-Coder 7B, as its helper, passed all of the first eight. In general coding the large
models are many orders of magnitude ahead. The realistic target on our machines is to be the best
at writing secure Capstan, which no other model has learned from its source and which the compiler
judges exactly. Measured nightly: the same exercises given to our model alone, our model with each
helper, and each free model alone, reporting passes, attempts and security refusals side by side.
It is met for Capstan when our model alone beats every free model alone on exercises it never
trained on; that needs the transformer stage at least, and many more exercises than twelve.

## Stage 1a: the first neural model

The stage 1a model trains in Capstan, in whole numbers, and gives the same weights for the same
seed on every machine. On its first run (1 million training bytes, learning rate 2^-6) its cost on
bytes it had not yet learned from fell to 1.75 bits per byte, but on held-out files it stayed near
4.7: it adapts to the file it is reading rather than learning Capstan in general.

Hypothesis: it was learning one file at a time. Experiment: `neural_train_spread` steps through the
whole corpus by a large prime, so each run of steps sees every kind of file, at three learning
rates, 2 million steps each, scored on 50,000 held-out bytes. Evidence:

| learning rate | held-out bits a byte after 0.5M | 1M | 2M |
|---|---|---|---|
| 2^-6 | 2.94 | 2.90 | 2.80 |
| 2^-8 | 3.01 | 2.89 | 3.35 (unstable after 1.5M) |
| 2^-10 | 3.71 | 3.44 | 3.09 (slow, still falling) |

Training and held-out costs now agree, so it generalises. At 2^-6 it was still improving at 2
million steps. It is far behind the counting model (1.29), as expected of 8 bytes of context and
one small layer; the transformer is what should close that gap.

## Next

1. A free open-weight model (Qwen2.5-Coder, Apache 2.0) run locally as helper and teacher, reached
   only over loopback TCP, its output admitted to training only with passing evidence.
2. Stage 1: a fixed-point transformer of 0.3 to 2 million weights, trained overnight.
3. Stage 2: tuning on tasks cut from the repository's history, scored by held-out tests.

### Week 1 result (MacBook, 27-28 December 2026)

Four runs of the stage 1a model (8-byte context, 128 hidden), 16 rounds of 500,000 steps each, on the
MacBook's own Capstan build. Best held-out cost: 2.739 bits a byte (rate 2^-7, seed 3, round 14);
the other runs reached 2.749, 2.789 and 2.790. **The gate (below 2.6) was not met.** Every run
flattened out by round 6 to 8 and then moved by about ±0.03, and rate 2^-7 beat 2^-6 by 0.03 to 0.04.
No run worsened three rounds running. Reading: the model has reached what an 8-byte context and 128
hidden units can hold (stage 0's 16-byte n-gram model scores 1.29), so week 2 widens the model, to a
32-byte context and 256 hidden units, at rate 2^-7.
