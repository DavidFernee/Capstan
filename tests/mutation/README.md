# Compiler mutation testing: the known-survivors ratchet

The nightly `--full` run builds 24 mutants of the compiler, drawn from about 9,000 sites in
`ranges.cap`, `checker.cap`, `lexer.cap`, `parser.cap`, `codegen.cap`, `seachest_embed.cap`
and `seachest_pin.cap`, and runs the suite's oracles against each (`tests/mutate_compiler.py`,
`docs/TESTING.md`). Until 1 Dec 2026 any survivor failed the run. About a quarter of all
mutants survived, so the gate almost never passed and told nobody anything new. The project
owner chose a ratchet instead (1 Dec 2026): known survivors in existing code are recorded, and
the list may only shrink.

## The seed: one sample a week

Until 9 Dec 2026 each night drew a fresh random sample, so each night met new survivors and a
failure could not be run again. The project owner chose a fixed weekly seed (9 Dec 2026):

- The gate's seed is the **ISO year and week in UTC**: `202650` for 2026-W50 (7 to 13 December
  2026). Every run of a week, on both Linux compilers, builds the same 24 mutants.
- `MUTATION_SEED=N` overrides it, to reproduce an earlier week or try a later one:
  `MUTATION_SEED=202650 tests/run.sh --full`, or directly
  `python3 -I tests/mutate_compiler.py 24 202650 compiler/ranges.cap ...`.
- The report's first line and its summary line name the seed, and `tests/run.sh` prints the
  first line with the result.
- The sample depends only on the seed and the sources. Sites are ordered by SHA-256 of the seed
  and the site's key (below), and the first 24 that compile are built. No random-number
  generator is involved, so Python's version does not matter, and an edit to the compiler
  changes the sample only where it changes a site's key.

A new week brings a new sample, and part of it will be survivors nobody has seen (7 to 10 of
the 24 in each of the four samples drawn on 9 December 2026). So the first run of a week fails
until they are dealt with: kill each with a test, or list it if it is pre-existing and
equivalent. To deal with them before the week starts, run the gate with the coming week's
seed. The samples of 2026-W50 to 2026-W53 were worked through this way on 9 December 2026.

One oracle depends on the machine: `tests/unit/native_path_names.py` runs native executables,
so it is an oracle on x86-64 Linux only, as in `tests/run.sh`. The nightly runs there. On
another machine a mutant that only that test kills is reported as a survivor.

## Files

- `known-survivors.txt`: mutants of **pre-existing** code that are known to survive, one per
  line, each with a note saying why: equivalent, or behaviour no test pins down yet.
- `baseline-sites.txt`: the frozen inventory of every mutation site in the compiler when the
  list was created. It decides what "pre-existing" means. **It is never regenerated**
  (`--write-baseline` refuses to overwrite it).

An entry is keyed so that it survives line drift: file, operator (`'==' -> '!='`, or
`deleted`), the site's rank among same-operator sites on its line, a hash of the line's
normalised text (whitespace collapsed, comments dropped) and a hash of the two normalised lines
on either side. Line numbers are not part of the key. Inserting or deleting code elsewhere does not
affect an entry. Editing the line, or a line within two of it, does.

## The gate

A campaign with the list fails when:

1. **a sampled mutant survives that is not on the list.** The message is exact:
   - *pre-existing code* (its site is in `baseline-sites.txt`): kill it with a new test
     (preferred). Or, if it is equivalent or deliberately accepted, add the printed entry,
     with a note, **in a reviewed pull request**;
   - *new or changed code*: the change weakened the tests. Kill the mutant. It **may not** be
     listed (the tool refuses entries outside the baseline inventory);
2. **a listed mutant is killed.** Delete its entry in the pull request that killed it: the list
   only shrinks;
3. **the list has a problem.** This is checked before any mutant is built, and on every pull
   request by `tools/assurance/test_mutation_campaign.py`:
   - a *stale* entry is one whose site no longer exists because the code changed or was removed.
     The message says to delete it. If the changed code still has a surviving mutant, that
     mutant now counts as new code and must be killed;
   - an entry outside the baseline inventory is refused.

The sample size (24) and the two Linux compilers (gcc and clang) are unchanged. No coverage
floor or other threshold changed with this policy.

A campaign also stops, before building anything, if a target file is not a module that mutants
are built from or has no mutation sites. `tools/assurance/test_mutation_campaign.py`, run on
every pull request, fails if a file the gate names has gone, or if a mutation operator or one
of the functions named by a line-deletion pattern no longer matches any line of the gate's
modules. (By December 2026 `mark`, `rg_declare` and `bound` matched nothing: the first no
longer existed and every call of the others had moved inside a one-line `if`.)

## Notes in the list

A note says which kind of entry it is:

- `equivalent: <why>`: the mutant cannot change the compiler's verdict on any program, its
  diagnostics, or what a compiled program does, with the reason. (Two change only the text of
  the generated C.) These stay.
- `accepted: <why>`: the mutant does change behaviour, and no test can pin the present
  behaviour without pinning a defect. Each names the defect; fixing it removes the entry.

`seachest_embed.cap` and `seachest_pin.cap` joined the gate on 9 December 2026: until then they
were built into every mutant but never mutated. A mutant of the built-in copy is killed by
`tools/seachest/embed.py --check` on the mutant's own copy, and one of the pin table or the
pin check by `tests/unit/seachest_builtins_integrity.py`, which alters each of Seachest's files
in turn. Neither file is in the baseline inventory, so a surviving mutant of either can only be
killed, never listed.

## Commands

```sh
python3 -I tests/mutate_compiler.py --check-list                  # stale or invalid entries
python3 -I tests/mutate_compiler.py --key "checker.cap line 2126"  # entries for that line's sites
python3 -I tests/mutate_compiler.py --replay report.log           # re-run listed survivors
```

To add a pre-existing survivor, run `--key` with the description from the report, copy the
matching line into `known-survivors.txt`, and replace `<why it survives>` with the reason.
