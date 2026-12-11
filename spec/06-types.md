# 6 Types

## 6.1 General

### Syntax

{{grammar: type value-type list-type map-type named-type function-type type-arguments}}

### Constraints

A `named-type` shall name a struct (§7.4), an enum (§7.5) or, inside a generic declaration, one
of its type parameters (§8). If the struct or enum is generic, the type shall give its type
arguments (§8.3); otherwise it shall give none.

`void` shall appear only as the result type of a function, method or function type.

In `T?`, `T` shall not be an optional type or `void`. A function type cannot be made optional:
in `fn() -> int?` the `?` belongs to the result type.

The element type of a list type or map type shall not be an optional type or `void`.

### Semantics

Every expression has a type, determined before the program runs, and its value when evaluated
is a value of that type.

Two types are *the same type* if they are both `int`, both `bool`, both `string` or both
`void`; or both name the same struct or enum, with the same type arguments; or both are list
types, map types or optional types whose element types are the same; or both are function
types with the same number of parameters, the same parameter types in order and the same result
type.

A value of type `S` is *assignable* to a variable, parameter, field, element or result of type
`T` if `S` and `T` are the same type, or `T` is `S?`, or `T` is an optional type and the value
is `none` (§6.5). There is no other implicit conversion.

The values of struct types, list types and map types are references (§6.6), and so is a value
other than `none` of an optional type whose underlying type is one of those. All other values
are not references.

## 6.2 `int`

The values of `int` are the integers from *INT_MIN* to *INT_MAX*. The operations on `int` are
specified in §13.5 to §13.8 and §14.5.

## 6.3 `bool`

The values of `bool` are `true` and `false`. The operations on `bool` are `!`, `&&`, `||`,
`==` and `!=` (§13).

## 6.4 `string`

A value of `string` is a finite sequence of bytes. Strings are immutable: no operation changes
the bytes of a string value. The *length* of a string is its number of bytes. The operations on
`string` are `+` (§13.6), `==` and `!=` (§13.8), and the methods of §14.2.

NOTE A string is not required to be text in any encoding.

## 6.5 Optional types

### Semantics

The values of `T?` are the values of `T` and one further value, `none`. A value of `T` is
assignable to `T?` unchanged.

A value of an optional type cannot be used where its underlying type is required: it has no
fields, methods or operators. The only operations on it are assignment, passing and returning
it, and unwrapping it with `if (let ...)` (§12.5).

### Constraints

An expression of optional type shall not be an operand of a binary operator, the object of a
field access, method call or index, or the subject of `match`. The reference implementation
reports these violations as `CWE-476`.

## 6.6 Reference types

### Semantics

A value of a struct type, a list type or a map type is a reference to an object. Evaluating
`new` (§13.4) creates an object distinct from every other object and yields a reference to it.
Assignment, argument passing, returning a value, and storing a value in a field, list or map
copy the reference, not the object: afterwards both references designate the same object, and a
change made through one is observed through the other.

An object exists for as long as the program can reach it. There is no operation that destroys
an object, and no reference can designate anything other than an object of its type.

References cannot be compared with `==` or `!=` (§13.8).

## 6.7 List types

A value of `List<T>` is a reference to a *list*: a sequence of values of type `T`, numbered
from 0, whose length may change. `new List<T>()` creates an empty list, and `new List<T>(n, v)`
a list of `n` elements, each `v` (§13.4). The operations on lists
are indexing (§13.4), assignment to an element (§12.3) and the methods of §14.3.

## 6.8 Map types

A value of `Map<T>` is a reference to a *map*: a set of entries, each a key of type `string`
and a value of type `T`, with no two keys equal, in a definite order. `new Map<T>()` creates an
empty map. The operations on maps are the methods of §14.4.

The order of a map's entries is the order in which their keys were first added: setting the
value of a key that is present does not move its entry, and a key that is removed and added
again takes the last place.

## 6.9 Struct and enum types

A struct declaration (§7.4) introduces a struct type; an enum declaration (§7.5) introduces an
enum type. Two declarations introduce two different types, whatever their fields or variants.

A value of an enum type is one of its variants together with a value for each field of that
variant's payload. A value of an enum type that has a variant with a payload is immutable.

## 6.10 Function types

A value of the type `fn(P1, ..., Pn) -> R` is a *function value*: something that can be called
with arguments of types `P1` to `Pn` and yields a result of type `R`. Function values are
created only by closure expressions (§11).

## 6.11 Examples

{{example: types_optional.cap}}

{{example: types_reference.cap}}

{{example: reject/types_optional_unwrapped.cap}}
