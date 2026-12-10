# Termination v0.1: no infinite loop, no unbounded recursion

**Status:** adopted. David accepted T1 to T10 on 10 December 2026 (see "Decisions" at the end).
Section 2 is a measurement of `main` at 9f2a52c1 (10 December 2026); sections 3 to 8 are the design.
Implemented so far (section 12): the syntax (`decreases`, the range `for`) and the termination
report with its CI ratchet, T8 stages (1) and (2) without `while (let ...)`.
**Direction it answers:** D16 in `docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md` (PR #1044):
infinite loops (CWE-835) and unbounded recursion (CWE-674) become inexpressible, language-wide.
"Our design principle must always be to make vulnerabilities inexpressible." D16 asks first for a
measurement of how many loops and recursions need annotations; this is that measurement and the
design it leads to.
**Author:** Claude (review session, termination sub-agent).

## 1. What D16 asks, and what it does not give

D16(1): every loop and every recursion carries a compile-time termination argument.

- A `for` over a finite collection or an integer range is bounded.
- A `while` carries a `decreases` integer measure that is bounded below and strictly decreases on
  every iteration. The compiler's prover checks it, and refuses the program when it cannot.
- A recursive call-graph cycle (direct or mutual, including through closures, interface dispatch
  and generic instances) carries a `decreases` measure or recurses structurally on smaller data.

D16(2) and D16(3) add step budgets for message handlers and hop budgets for messages. They belong to
the concurrency plan and are not designed here. They matter here for one reason: termination is not
timeliness. A loop whose measure starts at 2^62 terminates, and so does a recursion 2^40 calls deep.
CWE-834 (excessive iteration) and stack exhaustion therefore stay open after D16(1) unless
something else bounds them. Section 7 deals with stack depth. Excessive iteration is the step
budget's job.

"Inexpressible" here means that the compiler refuses every program in which a loop or call cycle
has no termination argument it can check. It does not mean the compiler decides the halting
problem. The programmer supplies the argument (a measure) and the compiler checks it. Where the
compiler cannot check it, the program is refused, even when it would in fact terminate.

## 2. Measurement

### 2.1 Method

`tools/termination/census.cap` is a Capstan program that is built with the compiler's own lexer and
parser (`compiler/ast.cap`, `compiler/lexer.cap`, `compiler/parser.cap`), so it sees exactly the
syntax the compiler sees. For each file it prints one record for each loop, with a class, and one
record for each call. `tools/termination/census.py` joins the files into programs (a file and its
transitive imports, plus the compiler and the language server, which the Makefile builds by
concatenating files), builds call graphs and finds their strongly connected components.
`tools/termination/run.sh` does both; `--list CLASS` prints the members of one class with their
locations.

The census reads syntax only. It does not use the checker, so it resolves calls by name and does not
know types. Its loop classes are conservative in one direction: class **a** ("a measure is visible
and the existing kind of interval reasoning proves it") is claimed only when the syntax shows the
measure. Every class-c loop was then read by hand (section 2.4).

It ran over all 1,487 tracked `.cap` files: 1,436 parsed, and 51 are deliberately malformed
test inputs (`tests/diagnostics`, `tests/recovery`, `spec/examples/reject`). Running it takes
about one second.

### 2.2 Loops

There are only two loop forms: `while (c) B` and the C-style `for (init; c; step) B`. Spec §12.6
defines the `for` loop as a `while` with a step, so **a `for` can be unbounded in every way a `while`
can**. Examples: its bound reads `xs.len()` while the body pushes to `xs`; the body assigns the loop
variable; the step is zero or moves away from the bound; the condition does not mention the
variable. The repository has no `for` whose bound grows inside its own body. However, 883 `for`
loops are bounded only because no function they call grows the list whose length they read, and
nothing in the language guarantees that today.

| | a: automatic | b: annotation or small change | c: unbounded as written | total |
|---|---:|---:|---:|---:|
| `while` | 170 | 256 | 80 | 506 |
| `for` | 3,278 | 37 | 0 | 3,315 |
| **all loops** | 3,448 | 293 | 80 | 3,821 |

Classes and reasons, as the script reports them:

| loop | class | reason | count | meaning |
|---|---|---|---:|---|
| `for` | a | range | 2,371 | `for (int i = a; i < E; i += k)`, with literal k > 0. The body never assigns `i`, and nothing in `E` changes. |
| `for` | a | alias-proviso | 883 | As range, but `E` reads a list length and the body calls user code that might grow an alias of that list. The loop is bounded once the compiler has an effect fact for those calls (§4.4) or the loop is written in the range form (§3.2). |
| `for` | a | linear | 23 | `i + k < E`, and similar. |
| `for` | a | range-const-step | 1 | The step is a named constant. |
| `for` | b | step | 28 | Geometric steps (`len = len * 2`, `len / 2`) and `start += 2 * len`. All are provable from intervals once the prover reads these forms. |
| `for` | b | mutated | 8 | The body assigns the loop variable, for example `i += 1` to skip an argument. All are provable by the `while` analysis. |
| `for` | b | other | 1 | |
| `while` | a | measure | 154 | A guard conjunct `x < E` (or `>`, `<=`, `>=`). Every path through the body moves the local `x` toward `E` by at least 1, and `E` does not change. |
| `while` | a | linear | 8 | As measure, with `x + k < E`. |
| `while` | a | len-measure | 3 | `xs.len()` against a bound, where every path pushes or pops (or shortens a string). |
| `while` | a | alias-proviso | 5 | As for `for`. |
| `while` | b | cursor | 97 | Progress is made by a callee on a shared object: `while (!at(p, "}") && !is_eof(p)) { parse_stmt(p); }`. |
| `while` | b | true-cursor | 27 | `while (true)` left by `break` or `return`, with progress made through a shared object. Section 2.4 splits these. |
| `while` | b | true-exit | 2 | `while (true)` left by `break`, as a test of that form. |
| `while` | b | field-measure-with-calls | 5 | The measure is over a field (`lx.pos`), and the guard or body calls code that could reset it. |
| `while` | b | other | 125 | Everything else (section 2.4). |
| `while` | c | worklist | 33 | The guard reads the length of a list that the body grows. |
| `while` | c | fixpoint | 23 | The guard is a flag that the body sets. |
| `while` | c | input | 21 | The loop calls an input function (`read_line`, `read_bytes`, ...). |
| `while` | c | forever | 3 | `while (true)` with no way out except stopping the program. |

By area:

| area | `while` a | b | c | total | `for` a | b | total |
|---|---:|---:|---:|---:|---:|---:|---:|
| compiler | 31 | 63 | 10 | 104 | 594 | 2 | 596 |
| lib/hol | 15 | 16 | 12 | 43 | 421 | 2 | 423 |
| lib/native (runtime) | 17 | 40 | 5 | 62 | 75 | 0 | 75 |
| lib/shroud | 14 | 32 | 5 | 51 | 179 | 0 | 179 |
| lib/seachest | 5 | 7 | 7 | 19 | 384 | 10 | 394 |
| other lib/ | 22 | 32 | 0 | 54 | 250 | 0 | 250 |
| tools | 13 | 21 | 5 | 39 | 73 | 3 | 76 |
| tests | 21 | 26 | 23 | 70 | 471 | 19 | 490 |
| verification | 32 | 17 | 12 | 61 | 808 | 0 | 808 |
| examples, spec, bench | 0 | 2 | 1 | 3 | 23 | 1 | 24 |

### 2.3 Recursion

Calls are resolved three ways, so that the tables show what each kind of edge adds:

- **direct:** `f(...)` to a function named `f` in the same program;
- **method:** `x.m(...)` to every struct method `X__m` and every impl method `m` in the program (by
  name, because the census has no types);
- **value:** a call through a local holding a function value, to every function that contains a
  closure expression.

The census finds 7,373 functions and methods. The direct call graph has **254 recursive components
containing 349 functions**:

| kind | shape of the recursive calls | components | functions | what the compiler needs |
|---|---|---:|---:|---|
| self | fuel: a parameter ± a literal (`depth + 1`, `n - 1`) | 47 | 47 | Nothing new, if the guard is visible (`if (depth > 64) return`). |
| self | structural?: arguments are fields or elements of a parameter (`n.kids[i]`) | 79 | 79 | A depth parameter, or acyclic types (§5.3). |
| self | same-args: the call passes the caller's own parameters | 16 | 16 | See below. |
| self | other | 77 | 77 | An annotation. |
| mutual | fuel | 2 | 4 | `is_even`/`is_odd`. |
| mutual | structural? | 1 | 2 | |
| mutual | other | 32 | 124 | An annotation on each function in the cycle (lexicographic, §5.2). |
| **total** | | **254** | **349** | |

Method resolution by name adds 3 self-recursive components, in `lib/watch` and in tests. Function
values add 8 mutual and 13 self components, but these are artefacts of the name-based
over-approximation (section 5.1 explains why the checker's own resolution is exact).

The largest components are the compiler's AST walkers: the parser (12 functions, `parse_expr` and
its kin), the native backend's `nx_expr` (9), the checker's `check_expr` (8), and the C backend's
`gen_expr` (6). Then come `lib/hol` (`replay`, the kernel's term and type equality, the term
parser) and `lib/shroud/layout`'s `measure_*`. By area: compiler 96 components, `lib/hol` 78,
tests 33, `lib/shroud` 14, verification 15, other 18.

The 16 same-args components are of two kinds:

- 11 are in `tests/aldis` (`identity`, `store`, ...). Each ends with `fail(why); ... return
  identity(m, base);`. The recursive call cannot be reached, because `fail` calls `exit(1)`. It is
  there only because the "always returns" rule (§12.8) does not know that `exit` never returns.
  Treating `exit` as never returning (T9) removes them.
- 5 are genuinely recursive with no change of arguments. `parse_type` and `parse_decl` in the
  parser make progress in `p.pos`, and `html_feed` in the checker in a state machine's state. The
  other 2 are deliberate test programs (`tests/runtime/tail_recursion.cap`, `tests/watch`).

### 2.4 The unbounded loops, read by hand

Every class-c loop (80) and every `while (true)` loop (29) was read. Grouped by what the loop is
really doing:

| what it is | count | examples | treatment |
|---|---:|---|---|
| **Input-driven:** reads until end of input or deadline | 31 | 15 Seachest, Shackle and Shroud test harnesses (`while (true) { if (let line = read_line(...)) ...`); `tests/io` ×2 and `tests/native/escapes_agree.cap`; `tools/lsp.cap` `serve` and `rd_header_line`; `tests/watch/scenario.cap` (`w.next()`); in the runtime `rt_read_line`, `rt_dir_list`, `rt_host_wait`, `rt_display_receive`, `rt_net_wait`, `rt_tcp_receive`, `rt_udp_send`, `rt_udp_receive` (poll/`EINTR`/`EAGAIN` loops under a deadline); `lib/net/sealed.cap` `sealed_receive`; `tests/net/tcp_client.cap` `drain` | Input-driven loops (§3.3): the only unbounded waiting is the runtime's. |
| **Deliberate non-termination tests** | 3 | `tests/runtime/heap_limit.cap` and `spec/examples/stop_storage.cap` (exhaust the heap), `tests/helm/spin.cap` (pre-emption) | Become bounded loops with bounds large enough to reach the stop, or become rejection tests. |
| **Worklists and state-space search** | 19 | compiler import queue (`main.cap` `compile`), `lsp` and both native drivers (import queues, bounded by `MAX_IMPORT_FILES`); `charge_ast_nodes`, `uses_seachest_builtins` (AST stacks); `lb_shared`, `lb_served`, `check_labels` (graph search with a visited set); verification explorers `ccm_explore`, `cbr_explore`, `csg_explore`, `ctg_explore`, `scc_explore`, `pa_validate`, `gc_collect`, two CCAM worklists, and `ag_sealed_invoke` (an interpreter) | Bounded by a size-derived budget the code already has or can name (§3.4). |
| **Monotone fixpoints** | 3 | `lo_pairs`, `lo_summaries` (checker), `ag_fp_validate_budget` | A round bound derived from the size of the lattice (§3.4). |
| **Fresh-name search** | 5 | `fresh_var`, `fresh_name`, `k_variant`, `k_tm_string_in` (HOL), `uniquify_layout_ids` (Shroud) | Pigeonhole bound: at most `used + 1` candidates (§3.4). |
| **Pointer-chain walks** | 7 | `k_find` ×2 (union-find parents), `rt_dir_live` (authority chain), `rebinds_held`, `strip_forall`, `unfold`, `ccl_close` (descending a term) | Acyclic types or a depth bound (§5.3). |
| **Actually bounded; needs a measure written** | 22 | 12 "fill until long enough" loops (`while (out.len() < n) { ... an inner for pushes ... }` in the DRBG, KDA, MGF1, Keccak and ACVP tests, TTF, XKB, `rt_os_random_bytes`, `ag_pad`); 2 alignment loops (`while (x.len() % 8 != 0) x.push(0)`); `rt_read_file`, `rt_dir_read` (`max - total`); `utf8_decode_into`, `composite_outline`, `decimal_bits`; 3 cursor loops the heuristic took for input or a flag (`parse_infix` and the binder loop in `lib/hol/parse.cap`, `rd_body` in the LSP) | Annotation, or rewriting as a `for` over a computed count. |
| **`while (true)` cursor loops** | 19 | the lexer's string, HTML and interpolation scanners; `fmt`; `lsp` JSON whitespace; Shackle JSON; XKB; several tests | `decreases end - pos` with the progress idiom (§4.4). |

Class b, read by sampling, is dominated by these patterns:

- **Cursor loops (97 + 19).** Progress is made inside a callee on a shared cursor: the parser's
  `advance(p)`, the lexer's `lx.pos`, the HOL parser's `p.toks.pos`, the MP4, XKB and JSON readers.
  As written, many terminate only because a callee that fails to consume a token sets a failure
  flag or jumps to end of input. That fact is about the whole program; nothing in a loop shows it.
  This is the classic parser hang, and D16 exists to rule it out.
- **Shrinking or advancing other quantities.** `while (decls.len() > 0) decls.pop()`; `p =
  p.slice(0, p.len() - 1)`; `while (right != 0)` (Euclid); `while (m < v) m = m * 2 + 1`;
  alignment; nested scanners (`while (i < to) { while (...) i += 1; ... }`), where the outer measure
  decreases only because one of the inner loops must advance.
- **Loops that end only because a run-time check stops them.** For example `checker.cap:3082`,
  `while (hint.at(bar) != '|') { bar += 1; }`, terminates only because `hint` contains a `|`; if it
  did not, `at()` would stop the program. D16 does not accept a stop as a termination argument
  (§4.2, O3).

## 3. Surface syntax

### 3.1 `decreases`

```
while (i < n) decreases n - i { ... }
while (lo < hi && !found) decreases (hi - lo) { ... }
for (int k = p.len() - 1; k >= 0; k -= 1) { ... }        // inferred: k
int ackermann(int m, int n) decreases (m, n) { ... }     // lexicographic
Node parse_expr(Parser p, int depth) decreases MAX_NESTING - depth { ... }
fn(int) -> int f = |int n| -> int decreases n { ... };    // a closure in a cycle
```

- `decreases M` is placed after a loop's `)` or a function's parameter list, before the block. `M`
  is an `int` expression, or a parenthesised tuple of them compared lexicographically.
- In a loop, `M` may read locals in scope, parameters, constants, fields and `len()`. In a function
  it may read only the parameters and constants. It may call no user function: measures are
  evaluated by the prover, never at run time.
- `decreases` becomes a reserved word. On `main` it appears only in one comment in
  `compiler/ranges.cap`.
- The grammar changes are `while-statement = 'while' '(' expression ')' [ decreases-clause ]
  block`, and the same for `for-statement`, function declarations, impl methods, struct methods and
  closures with a block body.

**Inference (T1).** The clause is optional where the compiler can find the measure itself. Candidate
measures come from the guard's comparisons (`E - x`, `x - E`, `E - k - x`, `xs.len()`) and, for
recursion, from a parameter that the recursive calls pass as `p ± literal`. Each candidate is
checked exactly as a written one would be. The first candidate that is proved is used, and
`capstanc check --termination` lists it, so a reviewer sees every argument the compiler accepted.
The census suggests that inference covers 3,448 of 3,821 loops (90%) and 49 of 254 recursive
components with no change to the source.

### 3.2 Range `for` (T2)

```
for (int i in 0..xs.len()) { ... }       // the bound is evaluated once, at entry
for (int i in (n - 1)..=0 step -1) { ... }
```

The bound is evaluated once and the loop variable cannot be assigned, so the measure `bound - i` is
always valid. Nothing has to be known about the body: the 883 `for` loops that read a length and
call user code are bounded with no effect analysis. These loops are rewritten mechanically by
`tools/migrate`, which converts a `for` only when the census shows that the body never grows the
list. Where the body may grow it, the code needs review in any case. C-style `for` stays legal and is
checked like a `while`.

### 3.3 Input-driven iteration (T3)

```
while (let line = read_line(65536)) { ... }              // ends at end of input
while (let ev = w.next()) { ... }                        // Watch: ends when the scope closes
while (let part = tcp_receive(s, 4096, deadline)) { ... } // ends at end of stream or deadline
```

This mirrors `if (let x = e)`. The expression must be a call to an **input source**: a built-in
marked as one in the builtin table (`read_line`, `read_bytes`, `tcp_receive`, `udp_receive`,
`Watch.next`, and actor mailboxes when D2 lands). Each source returns `none` at end of input,
when its deadline passes, or when its scope closes. Each value it returns consumes external input
(at least one byte, one datagram or one event). The loop needs no measure, because its iteration
count is bounded by the input. Its body is checked like any other code, so each iteration
terminates.

This is the only unbounded iteration left in the language, and the only thing in it that is
unbounded is the runtime waiting for the outside world. A peer that sends forever keeps the loop
running. That is resource consumption (CWE-400), handled by deadlines, quotas and step budgets,
not an infinite loop in the program.

User functions that read input, such as the LSP's header reader, are not input sources in v0.1.
Instead they are restructured so that the source call is the loop's own condition, with the parsing
state kept in the body. T3 asks whether an `input` qualifier on user functions should come later.

The native runtime's own wait loops (`EINTR` retries, `poll` under a deadline, in `lib/native/rt.cap`)
are where these sources are implemented. They become one audited primitive, `rt_wait`, which is
listed in the build's AUDIT report as `trust()` is, rather than a dozen open `while (true)` loops.

### 3.4 Worklists, fixpoints and searches

The remaining class-c loops all have a size-derived bound that the code already has, or can name:

- Import queues are bounded by `MAX_IMPORT_FILES`, and the AST walks by `MAX_TOTAL_AST_NODES`.
  The budget objects already check these limits inside the loop. The rewrite makes the limit the
  loop's bound: `for (int step in 0..MAX_IMPORT_FILES) { if (qi >= queue.len()) { break; } ... }`.
- A search over a graph with a visited set: bounded by the number of nodes, or by an explicit state
  budget. The explorers in `verification/` already carry a budget and report when it is exhausted.
- A monotone fixpoint over a finite set of facts: bounded by the lattice's height × size. In
  practice: `for (int round in 0..facts_bound) { ... if (!grew) { break; } }`, followed by a typed
  "did not converge" outcome. The outcome is unreachable if the bound is right, but the code must
  still say what happens if it is not.
- Fresh-name search: at most `used.len() + 1` candidates (pigeonhole). The path that runs out of
  candidates is impossible but not provable by intervals. It becomes an explicit stop, listed in the
  termination report as an unproved invariant (T6).
- An interpreter (`ag_sealed_invoke`): fuel. When the interpreted program runs out of fuel, the
  interpreter returns a typed outcome. Fuel is the general answer for any code that runs
  Turing-complete input.

## 4. How a measure is checked

### 4.1 Where

A new pass, `compiler/termination.cap`. It runs after checking, instantiation and
defunctionalisation (so it sees types, exact call targets and first-order code) and before code
generation. Both backends then compile the same accepted program.

It reuses `compiler/ranges.cap`: intervals for fixed variables (`range`, `learn`, `bound`), known
constants, and the safety predicates `arith_safe` and `bin_safe`. That module currently runs inside
code generation and is used only to remove run-time checks: "everything it cannot prove keeps its
check". Here a failure to prove becomes a refusal, so the prover becomes part of the trusted
argument for a security property. Its soundness argument (the header comment of `ranges.cap`) holds
unchanged, but it needs its own tests and, later, checkable certificates for the HOL kernel in
`lib/hol` (T10).

### 4.2 Loop obligations

For a loop with guard `c`, body `B`, step `s` (if any) and measure `M`:

- **O1, bounded below:** wherever `c` holds at the head of the loop, `M >= 0`. This is proved by
  intervals after `learn(c, true)`.
- **O2, decreasing:** on every path from the head of the loop back to the head (the end of `B`, or
  any `continue`, followed by `s` in a `for`), `M_after <= M_before - 1`.
- **O3, no stop in the argument:** each arithmetic operation that the decrease relies on is proved
  not to overflow (`arith_safe`). A loop that "terminates" only through an overflow or index stop is
  refused. This rules out `for (int i = 0; i >= 0; i += 1)` and `while (s.at(i) != '|') i += 1`.
- **O4, pure measure:** `M` calls nothing but `len`, `at` and arithmetic.

O2 is proved by a **progress analysis**. This is a new abstract domain beside the intervals, and it
is the one `tools/termination/census.cap` prototypes as `adv`. The measure is normalised to a
linear form `Σ cᵢ·vᵢ + Σ dⱼ·len(Lⱼ) + k`. Each statement maps to an interval of change for each
term:

- `x += e` and `x -= e` give the range of `e`;
- `push` and `insert` add 1 to the list's length, and `pop` and `remove_at` subtract 1;
- `s = s.slice(a, b)` sets `len(s)` to `b - a`;
- a branch takes the minimum over its arms;
- an inner loop must not move the outer measure the wrong way, and is otherwise summarised as 0
  unless it has its own proved effect;
- a call contributes its effect summary (§4.4).

`break` and `return` end paths that need no decrease. `continue` ends a path that does.

### 4.3 Recursion obligations

- Build the call graph of the instantiated, defunctionalised program (§5.1). Find its strongly
  connected components (Tarjan, iterative).
- Every function `f` in a component with a cycle has a measure `M_f` over its parameters, written or
  inferred. All the measures in one component have the same tuple length. A lexicographic tuple
  with a constant last component gives a *rank*. This handles the AST walkers, where `check_expr(e)`
  calls `check_call(e)` with the same node: `check_expr` has `decreases (MAX - depth, 1)`, and
  `check_call` has `(MAX - depth, 0)`.
- **R1:** at entry, `M_f >= 0` (componentwise, as in O1).
- **R2:** at each call site inside the component, `M_g(args) < M_f(params)` lexicographically,
  under the path condition at the call (intervals).
- **R3:** as O3. The decrease may not depend on a stop.

### 4.4 Effects across calls (needed by the cursor loops)

The cursor loops (116) and the 883 `for` loops that read a length need facts about what a call may
change. Two whole-program summaries are computed bottom-up over the components of the call graph,
iterating within a component to a fixpoint, with the same `MAX_ROUNDS` discipline as `ranges.cap`:

- **Field deltas:** for each int field reachable from a parameter (`Parser.pos`), the interval of
  change over every path to a return. Arbitrary assignment gives "any".
- **List growth:** which list fields or list types a call may grow or shrink. The analysis is
  type-based, refined by field where the list is reached through one.

Many cursor loops still fail with these summaries. For example, `advance(p)` does not move
`p.pos` at end of file, so its delta is `[0, 1]`, not `>= 1`. For those loops the migration uses an
explicit progress idiom that makes the decrease visible on the spot:

```
while (!at(p, "}") && !is_eof(p)) decreases p.toks.len() - p.pos {
    int before = p.pos;
    parse_stmt(p);
    if (p.pos <= before) { parse_fail(p, "no progress"); break; }   // the parser hang, now a diagnostic
}
```

The prover then needs only: `p.pos > before` on the path that continues (from the `if`), `before` is
fixed (as `ranges.cap` already treats such locals), and `p.toks` does not grow (list-growth
summary). The same idiom turns the lexer's, the formatter's and the MP4 reader's `while (true)`
scanners into checked loops.

### 4.5 Diagnostics

Both codes already exist in the atlas: CWE-835 for loops and CWE-674 for recursion. Each message
names the obligation that failed and the place where it failed:

```
f.cap:12: error[CWE-835]: while loop has no termination measure; add `decreases E`
    tried n - i: not decreasing on the path through `continue` at f.cap:15
    tried p.toks.len() - p.pos: the call to parse_stmt at f.cap:14 may leave p.pos unchanged
f.cap:20: error[CWE-835]: measure `n - i` is not proved >= 0 when the condition holds
f.cap:31: error[CWE-835]: the loop ends only by stopping the program (i += 1 at f.cap:33 may overflow)
checker.cap:100: error[CWE-674]: recursive cycle check_expr -> check_call -> check_expr has no measure
    check_expr calls check_call at checker.cap:230; add `decreases` to every function in the cycle
f.cap:40: error[CWE-674]: call to walk does not decrease its measure: (depth + 0) is not < (depth)
```

The suggestion engine is the census heuristic: candidate measures and the first path that breaks
each one. In `tests/cwe/atlas.py`, rows 835 and 674 move from "logic" (835: "undecidable") and
"runtime" (674) to "reject". Row 834 (excessive iteration) stays a design decision until step
budgets land.

## 5. The call graph

### 5.1 Closures, interfaces and generics are already first-order when the pass runs

- **Generics:** instantiation runs before checking (`checker.cap`, "instantiated, before any other
  check"). Each instance is its own function, so recursion through generic instances is ordinary
  recursion between instances. Polymorphic recursion that would generate unboundedly many instances
  is already refused at compile time (`MAX_GENERIC_DEPTH`, CWE-400).
- **Interfaces:** spec §9.1 says impl methods are called only through a constrained type parameter.
  After instantiation, every such call names one impl method. There is no dynamic dispatch to
  over-approximate.
- **Closures:** function types are defunctionalised before checking (docs/SPEC.md, "How it
  compiles"). Each function type becomes an enum with one variant per closure expression of that
  type, plus a dispatcher. A call through a function value is a call to the dispatcher, which calls
  every closure of the type. The graph is first-order. Its only over-approximation is that a
  dispatcher reaches every closure of its type, which is sound. This also covers Landin's knot (a
  closure that captures a struct reference and calls a function value stored in that struct): the
  knot is a cycle through the dispatcher, so it needs a measure like any other cycle.
- **Policies, routes and global initialisers** are nodes too. `authorize P(...)` is an edge to `P`.
- **Builtins** call no function values (`sort` takes no comparator). If one is ever added, it
  becomes an edge to its type's dispatcher.
- **Runtime-invoked entry points** (route handlers, Watch callbacks, future actor handlers) are
  separate activations, not calls. A cycle through the runtime (a handler that causes the same
  handler to be called again) is a message cycle. D16(3)'s hop budget bounds it; it is not a
  call-graph cycle.

### 5.2 Measures for components

A measure is written on each function in the component, or inferred where every recursive call
passes `param ± literal` with a guard. Mutual components use tuples with ranks (§4.3). 32 mutual
components (124 functions) need writing. Most are AST walkers, and they all take the same form
(§5.3).

### 5.3 Structural recursion, and why it is not free in Capstan

Structs are mutable references (spec §6.6). A `Node` can be pushed into its own `kids`, so "a field
of a parameter is smaller" is false in general, and structural recursion on `Node` is unsound as it
stands. The census marks 80 components "structural?": candidates only. Two sound routes are open
(T4):

- **(S1) Depth parameter (recommended for v0.1).** Walkers take `int depth` and refuse past a
  constant: `decreases MAX_DEPTH - depth`. The parser already bounds nesting at `MAX_NESTING` (1,000)
  through `enter(p)`, and several checker walkers already carry `depth` with a limit
  (`fixed_or_encoded`, `vis_type`). The bound is the same quantity the parser enforced, so for the
  compiler a limit can never be hit by an input the parser accepted.
- **(S2) Acyclic types (later).** A struct declared `acyclic` may have its reference fields, the
  ones that can reach its own type, set only in its `new` expression, so its values form a DAG by
  construction order. `HolTerm` already meets this: `left` and `right` are never assigned after
  construction. `depth(x)` then becomes a built-in ghost measure, and a field read is smaller. This
  fits `Frozen<T>` after 1.0. `Node` does not qualify (kids are pushed after creation and replaced
  by the instantiation pass).

## 6. Stage 0 and the backends

- **Stage 0 (`bootstrap/capstan0.py`).** It must parse and discard `decreases` clauses, and parse
  `while (let ...)` and the range `for`, translating them to Python. Stage 0 checks nothing and does
  not need to: stage 1 (the compiler, run under Python) compiles the compiler and checks its
  termination arguments, stage 2 checks them again, and the fixpoint comparison is unaffected,
  because measures produce no code. The compiler's own sources therefore have to be migrated before
  the rule becomes an error (they are the largest single item: 104 `while` loops, 596 `for` loops
  and 96 recursive components).
- **C backend (`codegen.cap`) and native backend (`native.cap`).** Measures are erased. Range `for`
  lowers to a C-style loop with a hidden, once-evaluated bound. `while (let ...)` lowers like
  `if (let ...)` inside a loop. No run-time cost and no change to the generated code for existing
  loops, so the C and native fixpoints are unaffected apart from the source changes of the migration.
- **`lib/native/rt.cap`** is Capstan and is checked like everything else. It has 62 `while` loops,
  9 of them input-driven waits, which go into the one audited `rt_wait` primitive (§3.3).
- **The C runtime (`runtime/capstan_rt.h`, `capstan_gc.h`)** and stage 0's Python are outside the
  checker. They are trusted code and are listed as such (§8).

## 7. Stack depth (CWE-674 in full)

CWE-674 is "uncontrolled recursion", and its practical harm is stack exhaustion. A terminating
recursion 2^40 calls deep still exhausts the stack. Today spec §15.3 makes that a stop: the
implementation stops with CWE-674 at an implementation-defined depth. To make it inexpressible
rather than a stop (T5):

- Every measure on a recursive component must have a **constant upper bound at entry to the
  component**, proved from the measure's form and the callers' arguments: `MAX_DEPTH - depth` with
  `depth >= 0` gives at most `MAX_DEPTH` nested calls. Fuel recursion over input sizes is bounded by
  the input limit (lengths are below 2^48), but that bound is far too large for a stack, so such
  recursions would have to switch to a depth parameter or become loops.
- The **native backend** knows each frame's size (capped at 8,192 words since
  `claude-native-frame-bound`). It computes the worst-case stack: the longest acyclic call path, with
  each component counted as its depth bound × its largest frame. It refuses a program whose stack
  exceeds the stack size. The guard-page stop then cannot be reached.
- The **C backend** cannot know frame sizes, so it keeps the guard-page stop. §15.3 says the stop is
  reachable only on that backend, and only through frame-size differences.

## 8. What would still leave CWE-835 or CWE-674 expressible

1. **An escape hatch.** Any `assume_terminates` or `diverges` would reopen both CWEs. Recommended:
   none (T7). The only unbounded construct is input-driven iteration (§3.3), and the runtime's wait
   primitive is audited like `trust()`. DESIGN-MAP's kernel-mode `diverges` for event loops is
   replaced by `while (let irq = ...)` on an interrupt source.
2. **Trusted code outside the checker:** the C runtime headers, stage 0, and the code generators'
   own emitted helpers. They are listed in the assurance register as trusted for termination and
   reviewed. Their loops are bounded by lengths.
3. **Prover unsoundness.** The risk is in list aliasing (two names for one list: the growth summary
   must be by type or by field, never by variable name), closures capturing references (a closure
   can change a captured object's fields: its effect summary includes them), and stops (O3). Each
   rule needs tests that a wrong program is refused, beside the tests that a right one is accepted.
4. **Termination is not timeliness.** A measure of 2^62 is a valid argument (CWE-834). Step budgets
   (D16(2)) bound time; section 7 bounds depth.
5. **Input-driven loops** run as long as input arrives. That is intended. Deadlines, quotas and
   step budgets bound it, and it is CWE-400 territory rather than CWE-835.
6. **Deadline-driven waits** rely on the monotonic clock advancing. A stalled clock is the runtime
   waiting, which is the one thing D16 leaves unbounded.
7. **Message cycles** between handlers: D16(3) hop budgets.
8. **The "always returns" rule (§12.8)** currently accepts `while (true)` with no `break` as
   returning. Under D16 no such loop exists. The rule loses that case and gains calls to `exit`
   (T9).

## 9. Decisions for David

| | question | recommendation |
|---|---|---|
| **T1** | Infer measures for loops and fuel recursion where the compiler can, or require them written everywhere? | **Infer**, and print every inferred measure with `capstanc check --termination`. Explicit annotations then appear only where a reader needs them: 3,448 of 3,821 loops need no change. |
| **T2** | Add the range `for (int i in a..b)` with a once-evaluated bound? | **Yes.** It bounds 883 loops with no effect analysis, reads better, and is the form D16 names ("`for` over a finite collection or range"). C-style `for` stays legal and is checked like `while`. |
| **T3** | Input-driven iteration: `while (let x = source(...))` with built-in sources only, or also user functions marked `input`? | **Built-in sources only in v0.1.** An `input` qualifier needs its own rule (every path returning a value has consumed input). Revisit when actors land. |
| **T4** | Structural recursion: depth parameters now, or acyclic types first? | **Depth parameters now (S1)**, acyclic types (S2) with `Frozen<T>`. S1 also gives T5's stack bound. |
| **T5** | Require a constant depth bound on every recursive component, so that the native backend refuses programs that could exhaust the stack? | **Yes, for the native backend.** The C backend keeps the guard-page stop, documented as backend-specific. |
| **T6** | Where a bound is right but not provable by intervals (fresh-name pigeonhole, fixpoint rounds), may the impossible path be an explicit stop? | **Yes, listed in the termination report as an unproved invariant**, as `trust()` is listed. Where the caller can act (budget exhausted), it is a typed outcome instead. |
| **T7** | Any escape hatch (`assume_terminates`, `diverges`)? | **None.** One audited runtime wait primitive. |
| **T8** | Rollout. | (1) Syntax, stage 0, range `for`, `while (let ...)`, with no rule enforced yet. (2) The pass reports under a flag, and CI tracks the census numbers as a ratchet that may only fall. (3) Migrate in lanes: compiler, runtime, libraries, tools, tests and verification, with deliberate infinite-loop tests turned into rejection tests. (4) Make it an error by default, update `spec/` and the atlas rows. (5) Stack bound on the native backend. |
| **T9** | Treat `exit()` as never returning in the "always returns" rule? | **Yes.** This removes the 11 unreachable self-calls in `tests/aldis`, and the rule loses its `while (true)` case. |
| **T10** | Should the progress analysis emit certificates for the HOL kernel? | **Later.** Design the analysis so that each proved obligation records its intervals and path, which makes this possible. |

## 10. What changes in `spec/` and `docs/SPEC.md` (when implemented)

Loops, functions and closures are in the stable-core specification, so the pull request that makes
the rule an error also changes, in the same pull request:

- §12.6 (loops: `decreases`, range `for`, `while (let ...)`, the obligations O1 to O4 as
  constraints), §12.8 (always returns);
- §7.2 (function `decreases`), §11.2 (closures), §9.3 (impl methods), §8 (instances are separate
  functions for the rule);
- §15.3 (call depth, with section 7's split by backend), Annex B (stops), Annex C
  (implementation-defined depth), the grammar (`spec/grammar.ebnf`, Annex A) and the examples:
  `stop_call_depth.cap` becomes a rejection example, and new examples are added for each form.

`docs/SPEC.md` and `docs/DESIGN-MAP.md` (kernel-mode "Termination" paragraph) follow through the
docs lane. Until David settles T1 to T10, none of this is written into `spec/`.

## 11. Reproducing the numbers

```
make bootstrap                      # build/capstanc
tools/termination/run.sh            # the tables of section 2
tools/termination/run.sh --list W:c:worklist   # members of one class (also L:b:step, R:direct, ...)
```

## Decisions (David, 10 December 2026)

All recommendations are adopted: T1 measures inferred where possible and every inferred measure printed; T2 add the range `for`; T3 built-in input sources only in v0.1; T4 structural recursion through depth parameters now, `acyclic` types later; T5 a constant depth bound per recursive component, enforced on the native backend; T6 a right but unprovable bound may end in an explicit stop, listed in a report like `trust()` or as a typed outcome; T7 no escape hatch; T8 the staged rollout in this document; T9 `exit()` never returns for the always-returns rule; T10 certificates for the HOL kernel later.

## 12. Implementation status

**Stages (1) and (2) of T8** (branch `lane/language/termination-syntax`):

- `decreases M` and `decreases (M1, M2, ...)` after a loop's `)` and after the parameters of a
  function, struct method or impl method (`compiler/parser.cap`; the measure hangs from the node's
  `dec` field, never from its `kids`, so no pass walks it as code). The checker resolves its names
  and requires each component to be an `int` that calls nothing (O4: CWE-835 on a loop, CWE-674 on
  a function). Interface signatures and closures take no measure yet.
- The range `for (int i in a..b)`: the parser lowers it to `{ int lo = a; int hi = b; for (int i =
  lo; i < hi; i += 1) B }` with hidden locals, and marks the `for` so that the checker refuses any
  assignment to `i`. Only an ascending step of 1 exists; `..=` and `step` (§3.2) do not yet.
- Stage 0 skips measures and translates the range `for`; the formatter lays out both; the
  language server needs no change (it is built from the compiler's front end).
- `compiler/termination.cap`, run by `capstanc check --termination`, reports every loop and
  recursive component: a range `for`; a loop no path of which returns to its head; a written or
  inferred measure that meets O1 to O3; or "unproved" with the obligation that failed. Recursion:
  Tarjan over the checked program's call graph (instances, impl methods, closures and dispatchers
  are ordinary functions by then); written measures on every function in a component, or, for a
  single function, one inferred from the guards at its recursive calls; R1 and R2 at every call.
  It is a stand-alone analysis (linear forms and an interval of change per term), not yet built on
  `compiler/ranges.cap`; aliasing is handled conservatively (any call may change any field or any
  list that is not a fresh local; a mutation through another name of the same type, or of a field
  with the same name, may change the measured one).
- **Limit of the ratchet:** it sees only the programs that check on their own. A loop or cycle in
  the 146 skipped programs (built by concatenation: Shroud, Aldis, Shackle and Seachest tests and
  their libraries) can become unproved, or new unproved code can be added there, without the
  ratchet noticing; so can generic code that only those programs instantiate. Covering them
  through their build manifests is a follow-up.
- Recursion obeys R3 as loops obey O3: an argument the callee's measure reads must be a constant,
  unchanged, a length plus a small constant, a local stepped by one toward a strict bound that
  holds at the call (`if (d < n) f(d + 1, n)`, not `d <= n`, not `d + 3`), or a local stepped by a
  small constant toward a bound of constants and lengths (`if (depth > 64) return ...;` before
  `f(depth + 2)`).
- Fresh local lists are judged by name, conservatively: a name is fresh only if every binding of
  it in the function is a new list, never passed, stored or assigned.
- Only code that is checked is reported: an instance of a generic function, not the generic body
  itself, so a generic function that nothing instantiates has no lines in the report.
- List effects follow spec §14.3: `push` adds one and `insert` adds one or stops; `pop` removes one
  only where the list is known not to be empty (from the condition, `len() > 0`), and otherwise
  may change nothing; `remove_at` counts as no decrease, since it lowers the length only until it
  stops the program (O3); `clear` may lower it by any amount. A write to a field `f`, by any name
  or through a list element, may change every measured path that passes through a field `f`.
  A step of one is exempt from the overflow check (O3) only against a strict bound that does not
  move (`i < n`, not `i <= n`).
- `tools/termination/ratchet.py` and `tools/termination/baseline.txt`: the CI ratchet, of three
  numbers that may only fall: unproved loops, unproved recursive components, and programs that do
  not check on their own (each listed; a newly skipped program fails the test). Today: 3,244
  loops (1,987 proved, 1,257 unproved) and 230 recursive components (38 proved, 192 unproved), in
  the 412 of 558 programs that check on their own. The largest unproved group is 895 `for` loops
  whose bound reads a list's length while the body calls user code (the alias proviso of §2.2),
  which the range `for` or the effect summaries of §4.4 remove.
- T9: the always-returns rule already treated a statement `exit(...)` as not returning. The 11
  unreachable self-calls in `tests/aldis` follow `fail(why)`, a user function that calls `exit`,
  so removing them needs either a rule for functions that never return or a change to the tests;
  those tests are built by concatenation and are not in the ratchet yet, so nothing was changed.
