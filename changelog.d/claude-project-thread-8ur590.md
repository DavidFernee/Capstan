- Capstan AI, stage 0 (`lib/ai/`, `tools/ai/capstan_ai.cap`, `bin/capstan-ai`, `docs/ai/PLAN.md`): a
  byte-level counting model of Capstan source written in Capstan, in whole numbers, trained on the
  repository's own `.cap` files (1.287 bits per byte on held-out files), and the frame of a coding agent
  that proposes completions, tests each with `capstan check` and `capstan test`, and records the
  evidence for every attempt. The agent writes only its scratch directory and never commits or pushes.
- Capstan AI asks free open-weight helper models (`lib/ai/helper.cap`, `tools/ai/helper_model.py`,
  `CAPSTAN_AI_HELPER`), run locally with no network and judged by the compiler and tests like its own
  proposals, and is scored on twelve original exercises (`tests/ai-exercises/`, `bin/capstan-ai
  exercises`) whose reference answers `tests/run.sh` checks and the corpus never reads.
- Capstan AI stage 1a (`lib/ai/model.cap`): a small byte-level neural language model trained by
  back-propagation in Q16 fixed point, giving the same weights for the same seed on every machine.
- Capstan AI: `lib/ai/model.cap`, the one small pinned file that may compute on input under the
  compare-only rule (draft, pending #1438 and David's yes). Its maths is private, so no other file
  can use it on input, and it has tests of its four limits
  (checked lookups, sizes never from input, saturating arithmetic, fixed-shape work). The neural
  model now does all its arithmetic through it, with the same results, and trains spread across
  the corpus, which brought its held-out cost from 4.7 to 2.8 bits a byte.
- Capstan AI keeps its weights: only `lib/ai/model.cap` may save and read back its trained weights
  (`neural-1a.txt`, refused unless exactly right), and `bin/capstan-ai train` trains in rounds that
  carry on from the last saved weights. `docs/ai/PLAN.md` gives the training programme and the bar
  the model must meet before it is given real work.
- Capstan AI runs by itself on a Mac: `tools/ai/mac/` holds the unattended runner, a dashboard page
  written in Capstan, desktop Start and Stop apps, and the five-week training programme.
- Capstan AI's Mac runner now builds with Capstan's own Mac compiler and starts programs through
  `capstan-launch.zsh`, so it needs neither Apple's developer tools nor Python.
- `tools/ai/schooner/` holds a first trainer for Capstan AI inside Schooner, with its text built in
  by `make_corpus.py`; `lib/ai/model.cap` gains `neural_train_spread_in` and
  `neural_print_checksum` for it.
