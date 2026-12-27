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
| Stage 1a model | `lib/ai/neural.cap` | A byte-level neural model (8 bytes of context, embeddings, one hidden layer, softmax) trained by back-propagation, all in Q16 fixed point |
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
round at a higher temperature). Eight exercises is a start, not a measure of skill.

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
- Arithmetic on input: training is arithmetic on `Tainted int`. The compare-only rule (draft #1438)
  would forbid it without an exemption like drawing's; open with David.
- Writing model output verbatim: no sink takes `Tainted` text as written; a proposal sink may be
  wanted.
- `run()`: see above.

## Stage 1a: the first neural model

`lib/ai/neural.cap` trains in Capstan, in whole numbers, and gives the same weights for the same
seed on every machine. On its first run (1 million training bytes, learning rate 2^-6) its cost on
bytes it had not yet learned from fell to 1.75 bits per byte, but on held-out files it stayed near
4.7: it adapts to the file it is reading rather than learning Capstan in general. That is the next
thing to fix (a smaller learning rate, more data, shuffled training), before the transformer.

## Next

1. A free open-weight model (Qwen2.5-Coder, Apache 2.0) run locally as helper and teacher, reached
   only over loopback TCP, its output admitted to training only with passing evidence.
2. Stage 1: a fixed-point transformer of 0.3 to 2 million weights, trained overnight.
3. Stage 2: tuning on tasks cut from the repository's history, scored by held-out tests.
