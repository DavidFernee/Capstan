- HOL: the 32-bit word evaluators now work by inference alone, about ten times faster or
  more (ROTR on numerals from 6.4 s to 0.25 s). `bitw_eval` takes the operands' numerals
  apart bit by bit with no rewriting or numeral arithmetic. New proved theorems: `MOD _ 2` on
  numerals, `1 + 2 * n = BIT1 n`, `0 + 2 * n = BIT0 n`, `~(EXP 2 n = 0)`, and the steps for
  `DIV`, `MOD` and `*` by `EXP 2 n`, which the shift and modulo-2^32 evaluators use. The
  theorems' statements and their results are unchanged.
