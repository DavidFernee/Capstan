- Capstan AI, stage 0 (`lib/ai/`, `tools/ai/capstan_ai.cap`, `bin/capstan-ai`, `docs/ai/PLAN.md`): a
  byte-level counting model of Capstan source written in Capstan, in whole numbers, trained on the
  repository's own `.cap` files (1.287 bits per byte on held-out files), and the frame of a coding agent
  that proposes completions, tests each with `capstan check` and `capstan test`, and records the
  evidence for every attempt. The agent writes only its scratch directory and never commits or pushes.
