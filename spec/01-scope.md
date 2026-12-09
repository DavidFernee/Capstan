# 1 Scope

This document specifies the form and meaning of programs written in the stable core of the
Capstan programming language. It specifies:

- the representation of source text and its division into tokens (§5);
- the syntax of programs (§5 to §13, collected in §A);
- the types of the core language and the values they have (§6);
- declarations: functions, constants, structs and their methods, and enums (§7); generic
  declarations (§8); interfaces and their implementations (§9); the `Result` convention and the
  `?` operator (§10); function types and closures (§11);
- statements, including definite initialisation and pattern matching (§12);
- expressions, their operators, the order in which they are evaluated and the arithmetic of
  integers (§13);
- the built-in operations of the core types (§14);
- how a program starts, finishes and stops, and every condition under which it stops (§15, §B).

This document does not specify:

- the features listed on the page [Not yet stable](not-yet-stable.md), among them text that is
  escaped for an output context, untrusted input, input and output, modules, authorisation and
  the standard library. Where the syntax of such a feature appears in the grammar it is marked,
  and its meaning is not given;
- the mechanism by which programs are translated, the form of diagnostic messages, or the
  resources a program may use, except for the limits and choices that §C requires an
  implementation to document.

NOTE This document is not a standard and has not been through any standardisation process. It
borrows the form of one because that form makes requirements testable.
