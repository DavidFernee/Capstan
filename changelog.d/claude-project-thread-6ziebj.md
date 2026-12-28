- Anchor, in Schooner's pilot, is an editor now: several files with tabs, typing, undo, completion, an
  outline, find and replace, go to a name, rename, and one box for any file, name, line or command.
  Capstan's own compiler runs on the page and marks problems while you type. Its editing engine is
  `lib/anchor/`.
- An assistant's suggestion in Anchor goes to the compiler first, and can't be accepted if it brings a
  new problem. What is accepted stays marked until somebody has read it.
- Anchor offers functions as you type: the project's own, Capstan's built-in ones and the standard
  library's, each with how it is called and what it is for. After a dot it offers only what belongs to
  the thing before it. Choosing one adds its brackets and the import it needs, and while they are
  filled in Anchor shows what goes there. `tests/anchor-editor/known_test.py` checks the list against
  the compiler; after changing `lib/std`, run `python3 -I tools/anchor/library.py`.
- Anchor marks what is untrusted in the code, as the compiler's own checker sees it, and shows apart from
  the rest where the compiler makes such a value safe by itself. It needs a language server that answers
  `textDocument/semanticTokens/full` with the modifiers `untrusted` and `escaped`; until then nothing is marked.
- Anchor's Mend wraps the untrusted name a finding points at in `escape_html()`, and an answer the compiler refused
  can be sent back to the assistant with as many of the compiler's reasons as fit.
- Anchor has a visual designer: a Shroud screen shows as it will look beside its code, and parts can be
  added, moved, set and deleted there. Every such change is a small edit to the code, which stays the only
  copy. No project code is run to draw it.
