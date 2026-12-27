- Anchor, in Schooner's pilot, is an editor now: several files with tabs, typing, undo, completion, an
  outline, find and replace, go to a name, rename, and one box for any file, name, line or command.
  Capstan's own compiler runs on the page and marks problems while you type. Its editing engine is
  `lib/anchor/`.
- An assistant's suggestion in Anchor goes to the compiler first, and can't be accepted if it brings a
  new problem. What is accepted stays marked until somebody has read it.
