- Seachest's error state is process-wide: a new restricted builtin, `seachest_process_flags()`,
  keeps a word in each runtime whose bits are only ever set, so once any handle fails every
  handle, every key and every hash or password builtin in the process refuses (the builtins stop
  the program). Tested in the C and native builds.
