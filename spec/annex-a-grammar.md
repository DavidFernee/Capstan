# Annex A (normative) Grammar

## A.0 General

This annex collects the grammar. Its source is the file `spec/grammar.ebnf` in the repository,
which is reproduced here in full; the notation is defined in §3.2. Productions marked *not yet
stable* give the syntax of features this document does not specify (see
[Not yet stable](not-yet-stable.md)).

The grammar is checked by the repository's test suite (`tests/spec/grammar_test.py`): its
keyword and punctuator tables are compared with the lexer's, and a recogniser built from it
accepts the test programs the compiler's parser accepts and rejects those the lexer or parser
refuses. §A.9 says what that establishes and what it does not.

{{grammar-all}}

## A.8 Resolution of ambiguities

The syntactic grammar allows more than one derivation in the following places. In each, the
derivation is the one given here.

**A.8.1 Declaration or expression.** A `simple-statement` is a `variable-declaration` if it
begins with tokens that can be read as a `type` followed by an `identifier`: namely, if its
first token is an identifier and (a) that identifier is `int`, `bool`, `string` or `void`, or
(b) it is `List` or `Map` followed by `<`, or (c) it begins a `function-type` whose closing
`)` is followed by an `arrow`, or (d) it is followed by `<`, a sequence of tokens that satisfy
§A.8.2, the matching `>`, optionally `?`, and an identifier, or (e) it is followed by an
identifier, or by `?` and an identifier. Otherwise it is an assignment, an increment or an
expression.

**A.8.2 Type arguments or comparison.** In an expression, `identifier <` begins
`type-arguments` if and only if every token from that `<` to its matching `>` is `<`, `>`,
`,`, `?`, one of the identifiers `int`, `bool`, `string`, `void`, or an identifier that begins
with an upper-case letter `A` to `Z`; the matching `>` is found within 64 tokens; and the token
after the matching `>` is `(` or `.`. Otherwise `<` is the relational operator.

NOTE 1 So `f(a < b, c > (d))` is a call with two arguments, and `first<Text>(xs)` is a generic
call. A generic call whose type arguments include a type whose name begins with a lower-case
letter, other than the four named, cannot be written with explicit type arguments.

**A.8.3 Optional function results.** In `fn(...) -> T?`, the `?` belongs to `T`. The grammar
gives a `function-type` no `?` of its own.

**A.8.4 Closure bodies.** The body of a `closure-expression` that is not a block is the
longest `expression` that can be derived at that place: `|int x| x + 1` is a closure whose
body is `x + 1`. A closure whose `closure-parameters` are followed by `{` has a block body.

**A.8.5 Enum values.** `identifier . identifier` and `identifier . identifier arguments` are
derived as a `postfix-expression`; whether one is an enum value, a field access or a method
call is decided by §13.4, not by the grammar.

**A.8.6 Contextual words.** `interface` begins an `interface-declaration` only when followed by
an identifier and then `<` or `{`. `impl` begins an `impl-declaration` when followed by an
identifier. `export` marks a declaration when followed by an identifier or a keyword.
Otherwise these words are read as the result type of a function declaration. `open` begins a
`struct-modifiers` only when followed by `struct` or another `struct-modifier`, `extends` and
`offering` are read only in a `parent-clause`, and `as` begins a `parent-view` only when followed
by an identifier.

## A.9 What the grammar test establishes

The test establishes, at each commit, that:

- the grammar file is well formed: every production is defined once and used, the lexical part
  is regular, and the syntactic part has no left recursion;
- the grammar's keywords and punctuators are exactly the lexer's, each is used by the syntactic
  grammar, and every terminal of the syntactic grammar is a keyword, a punctuator or a
  contextual word;
- every program in the test corpus that the parser accepts can be derived from `program`
  (at the verified commit: 708 programs, the compiler's own source among them);
- every program in the corpus that the lexer or parser refuses, and a set of cases written for
  the purpose, cannot be derived (53 programs and 26 cases).

It does not establish that:

- the grammar and the parser agree on programs outside the corpus. The differences found while
  this document was written (trailing commas, a space in the arrow, empty lists) have been
  removed from the parser, but nothing shows that no other remains;
- the resolutions of §A.8 are the parser's: they were transcribed from `compiler/parser.cap`
  by reading it. The recogniser accepts a program if any derivation exists;
- the limits the parser applies by counting (§C.2) are respected: they are not part of the
  grammar;
- the hole of an interpolated string is delimited as §5.9 says: that rule is implemented by
  hand in the test's tokenizer, following the lexer.
