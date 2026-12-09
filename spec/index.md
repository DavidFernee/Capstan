# The Capstan Language Specification

Capstan is a security-first programming language: a program is either rejected by the compiler
or runs with every operation defined, and an operation that cannot be carried out safely stops
the program instead of corrupting it. This document specifies the stable core of the language,
the part that will not change before version 1.0, with the rigour of a language standard:
lexical structure, grammar, types, declarations, statements, expressions, integer arithmetic and
the conditions under which a program stops.

It is a working draft. Every rule in it was checked against the compiler and its tests at the
commit named below; its grammar and all of its examples are checked by the repository's test
suite, so they cannot drift from the implementation unnoticed. Features that are still being
designed are named, without rules, on the page [Not yet stable](not-yet-stable.md).

The language is built around one property, stated in §4.3: the stable core has no undefined
behaviour, so a program is either rejected, or every execution of it follows the semantics
given here until it finishes or stops. There is one known exception, an open defect that is
being fixed: a constant can be read before it has been initialised (§7.3, §E.1).
