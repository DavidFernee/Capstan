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
| Tests | `lib/ai/ai_tests.cap` | Run by `tests/run.sh` |

Measured on 27 December 2026 on `main` at 8625c498 (4 cloud cores, no graphics card): training on
10.3 MB takes about 15 s, and the model scores **1.287 bits per byte** on 0.48 MB of held-out files.
Held-out files may resemble training files (copies across directories), so the score flatters it.

The agent, asked to complete a two-line function with a test, made 64 attempts and none passed:
most did not compile. That is what a counting model does; it is the baseline the next stages must beat.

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

## Next

1. A free open-weight model (Qwen2.5-Coder, Apache 2.0) run locally as helper and teacher, reached
   only over loopback TCP, its output admitted to training only with passing evidence.
2. Stage 1: a fixed-point transformer of 0.3 to 2 million weights, trained overnight.
3. Stage 2: tuning on tasks cut from the repository's history, scored by held-out tests.
