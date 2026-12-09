# 9 Interfaces and impls

## 9.1 General

An interface names a set of method signatures. An impl supplies those methods for one type. A
type parameter constrained by an interface (§8.2) lets a generic declaration call them; this is
the only way in which the methods of an impl are called.

## 9.2 Interfaces

### Syntax

{{grammar: interface-declaration method-signature method-parameters}}

### Constraints

An interface shall be declared once. Its type parameters follow §8.2.

### Semantics

An interface declaration introduces an interface. Each method signature gives a method's name,
result type and parameters; the first parameter is the *receiver*.

## 9.3 Impls

### Syntax

{{grammar: impl-declaration impl-method}}

### Constraints

The identifier after `impl` shall name an interface, and the type arguments shall be as many
as the interface has type parameters.

The type after `for`, the *implementing type*, may be any type.

An impl shall define each method of the interface exactly once and shall define no other
method. Each method shall have the result type and parameter types of the interface's
signature, with the impl's type arguments substituted for the interface's type parameters, and
its first parameter shall have the implementing type.

A program shall not contain two impls of the same interface, with the same type arguments, for
the same implementing type.

An impl shall not be generic.

### Semantics

An impl declaration makes its methods the implementation of the interface, with those type
arguments, for the implementing type. The methods are functions (§7.2) that have no name a
program can write.

## 9.4 Calls through a constraint

### Constraints

In a generic declaration, in a method call `x.m(args)` (§13.4) whose object `x` has a type
parameter `T` as its type, exactly one of the constraints of `T` shall declare a method named
`m`. The arguments shall be assignable to that method's parameters after the receiver, and
the type of the call is the method's result type.

Outside a generic declaration, the methods of an impl cannot be called: the types `int`,
`bool`, `string`, lists, maps and enums do not acquire methods from an impl, and a struct
acquires none beyond its own (§7.4).

### Semantics

In each instance (§8.4), such a call is a call of the method `m` of the impl of that constraint
for the type argument that replaces `T`, with the value of `x` as the receiver. Which function
is called is therefore fixed for each instance before the program runs.

## 9.5 Examples

{{example: interfaces.cap}}

{{example: reject/interfaces_no_impl.cap}}
