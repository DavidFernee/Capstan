# Capstan AI exercises

Original exercises, written for Capstan AI (David, 27 December 2026: "Let's write our own programming
exercises"). Each directory holds `task.cap` (the source to continue), `test.cap` (what decides) and
`reference.capref`, one passing answer, kept under a name the training corpus does not read so that the
answers never become training data (`lib/ai/corpus.cap` also skips this directory).

`bin/capstan-ai exercises` scores Capstan AI on all of them; `tests/run.sh` checks that every
reference answer passes its tests, so each exercise is known to be solvable.

Capstan comes first. Exercises in other languages, on the subjects W3Schools covers, are to follow;
none are copied from anywhere.
