- C runtime collector: a collection that an allocation starts in the usual way (first
  allocation, stress mode, threshold) takes its roots where the program called the allocator: the
  program's callee-saved registers, spilled in the allocator's entry frame before any allocator
  code runs, and the stack above that frame. The collector's own frames, whose spilled registers
  and locals could hold the address of an object the program had dropped, are no longer roots.
  Such a word kept a dropped 8 or 16 MiB buffer alive in about one run in a few hundred of the
  Shroud PNG budget test, at random, failing its 88 MiB budget (#1190); over 4,800 CI runs each,
  the runtime before the change had 15 such runs and the runtime after it none, with the usual
  peak unchanged. Other collections scan as before. New runtime unit tests: a word planted in
  the collector's frame does not keep a dropped object, and a pointer held only in a callee-saved
  register when the program allocates does (with a control that clears the register).
