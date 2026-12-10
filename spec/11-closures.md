# 11 Function types and closures

## 11.1 General

A closure expression creates a function value (§6.10). A function value can be stored, passed
and returned like any other value, and it can be called. It cannot be inspected in any other
way.

## 11.2 Closure expressions

### Syntax

{{grammar: closure-expression closure-parameters closure-parameter arrow}}

### Constraints

A closure expression shall appear in the body of a function or method, and not in the
initialiser of a constant.

The parameters of a closure shall have different names. Neither a parameter of a closure nor a
variable declared in its body shall have the name of a variable in scope at the closure
expression (§12.2).

The result type of a closure is the type written after its `arrow`, if there is one. Otherwise
the closure shall appear where a value of a function type is required (as the initialiser of a
variable declaration, the right-hand side of an assignment, the expression of a `return`
statement or an argument of a call), and its result type is the result type of that function
type.

If the body is an expression, it shall be assignable to the result type. If the body is a
block, it is subject to the constraints on a function body with that result type (§7.2).

The type of a closure expression is `fn(P1, ..., Pn) -> R`, where `P1` to `Pn` are the types
of its parameters and `R` is its result type.

A closure body may refer to the variables in scope at the closure expression; these are its
*captures*. A closure body shall not assign to a capture.

### Semantics

A body that is an expression is equivalent to a block that returns that expression. The body
extends as far as the grammar allows (§A.8).

Evaluating a closure expression creates a function value. It copies the value of each capture
at that moment into the function value. Later assignments to the captured variable do not
affect the function value. A capture that is a reference designates the same object as the
variable did, so changes to that object are seen by the closure body and changes made by the
closure body are seen outside it (§6.6).

## 11.3 Calling a function value

### Constraints

In a call `f(args)` (§13.4) where `f` is a variable or parameter of a function type, the
arguments shall be as many as the type has parameters and assignable to them. The type of the
call is the result type.

A parameter of a function or of a closure, a variable, or a binding of `if (let ...)` or of
`match`, whose type is a function type, shall not have the name of a function (§7.2), generic
or not, or of a built-in function (§C.4). The reference implementation reports the violation as
`CWE-694`.

A function value shall not be an operand of `==` or `!=` or the subject of `match`. The name
of a declared function is not an expression: there is no conversion from a function (§7.2) to
a function value.

NOTE 1 The reference implementation reports violations of the other constraints of this clause
as `CAP-CLOSURE`.

NOTE 2 A call `name(args)` calls a variable of that name if one is in scope (§13.4). Without the
rule on names, a variable could take the place of a function or a built-in function, for the
rest of a block or, as a parameter, at the caller's choice.

### Semantics

Calling a function value evaluates the arguments (§13.2), creates the closure's parameters
initialised with them and variables for its captures initialised with the copied values, and
executes the closure body as a function body.

A call calls a variable or parameter directly: a function value held in a field or an element
is called by first storing it in a variable.

## 11.4 Examples

{{example: closures.cap}}

{{example: reject/closures_assign_capture.cap}}

{{example: reject/closures_shadow.cap}}

{{example: reject/closures_builtin_name.cap}}

{{example: reject/closures_function_name.cap}}
