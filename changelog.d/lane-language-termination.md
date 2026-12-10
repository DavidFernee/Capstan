- Proposal (D16, CWE-835 and CWE-674): `docs/proposals/TERMINATION-V0.1.md` measures every loop and
  recursive call cycle in the repository and designs `decreases` measures, a range `for`, input-driven
  `while (let x = source(...))`, the progress analysis that checks them, call-graph components over
  the instantiated and defunctionalised program, and a native stack-depth bound. The census
  (`tools/termination/run.sh`, built from the compiler's own lexer and parser) finds 3,821 loops
  (3,448 provable with no annotation, 293 needing a measure or a small change, 80 unbounded as
  written; read by hand, 31 loops in all are input-driven) and 254 recursive components
  with 349 functions. Nothing in the compiler changes; ten decisions (T1 to T10) are open for David.
