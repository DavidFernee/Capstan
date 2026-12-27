- **CCAM's JSON decoder exists** (`verification/ccam_decode.cap`, interface I02). It reads a program
  that nobody has checked under I02's ceilings and gives either the typed program or one refusal: a
  category and the offset of the first offending byte, in the contract's order. Tested against a
  second decoder on every vector group that I02 asks for and on generated documents; not proved.
