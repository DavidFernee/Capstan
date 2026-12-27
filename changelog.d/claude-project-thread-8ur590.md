- Capstan AI, stage 0 (`lib/ai/`, `tools/ai/capstan_ai.cap`, `bin/capstan-ai`, `docs/ai/PLAN.md`): a
  byte-level counting model of Capstan source written in Capstan, in whole numbers, trained on the
  repository's own `.cap` files (1.287 bits per byte on held-out files), and the frame of a coding agent
  that proposes completions, tests each with `capstan check` and `capstan test`, and records the
  evidence for every attempt. The agent writes only its scratch directory and never commits or pushes.
- Capstan AI asks free open-weight helper models (`lib/ai/helper.cap`, `tools/ai/helper_model.py`,
  `CAPSTAN_AI_HELPER`), run locally with no network and judged by the compiler and tests like its own
  proposals, and is scored on eight original exercises (`tests/ai-exercises/`, `bin/capstan-ai
  exercises`) whose reference answers `tests/run.sh` checks and the corpus never reads.
- Capstan AI stage 1a (`lib/ai/neural.cap`): a small byte-level neural language model trained by
  back-propagation in Q16 fixed point, giving the same weights for the same seed on every machine.
