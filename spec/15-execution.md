# 15 Program execution

## 15.1 Start

Execution of a program begins by initialising its constants, in the order of their
declarations (§7.3). It then calls the entry point, `main` (§7.6), with no arguments.

Before it initialises any constant, an implementation shall establish that the program runs with
address-space layout randomisation and with data execution prevention, and otherwise shall not
run the program. That is, it shall refuse to run when:

- the addresses of the program's code, data, stack or heap are not randomised for this
  execution, including when randomisation has been turned off for the process;
- any memory of the process is both writable and executable, or the stack is executable;
- any object loaded into the process, the program's own executable and every library included,
  permits memory that is both writable and executable or asks for an executable stack.
- a library could have run in the process before these conditions were established: where the
  system can be made to load a library into a program from its environment (a dynamic loader
  that honours a list of libraries to preload, for example), the program shall be one that such a
  library cannot reach, such as one with no dynamic loader.

No code of the program, and no library, runs before these conditions are established: only the
system's own start-up code. A program that is refused writes a diagnostic, which says how to fix
the environment, to its standard error stream and reports failure to
the environment with a status distinct from the status of every program that finishes with status
0. An implementation that cannot establish one of these conditions shall refuse to run. None of
the program has then been evaluated. How each condition is established is implementation-defined
(§C.1). No library is called by a program except one that meets these conditions; an
implementation facility that loads or calls a library shall refuse one that does not.

## 15.2 Finishing

A program *finishes* when the call of `main` completes. It reports a status to its environment:
the value returned, if the result type of `main` is `int`, and 0 if it is `void`. The status is
in the range 0 to 255: if `main` returns a value outside it, the program does not finish but
stops with `CWE-681` (§15.3, §B.2), because an environment that keeps only part of the value
could see a different status, such as 0 for 256. How a status is represented to the
environment is implementation-defined (§C.1).

## 15.3 Stops

A program *stops* when its execution reaches a condition that this document says stops the
program. Each stop has a stop identifier; §B lists them all, with their conditions.

When a program stops:

- no further part of the program is evaluated: no later operand, statement, function or
  initialiser;
- the operation that stopped has had no effect: no variable, field, element or entry has been
  changed by it;
- the implementation shall write a diagnostic to the program's standard error stream that
  contains the stop identifier, and shall report failure to the environment with a status that
  is distinct from the status of every program that finishes with status 0. The reference
  implementation's message has the form `file:line: runtime check failed: description
  [identifier prevented]`, and its status is 101.

A stop cannot be intercepted, resumed or observed by the program that stopped.

Two stops concern resources rather than the operation being evaluated:

- **Call depth.** An implementation shall stop the program with `CWE-674` when the depth of
  active calls exceeds what it can support. The depth at which this happens is
  implementation-defined (§C.2) and may vary between executions.
- **Storage.** See §14.6.

## 15.4 Examples

{{example: stop_overflow_add.cap}}

{{example: stop_overflow_sub.cap}}

{{example: stop_division_by_zero.cap}}

{{example: stop_index_read.cap}}

{{example: stop_index_write.cap}}

{{example: stop_shift_count.cap}}

{{example: stop_call_depth.cap}}

{{example: stop_storage.cap}}

{{example: stop_main_status.cap}}
