- Tests for every lexer and parser mutant the compiler-mutation census found surviving: the ends of
  each Trojan Source character range and each byte of a comment word, files that begin like a
  byte-order mark, the token budget and nesting limits at and past their bounds, generic calls
  against comparisons, function-type detection, literal holes and escapes, and recovery from
  malformed character literals. Where a mutant could not change behaviour, the lexer and parser
  now do the same without the redundant test, so that the compiler-mutation gate no longer fails
  at random on lexer and parser code.
