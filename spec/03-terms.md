# 3 Terms and definitions

## 3.1 Terms

For the purposes of this document, the following terms and definitions apply.

**3.1.1 program**
: one or more source files translated together, with exactly one entry point (§7.6).

**3.1.2 source file**
: a sequence of bytes (§5.1).

**3.1.3 implementation**
: a particular set of software that translates programs and supports their execution.

**3.1.4 diagnostic**
: a message, written by an implementation, that identifies a place in a program and a rule the
program violates there.

**3.1.5 constraint**
: a restriction on programs, stated under the heading *Constraints* or as a syntax rule, whose
violation an implementation is required to diagnose before the program runs (§4.2).

**3.1.6 reject**
: to issue at least one diagnostic for a program and not execute it.

**3.1.7 warning**
: a message that does not cause a program to be rejected.

**3.1.8 stop**
: the defined, immediate end of a program's execution because an operation could not be carried
out as specified (§15.3). Every stop has a *stop identifier* (§B).

**3.1.9 value**
: a member of a type (§6).

**3.1.10 object**
: a struct value's fields, a list's elements or a map's entries, held in storage that several
references may share (§6.6).

**3.1.11 reference**
: a value that designates an object.

**3.1.12 variable**
: a named location, introduced by a variable declaration, a parameter, a binding or a constant
declaration, that holds a value.

**3.1.13 scope**
: the part of a program in which a name refers to a given declaration.

**3.1.14 implementation-defined**
: left to the implementation, which is required to document its choice (§4.4, §C).

**3.1.15 implementation limit**
: a restriction on programs or on their execution that an implementation imposes and documents
(§C).

**3.1.16 byte**
: an integer from 0 to 255.

**3.1.17 instance**
: the declaration obtained from a generic declaration by replacing its type parameters with
types (§8.4).

## 3.2 Notation

**Requirements.** In this document:

- "shall" and "shall not" state a requirement on a program or on an implementation, as the
  sentence says;
- "may" states a permission;
- "is implementation-defined" states that an implementation makes a choice and documents it;
- "stops with" followed by a stop identifier states a requirement on execution: the program
  stops (§15.3) with that identifier.

Text marked NOTE or EXAMPLE, and every annex or page marked informative, is not normative.

**Clause structure.** A clause that specifies a language construct is divided into *Syntax*,
*Constraints*, *Semantics* and *Examples*. A program that violates a syntax rule or a constraint
is rejected. Semantics describe what a program that is not rejected does when it runs.

**Grammar.** The grammar is written in the following notation.

| Notation | Meaning |
|---|---|
| `name = definition ;` | a production: `name` is defined as `definition` |
| `'text'` or `"text"` | the bytes spelled `text` (lexical grammar) or the token spelled `text` (syntactic grammar) |
| `#xNN` | the byte with hexadecimal value `NN` |
| `a .. b` | any one byte from `a` to `b` inclusive |
| `a b` | `a` followed by `b` |
| `a \| b` | `a` or `b` |
| `a - b` | a byte that `a` allows and `b` does not |
| `[ a ]` | `a` or nothing |
| `{ a }` | `a` repeated zero or more times |
| `( a )` | `a`; parentheses group |
| `? text ?` | a definition given in words |

The lexical grammar (§A.1) describes how the bytes of a source file form tokens. The syntactic
grammar (§A.2 to §A.7) describes how tokens form a program; in it, a quoted terminal stands for
the keyword, punctuator or identifier with that spelling, and the names `identifier`,
`decimal-literal`, `hex-literal`, `character-literal` and `string-literal` stand for tokens of
those kinds. The syntactic grammar is ambiguous in a small number of places; §A.8 states how
each is resolved.

**Types in prose.** `T`, `U` and `E` stand for types; `T?` is the optional type of `T`.

**Integers in prose.** Arithmetic in the text of this document is ordinary integer arithmetic,
without overflow. *INT_MIN* is −2^63 (−9223372036854775808) and *INT_MAX* is 2^63 − 1
(9223372036854775807).
