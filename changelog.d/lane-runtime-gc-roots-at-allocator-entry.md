- C runtime collector: in an allocation predicted to start a collection (first allocation,
  stress mode, threshold), the collection takes its roots where the program called the
  allocator: the program's callee-saved registers, saved in the prologue of an entry frame before
  any allocator code runs, and the stack above a scan base set in a frame below it, so the result
  does not depend on the compiler's frame layout. The collector's own frames, whose spilled registers
  and locals could hold the address of an object the program had dropped, are no longer roots.
  Such a word kept a dropped 8 or 16 MiB buffer alive in about one run in a few hundred of the
  Shroud PNG budget test, at random, failing its 88 MiB budget (#1190); over 4,800 CI runs each,
  the runtime before the change had 15 such runs and the runtime after it none, with the usual
  peak unchanged. Both jmp_bufs the collector scans are cleared before setjmp, which leaves part
  of one unwritten. Other collections scan as before. Every allocation pays for the prediction
  (about 16 instructions): +8% instructions on bench/alloc, +1.5% on bench/strings. New runtime unit tests: a word planted in
  the collector's frame does not keep a dropped object, and a pointer held only in a callee-saved
  register when the program allocates does (with a control that clears the register).
