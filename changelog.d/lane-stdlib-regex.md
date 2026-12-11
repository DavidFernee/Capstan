- Standard library: `std/regex` (`lib/std/regex.cap`), linear-time regular expressions
  (CWE-1333). A Pike VM over a Thompson NFA, with no backtracking: every match costs at most
  `regex_budget(re, n)` steps, O(|pattern| x |input|), and takes an explicit step budget.
  Patterns are constant parameters (program text only), bounded in length, nesting, counted
  repetition, compiled states and groups; backreferences and lookaround are refused. Whole-input
  `regex_match` is the default and `regex_search` is separate; matching is by UTF-8 code point and
  invalid input is refused; captures stay `Tainted`. Design: `docs/proposals/REGEX-V0.1.md`.
  Tests: unit tests including classic ReDoS patterns on 100,000-character inputs, and a
  differential test against Python's `re` on both backends (anchors anywhere in patterns). Steps count
  all work, including setup and capture copying; empty iterations of unbounded repetitions are
  documented as the one difference from Python (REGEX-V0.1 §6).
