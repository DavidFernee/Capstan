- **Changed: the independent proof checker rejects a line that does not read back as itself.**
  `lib/hol/replay.cap` split a line on spaces and dropped empty fields, so lines differing only in
  extra spaces were read alike, and only the serialiser's refusal of such names (pull request #1025)
  stopped a name with a space at either end being read as another name. The checker now rejects,
  where each line is first read, a line that begins or ends with a space, has two spaces together,
  or holds a control byte (0 to 31) or DEL (127). An empty line is still skipped and a `!` line is
  still rejected with its own text; `fields()` is unchanged. A line the checker reads is therefore
  exactly its fields joined by single spaces, so different lines never give the same fields. Fed
  by hand the line `M 2 v  x 1`, which it used to read as the variable `x`, it rejects the file.
  Every existing proof replays unchanged. Tests: `lib/hol/replay_names_tests.cap`.
