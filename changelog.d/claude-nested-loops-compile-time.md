- The compiler's time to check nested loops no longer doubles with each level (CWE-407). The check
  that results are not ignored analysed an inner loop again for every pass over each loop around it,
  so 22 nested loops took about five seconds, and a small file nested deeper could hold the compiler
  or an editor's language server indefinitely. Each loop's analysis is now kept and looked up. What
  the compiler accepts and refuses is unchanged.
