# std/regex v0.1: linear-time regular expressions

*Status: implemented on `lane/stdlib/regex`, 11 December 2026, for the v0.6 roadmap item
"linear-time regex" (DESIGN-MAP, resource limits, CWE-400). Not yet stable: the module is part of
the standard library, which `spec/not-yet-stable.md` lists. Code: `lib/std/regex.cap`. Tests:
`tests/std/regex_tests.cap`, `tests/std/regex_diff.py` (with `tests/std/regex_diff.cap`).*

## 1. Goal

The governing rule is that a class of vulnerability is inexpressible, not merely discouraged. For
regular expressions the classes are:

| CWE | What goes wrong | How it is made inexpressible here |
|---|---|---|
| 1333 Inefficient Regular Expression Complexity (ReDoS) | a backtracking matcher takes exponential or polynomial time on a crafted input | there is no backtracking matcher: matching is a Pike VM whose cost is at most `regex_budget(re, n)`, linear in the input, for every pattern |
| 400 / 770 Uncontrolled resource consumption | a pattern or input of unbounded size, or counted repetition that expands without limit | fixed bounds on the pattern, its nesting, counted repetition, compiled states, groups and work per input position, and a step budget on every match |
| 625 / 185 Permissive or incorrect expression, by injection | a pattern assembled from input matches what its author did not intend | the pattern is a constant parameter: it must be program text (`error[CAP-CONST]`) |
| 777 Regular expression without anchors | a validator that matches a substring accepts a hostile input | whole-input matching is the default (`regex_match`); searching is the separately named `regex_search` |
| 624 Executable regular expression error | `/e`-style evaluation | there is none: a match yields offsets and slices only |
| 20 / 116 Untrusted text becoming trusted | a capture is used as trusted text | inputs are `Tainted` and captures are `Tainted` slices (`error[CWE-20]` if used as `string`) |
| 176 / 172 Encoding errors | a match splits a multi-byte sequence or reads invalid UTF-8 as something else | matching is by code point; an input that is not strict UTF-8 is refused as a whole |

## 2. What is not supported, and why

A matcher that runs in O(|pattern| × |input|) cannot offer **backreferences** (matching them is
NP-hard in general) or **lookaround** (lookahead and lookbehind of arbitrary sub-patterns need
backtracking or an automaton that can be exponentially larger). Neither is accepted:
`regex_error` reports `REGEX_ERR_UNSUPPORTED`. Nor are atomic groups and possessive quantifiers,
which exist to tame backtracking that does not happen here.

Also refused in v0.1, though each has a linear form and could be added later: named groups
(`(?P<n>…)`), inline flags (`(?i)` and others) and comments, the anchors `\b \B \A \Z \z \G`,
Unicode property classes (`\p{…}`), `\u` and `\U` escapes and octal escapes. A refusal is never an
approximation: a pattern compiles to exactly what it says or does not compile.

## 3. API

```java
import std "regex";            // or list lib/std/regex.cap, as the tests do

Regex? r = regex_compile("([a-z]+)@([a-z]+)\\.org");          // program text only
if (let re = r) {
    RegexMatch m = regex_match(re, input, regex_budget(re, input.len()));
    if (m.matched()) {
        if (let user = m.group(1)) { ... }                       // Tainted
    } else if (m.refused()) { ... }                             // over budget or bad UTF-8
}
```

- `regex_compile(const string pattern)` → `Regex?`; `regex_error(const string pattern)` → `int`
  (`REGEX_OK` or a `REGEX_ERR_…` code); `regex_error_text(code)` → `string`.
- `regex_match(re, input, max_steps)` and `regex_search(re, input, max_steps)` → `RegexMatch`.
- `RegexMatch`: `status()`, `matched()`, `refused()`, `steps()`, `start(k)`, `end(k)`, `group(k)`.
- `Regex`: `groups()`, `states()`; `regex_budget(re, n)`.

Until `std/core`'s `Result` lands, errors follow the plan's convention (STDLIB-V06-PLAN §4): an
optional plus an explicit error code. `Result<Regex, int>` is a mechanical change afterwards.

## 4. Engine

**Parser.** Recursive descent over the pattern's code points (the pattern must be UTF-8). Only
groups recurse, so recursion depth is bounded by `REGEX_MAX_DEPTH`; concatenation and alternation
are iterative. The syntax tree is kept in parallel integer lists, linked first-child /
next-sibling.

**Compiler.** Thompson's construction into instructions `CHAR`, `ANY`, `CLASS`, `SPLIT x y`
(x preferred), `JMP`, `SAVE k`, `BOL`, `EOL`, `MATCH`. Counted repetition is expanded: `e{m,n}` is
m copies of `e` followed by n−m optional copies that each `SPLIT` to the common end; `e{m,}` is
m−1 copies followed by a loop. Lazy forms swap the `SPLIT` preference. Every instruction emitted is
counted against `REGEX_MAX_STATES`, and every visit of a syntax node against a visit bound, so a
pattern like `((?:){1000}){1000}`, which emits nothing per visit, still stops early.

**Matcher.** The Pike VM (Thompson 1968; Pike; Cox, "Regular Expression Matching: the Virtual
Machine Approach", 2009). Threads carry capture slots and are kept in priority order. At each input
position each instruction is explored at most once (a generation mark per instruction), through an
explicit stack, not recursion, that also restores capture slots after `SAVE`. When a thread
reaches `MATCH`, lower-priority threads are cut, which gives leftmost-first (Perl and Python)
semantics for both alternation and greedy or lazy repetition. A search adds a fresh lowest-priority
thread at each position until a match is found. The whole-input mode accepts `MATCH` only at the
end of the input.

**Cost.** A step is a unit of real work, and everything the matcher does is charged:

- *setup*: one step per slot of working memory, `m + 2·m·(ncap + 1) + 2·ncap` for `m`
  instructions and `ncap = 2 × (groups + 1)` capture slots (the mark array, two thread lists and
  two capture arrays). It is charged before anything is allocated: a budget below it is refused
  with nothing allocated and nothing read;
- *validation*: one step per input byte, charged before the UTF-8 pass;
- *per position*: building a thread list pops at most `3m + 1` stack entries and copies `ncap`
  slots into each of at most `m` threads; stepping costs one per thread, one per range of a class
  instruction and `ncap` per thread copied out; a match and the fresh search thread copy `ncap`
  each. The compiler computes the total, `work = 4m + 1 + 2·ncap·(m + 1) + class ranges`, and
  refuses a pattern whose `work` exceeds 1,000,000 (`REGEX_ERR_STATES`; at the bounds, 4,096
  states and 16 groups cost about 295,000, so only a large class under heavy counted repetition
  reaches it).

`regex_budget(re, n) = setup + n + (n + 1) × work`, and a match never takes more steps than that.
Each match takes `max_steps` and stops with `REGEX_OVER_BUDGET` the moment it would exceed it, so
the caller chooses the worst case in advance, and `steps()` reports what was spent. Memory per
match is the setup's slots, at most about 2.3 MB at the bounds (4,096 states, 34 slots of 8
bytes), and does not grow with the input; the explicit stack holds at most `2m + 1` entries.

## 5. Bounds

| Bound | Value | Why |
|---|---|---|
| `REGEX_MAX_PATTERN` | 4,096 bytes | patterns are program text; a longer one is a mistake |
| `REGEX_MAX_DEPTH` | 32 nested groups | bounds parser recursion (CWE-674) |
| `REGEX_MAX_REPEAT` | 1,000 | bounds counted repetition before expansion (the count is read with at most five digits) |
| `REGEX_MAX_STATES` | 4,096 instructions | bounds the compiled program, and with it per-position work and per-match memory |
| `REGEX_MAX_GROUPS` | 16 capturing groups | bounds capture slots per thread |
| work per position | 1,000,000 steps | bounds the constant in the linear cost |
| `max_steps` | the caller's | bounds every match; `regex_budget` gives one that always suffices |

## 6. Semantics chosen

- **UTF-8: refuse, not byte-wise.** Patterns and inputs are matched by code point. An input that
  is not strict UTF-8 (std/utf8's rules: no overlongs, surrogates, values above U+10FFFF or
  truncated sequences) gives `REGEX_BAD_UTF8` without matching anything, wherever the bad byte is,
  so the outcome never depends on whether a match happened to stop before it. Spans are byte
  offsets, always on code-point boundaries.
- **`.`** is any code point except `\n`. **`\d \w \s`** are ASCII (`[0-9]`, `[A-Za-z0-9_]`,
  `[\t\n\v\f\r ]`), as Python's `re.ASCII`; a Unicode-aware form would be a separate, named class.
- **`^` and `$`** are the start and end of the input only. Unlike Python's `$`, `$` does not match
  before a final newline: a validator for `^[a-z]+$` must not accept `"abc\n"`.
- **Strict syntax.** An unescaped `]` or `}` outside a class, `[` inside a class, a `-` inside a
  class that is neither a range nor first or last, and an unknown escape are malformed, where
  Python would guess (the full list is below).
- **Captures** of a group inside a repetition are those of its last iteration, as in Python.
- **Empty iterations: the one place where results differ from Python.** Whether an input matches
  (whole-input or anywhere) never differs. But in an unbounded repetition (`*`, `+`, `{m,}`)
  whose body can match the empty string, an iteration that consumes nothing is never taken: its
  thread returns to the loop's `SPLIT`, already explored at that position, and is dropped. Python
  takes one empty iteration and then leaves the loop. So, with Python's result in brackets:
  `(a*)*` on `"aa"` captures 0..2 (2..2); `(|a)*`, `(a??)*` and `(a|)*` on `""` capture nothing
  (0..0); `(?:a|())*` on `"aa"` captures nothing (2..2); and a search may prefer a longer match:
  `(|a)*` and `(a??)*` searched in `"a"` match 0..1 (0..0). Counted copies (`{m,n}`) are expanded,
  not looped, so their empty iterations are taken as in Python (`(a??){2}`). The unit tests pin
  each of these; the differential test leaves such repetitions out. Python's rule could be
  emulated (a per-thread "consumed since the loop head" flag), at the cost of more states; not done
  in v0.1.
- **Refused, where Python accepts:** `{,n}` (write `{0,n}`), `]` first in a class as in `[]a]`
  (write `[\]a]`), a second range joined by `-` as in `[a-b-c]` (write `[a-b\-c]`), an unescaped
  `[` inside a class, an unescaped `]` or `}` outside one, and a `{` that does not start a valid
  count (write `\{`).

## 7. Evidence

- `tests/std/regex_tests.cap` (15 tests): literals, alternation, quantifiers (greedy, lazy,
  counted), classes and escapes, anchors, leftmost-first captures, code points (2- and 4-byte),
  invalid UTF-8 refusal, taint of captures, the step budget, every unsupported construct, malformed
  patterns, each bound at and just over its limit, the cost of setup and capture copying (16
  groups, 4,047 states: a budget of 1 is refused with nothing spent, and a full match's steps
  cover the setup and 34 slots per byte), and the empty-iteration behaviour of §6.
- **ReDoS, linear time.** `(a+)+$`, `(a|aa)*b`, `(a|a)*b`, `(a*)*b`, `(x+x+)+y`, `(\w+\s?)*$`,
  `^(([a-z])+.)+[A-Z]([a-z])+$`, `(.*a){20}` and the OWASP e-mail pattern, each on inputs of
  10,000 and 100,000 characters: every run finishes within `regex_budget`, and ten times the input
  costs at most eleven times the steps. `(a+)+$` on 100,001 bytes also finishes within the fixed
  budget of 40 steps per byte (it takes 26). The whole file runs in about a second.
- **Differential test** (`tests/std/regex_diff.py`, in `tests/run.sh`): 400 random patterns over
  the supported syntax, in the fragment where a backtracking matcher and a Pike VM agree by
  construction (no quantified sub-pattern can match the empty string, §6), with `^` and `$` at random
  places inside patterns and a fixed list such as `(?:^|a)b`, `(^a|b)*c` and `a(?:$|b)`, each with
  25 inputs (half
  sampled to match, some invalid UTF-8), compared with Python's `re.fullmatch` and `re.search`
  for status and every group's span, on the C and native backends. Larger sweeps (2,000 patterns,
  seeds 1–6) agree too. In one of them Python's own `re` ran for minutes on
  `(?:(?:(?:1+)+)+)+?$` and a 32-character input; the harness skips such records with a note.
- **Compile-time refusals** (same harness): a pattern from a local variable, from program
  arguments or from a function call is `error[CAP-CONST]`; a capture used as `string` is
  `error[CWE-20]`; constructing a `Regex` outside the module is refused (opaque).

## 8. Decisions for David

1. **Runtime patterns.** v0.1 offers none: every pattern is program text. If some program needs a
   pattern from configuration, the proposal is a separate `regex_compile_checked(Tainted, ...)`
   with the same bounds and a smaller syntax, behind an explicit capability. Not built.
2. **Compile-time validation.** The compiler checks that a pattern is program text, but whether
   it is a *valid* pattern is found when `regex_compile` runs (it returns `none`). Checking the
   pattern's syntax and bounds in the compiler, so that an invalid literal is a compile error,
   would need the checker to know about `std/regex` (or a general "constant-evaluated validator"
   feature). Proposed as follow-up.
3. **Syntax subset** (§2, §6): in particular the strict class syntax, ASCII `\d \w \s`, and `$`
   as end of input only. Named groups, `(?i)` and `\b` are the likely next additions.
