# Compiler mutation testing: the known-survivors ratchet

The nightly `--full` run builds 24 mutants of the compiler, picked at random from about 3,670
sites in `ranges.cap`, `checker.cap`, `lexer.cap`, `parser.cap` and `codegen.cap`, and
runs the suite's oracles against each (`tests/mutate_compiler.py`, `docs/TESTING.md`). Until
1 Dec 2026 any survivor failed the run. About a quarter of all mutants survived, so the gate
almost never passed and told nobody anything new. The project owner chose a ratchet instead
(1 Dec 2026): known survivors in existing code are recorded, and the list may only shrink.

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

## Commands

```sh
python3 -I tests/mutate_compiler.py --check-list                  # stale or invalid entries
python3 -I tests/mutate_compiler.py --key "checker.cap line 2126"  # entries for that line's sites
python3 -I tests/mutate_compiler.py --replay report.log           # re-run listed survivors
```

To add a pre-existing survivor, run `--key` with the description from the report, copy the
matching line into `known-survivors.txt`, and replace `<why it survives>` with the reason.
