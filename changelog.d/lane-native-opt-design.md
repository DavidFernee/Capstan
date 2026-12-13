- Native optimiser design (`docs/architecture/NATIVE-OPTIMISER-DESIGN.md`): an explicitly selected
  `capstanc native -O` mode whose SSA form is built only from validated CCAM v0.2-M and translated
  back to validated CCAM, a verifier and per-compile validation of every pass, stages O1 to O12
  (starting after RFC §21.3 step 3, per David's decision of 13 December to go through CCAM first),
  the invariants every pass keeps, and the questions still open. Not implemented.
