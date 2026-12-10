# 8 Generics

## 8.1 General

A struct, an enum or a function may be *generic*: declared with type parameters, which stand
for types chosen where the declaration is used. Constants are not generic.

## 8.2 Type parameters

### Syntax

{{grammar: type-parameters type-parameter}}

### Constraints

A declaration shall have at most 8 type parameters, with different names.

Each type after the `:` of a type parameter shall name an interface (§9.2), with its type
arguments. These are the *constraints* of the type parameter.

A type parameter shall not be used with type arguments, as the type of a `new` expression, or
as the name of a called function.

### Semantics

The scope of a type parameter is the declaration that declares it, where it is a type. In a
generic struct, the type parameters are in scope in the fields and in the methods.

## 8.3 Type arguments

### Syntax

{{grammar: type-arguments}}

### Constraints

A use of a generic struct or generic enum as a type, and a `new` expression for a generic
struct, shall give as many type arguments as the declaration has type parameters. A
declaration that is not generic shall be used without type arguments.

A call of a generic function shall either give as many type arguments as the function has type
parameters, or give none; if it gives none, the type arguments are *inferred*: each type
parameter shall be determined, and determined consistently, by matching the declared types of
the function's parameters against the types of the call's arguments. The type that the call's
result is required to have takes no part in inference.

An enum value expression (§13.4) for a generic enum shall either give type arguments after the
enum's name or give none; if it gives none, each type parameter shall be determined by the
types of the payload expressions, or else by the type the expression is required to have,
where it is the initialiser of a variable declaration, the right-hand side of an assignment,
the expression of a `return` statement or an argument of a call.

Each type argument shall satisfy the constraints of its type parameter: for each constraint
`I<A...>`, there shall be an impl of `I<A...>`, after the type arguments have been substituted
in `A...`, for the type argument (§9.3).

### Semantics

In an expression, an identifier followed by `<` begins type arguments only under the condition
given in §A.8; otherwise `<` is the less-than operator.

## 8.4 Instances

### Constraints

The body of a generic declaration shall satisfy the constraints of this document when each type
parameter is taken to be a type about which nothing is known except its constraints: a value of
that type can be stored, passed, returned, placed in a list, map or optional, and given to the
methods of the type parameter's constraints (§9.4), and nothing else. This is checked once for
each generic declaration, whether or not the declaration is used.

Each instance shall also satisfy the constraints of this document as if it had been written
out with its type arguments in place of the type parameters.

The number of instances of one generic declaration, the number of instances in a program and
the depth to which type arguments are nested are subject to implementation limits (§C.2). A
generic declaration that would need an unbounded number of instances violates them.

### Semantics

Each use of a generic declaration with given type arguments denotes an *instance*: the
declaration with each type parameter replaced by the corresponding type argument. Two uses
with the same type arguments denote the same instance; uses with different type arguments
denote different, unrelated types or functions. An instance behaves in every respect as the
declaration written out by hand would.

## 8.5 Examples

{{example: generics.cap}}

{{example: reject/generics_not_inferred.cap}}

{{example: reject/generics_operator_on_parameter.cap}}
