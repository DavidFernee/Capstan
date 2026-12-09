# 4 Conformance

## 4.1 Conforming programs

A *conforming program* is a program that

- uses only the features specified in this document,
- satisfies every syntax rule and every constraint of this document, and
- declares an entry point (§7.6).

A conforming program may stop when it runs (§15.3). Whether a program stops is a property of an
execution, not of the program's conformance.

## 4.2 Conforming implementations

A *conforming implementation* shall:

- **accept** every conforming program that is within its implementation limits (§C.2), and
  execute it as §4.3 requires;
- **reject**, with at least one diagnostic, every program that violates a syntax rule or a
  constraint of this document, and shall not execute such a program, in whole or in part;
- **stop** the program, as §15.3 specifies and with the stop identifier this document gives,
  whenever the execution of a program reaches a condition that this document says stops the
  program;
- **document** every choice that this document calls implementation-defined and every
  implementation limit (§C).

A conforming implementation may:

- issue warnings for any program;
- reject a program that exceeds an implementation limit, with a diagnostic that says so;
- reject a program under a rule of a part of the language that is not yet stable (see
  [Not yet stable](not-yet-stable.md)), provided the diagnostic identifies that rule. §E.3 lists
  the rules of that kind that the reference implementation applies to programs written entirely
  in the stable core;
- omit a check, where it has established that the check cannot fail in any execution. Omitting
  a check shall not change the behaviour of any program.

A diagnostic shall identify the source file and the line of the violation. Its wording is
implementation-defined.

## 4.3 Defined behaviour

The stable core has no undefined behaviour. For every program, exactly one of the following
holds:

- the implementation rejects the program, and no part of it is executed; or
- the implementation accepts the program, and every execution of it proceeds as the *Semantics*
  of this document specify, step by step, until the execution **finishes** (§15.2) or **stops**
  (§15.3).

In particular, in an accepted program:

- every variable, field and element holds a value of its type from the moment it exists
  (§12.2, §13.9);
- every operation either yields the result this document gives or stops the program with the
  stop identifier this document gives; no operation yields an unspecified value, reads or
  writes storage outside the object it names, or continues after its precondition failed;
- the operands of every expression and the statements of every block are evaluated in the one
  order this document gives (§13.2).

An execution need not finish: a program may run for ever without stopping.

The behaviour of an accepted program may depend on the implementation only where this document
says that something is implementation-defined, and those places are listed in §C. They concern
the resources available to a program (the depth of calls, the amount of storage), the text of
messages and the status reported to the environment, never the result of an operation that
completes.

This clause makes a claim only about the features this document specifies, and only for
implementations that conform to it. It has one exception, an open issue in the initialisation
of constants (§7.3). §E records where the implementations in the repository are known to
deviate.

NOTE 1 "No undefined behaviour" is used in the sense of ISO/IEC 9899 (C): there is no construct
for which this document imposes no requirements. It does not mean that a program cannot fail;
it means that every failure is one of the stops of §B.

NOTE 2 This document states what an implementation shall do, not what has been proved about any
implementation. The repository's `docs/architecture/` directory records what is and is not
proved.

## 4.4 Implementation-defined behaviour and limits

Where this document says that a property is implementation-defined, an implementation shall
choose a behaviour within the bounds given and document it. An implementation shall document
each of its implementation limits. §C lists every implementation-defined property and every
limit this document allows, with the values of the reference implementation.

## 4.5 The reference implementation

This draft was verified against the Capstan repository at commit `042a197b`. "The reference
implementation" means the self-hosted compiler (`compiler/*.cap`) at that commit with its C
backend and the runtime `runtime/capstan_rt.h`. The repository contains two other
implementations: the compiler's native backend, and the stage 0 bootstrap translator
(`bootstrap/capstan0.py`). Stage 0 does not claim to conform: it performs no checking and exists
to build the compiler. Its executions of accepted programs are nevertheless compared with the
reference implementation's by the repository's tests, and §E.2 lists the differences found
while this draft was written.

Statements in this document were verified by reading the lexer, parser and checker, by the
repository's tests (§D), and by the examples in this document, each of which is compiled and
run by the test suite.
