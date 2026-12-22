# 13 Expressions

## 13.1 Precedence and associativity

### Syntax

{{grammar: expression or-expression and-expression equality-expression relational-expression bit-or-expression bit-xor-expression bit-and-expression shift-expression shift-operator additive-expression multiplicative-expression unary-expression postfix-expression postfix-operator arguments primary-expression integer-literal}}

### Semantics

The grammar determines how operators group. From lowest to highest precedence:

| Level | Operators | Associativity |
|---|---|---|
| 1 | `\|\|` | left |
| 2 | `&&` | left |
| 3 | `==` `!=` | left |
| 4 | `<` `<=` `>` `>=` | left |
| 5 | `\|` | left |
| 6 | `^` | left |
| 7 | `&` | left |
| 8 | `<<` `>>` `>>>` | left |
| 9 | `+` `-` | left |
| 10 | `*` `/` `%` | left |
| 11 | unary `!` `-` `~` | operand to the right |
| 12 | postfix `.` `[ ]` `( )` `?` | operand to the left |

Parentheses group explicitly: `(e)` has the type and value of `e`.

### Constraints

The grouping of the operators of levels 5 to 8 with other operators shall be written with
parentheses: where an operand of a binary operator is itself a binary operation that is not
enclosed in parentheses, and either of the two operators is of levels 5 to 8, the two operators
shall be the same and shall be one of `&`, `|` and `^`.

NOTE 1 So `a | b | c` and `a & b & c` are allowed; `a & b == c`, `a | b & c`, `a << b << c`
and `a + b << c` are violations, and are written `(a & b) == c`, `a | (b & c)`,
`(a << b) << c` and `(a + b) << c`. The reference implementation reports the violation as
`CWE-783`.

NOTE 2 `a < b < c` groups as `(a < b) < c` and violates the constraints of §13.8, since
`a < b` has type `bool`.

## 13.2 Order of evaluation

### Semantics

Evaluation is strictly from left to right:

- the operands of a binary operator are evaluated left operand first, and the operator is
  applied after both (but see `&&` and `||`, §13.9);
- in a call, the arguments are evaluated in the order written, before the call; in a method
  call, the object is evaluated before the arguments;
- in an index expression `a[i]`, `a` is evaluated before `i`, and the index is checked after
  both;
- in a `new` expression and in an enum value expression, the field and payload expressions are
  evaluated in the order written;
- in an interpolated string, the holes are evaluated in the order written (§5.9);
- the order for assignments is given in §12.3.

Each operand is evaluated exactly once. The value of an operand is determined when it is
evaluated: a later operand that changes a variable or an object does not change the value of
an operand already evaluated.

A stop (§15.3) occurs at the point in this order at which its condition is evaluated;
everything earlier in the order has taken effect and nothing later is evaluated.

## 13.3 Literals and names

### Constraints

An identifier used as an expression shall be the name of a variable, parameter or binding in
scope, or of a constant.

`none` shall appear only where a value of an optional type is required.

### Semantics

A literal has the value given in §5.6 to §5.8. `true` and `false` are the values of `bool`.
`none` is the value of every optional type that is not a value of its underlying type (§6.5).
A name has the value its variable holds at the moment it is evaluated.

## 13.4 Postfix and primary expressions

### Syntax

{{grammar: new-expression field-initialiser}}

### Constraints

**Field access.** In `e.f`, `e` shall have a struct type and `f` shall be one of its fields.
The type of `e.f` is the field's type.

**Index.** In `e[i]`, `e` shall have a list type `List<T>` and `i` shall have type `int`. The
type of `e[i]` is `T`. A string is not indexed with `[ ]` (§14.2).

**Function call.** In `f(args)`, `f` shall be the name of a function (§7.2), a built-in
function (§14.5) or a variable or parameter of a function type (§11.3). If a variable,
parameter or binding of a function type named `f` is in scope, the call calls it; otherwise it
calls the function or built-in function named `f`, even where a variable of another type named
`f` is in scope. By §11.3 no name is both. There shall be as many arguments as
parameters, each assignable to its parameter's type. The type of the call is the function's
result type. A call whose result type is `void` shall appear only as an expression statement.
`f<types>(args)` is specified in §8.3.

**Method call.** In `e.m(args)`, either `e` has a struct type that declares a method `m`
(§7.4), and the arguments shall be as many as, and assignable to, the parameters written in
its declaration; or `e` has type `string`, a list type or a map type and `m` is one of the
methods of §14; or §9.4 applies.

**Struct creation.** In `new S{f1: e1, ...}`, `S` shall name a struct, with type arguments if
it is generic (§8.3). Every field of the struct shall be named exactly once, and each
expression shall be assignable to its field's type. The type of the expression is the struct
type. The reference implementation reports a missing field as `CWE-908`.

**List and map creation.** `new List<T>()`, `new List<T>(n, v)` and `new Map<T>()` have the
types written, which shall satisfy §6.1. In `new List<T>(n, v)`, `n` shall be of type `int` and
`v` shall be assignable to `T`.

**Enum values.** `E.V` and `E.V(e1, ...)`, where `E` names an enum and is not the name of a
variable in scope, are enum value expressions. `V` shall be a variant of `E`. If the variant
has a payload there shall be as many expressions as payload fields, each assignable to its
field's type; otherwise there shall be no parenthesised list. The type is the enum type; for a
generic enum see §8.3.

### Semantics

`e.f` evaluates `e` and yields the value of field `f` of the object it designates.

`e[i]` evaluates `e`, then `i`. If `i` is negative or not less than the length of the list,
the program stops with `CWE-125`. Otherwise the value is element `i`.

A function call evaluates its arguments and calls the function (§7.2); its value is the value
returned. A method call of a struct method evaluates the object, then the arguments, and calls
the method with `self` initialised with the object.

`new S{...}` evaluates the field expressions in the order written, then creates a new object
whose fields hold those values and yields a reference to it. `new List<T>()` and
`new Map<T>()` create a new, empty list or map.

`new List<T>(n, v)` evaluates `n`, then `v`. If `n` is negative, or a list of `n` elements would
exceed the implementation's limit on the size of one list (§14.6), the program stops with
`CWE-789`. Otherwise it creates a new list of `n` elements, each the value of `v`, and yields a
reference to it; when `T` is a reference type, every element refers to the same object.

An enum value expression evaluates the payload expressions in the order written and yields the
value of the variant with that payload.

## 13.5 Unary operators

### Constraints

The operand of `!` shall have type `bool`. The operands of unary `-` and `~` shall have type
`int`. The result has the operand's type.

### Semantics

`!e` is `true` if `e` is `false`, and `false` otherwise.

`-e` is the negation of `e`. If `e` is *INT_MIN*, the program stops with `CWE-190`.

`~e` is the value whose 64-bit two's-complement representation has every bit of `e`'s
inverted; that is, −`e` − 1.

## 13.6 Arithmetic operators

### Constraints

The operands of `-`, `*`, `/` and `%` shall have type `int`. The operands of `+` shall both
have type `int` or both have type `string`. The result has the type of the operands.

If the right operand of `/` or `%` is the integer literal `0`, the program is rejected. The
reference implementation reports this as `CWE-369`.

### Semantics

For `int` operands *a* and *b*, the result is computed exactly and then checked:

| Expression | Result | Stops |
|---|---|---|
| `a + b` | *a* + *b* | with `CWE-190` if the result is less than *INT_MIN* or greater than *INT_MAX* |
| `a - b` | *a* − *b* | with `CWE-191` if the result is less than *INT_MIN* or greater than *INT_MAX* |
| `a * b` | *a* × *b* | with `CWE-190` if the result is less than *INT_MIN* or greater than *INT_MAX* |
| `a / b` | the quotient of *a* by *b*, truncated toward zero | with `CWE-369` if *b* is 0; with `CWE-190` if *a* is *INT_MIN* and *b* is −1 |
| `a % b` | *a* − (*a* / *b*) × *b*, where / truncates toward zero | with `CWE-369` if *b* is 0 |

The remainder is zero or has the sign of *a*, and its magnitude is less than that of *b*.
`a % b` is 0 when *a* is *INT_MIN* and *b* is −1; it does not stop.

Integer arithmetic never wraps. The built-in functions of §14.5 compute modulo 2^64.

For `string` operands, `a + b` is the string consisting of the bytes of `a` followed by the
bytes of `b`.

## 13.7 Bitwise and shift operators

### Constraints

The operands of `&`, `|`, `^`, `<<`, `>>` and `>>>` shall have type `int`; the result has type
`int`. (For `bool` operands the reference implementation reports `CWE-480`.)

If the right operand of a shift operator is an integer literal whose value is less than 0 or
greater than 63, or the unary operator `-` applied to an integer literal other than 0, the
program is rejected. The reference
implementation reports this as `CWE-1335`.

`>>` is two, and `>>>` three, `>` tokens with nothing between them (§5.10).

### Semantics

`&`, `|` and `^` yield the value whose 64-bit two's-complement representation is, bit by bit,
the *and*, *or* or *exclusive or* of the operands' representations.

For each shift operator, if the right operand *n* is less than 0 or greater than 63, the
program stops with `CWE-1335`. Otherwise:

- `a << n` is *a* × 2^*n*. If that is less than *INT_MIN* or greater than *INT_MAX*, the
  program stops with `CWE-190`.
- `a >> n` is the greatest integer not greater than *a* / 2^*n* (an arithmetic shift: the sign
  is kept).
- `a >>> n` is the value obtained by shifting the 64-bit two's-complement representation of
  *a* right by *n* places, filling with zeros, and reading the result as two's complement.

## 13.8 Comparison operators

### Constraints

The operands of `<`, `<=`, `>` and `>=` shall have type `int`.

The operands of `==` and `!=` shall have the same type, which shall be `int`, `bool`,
`string` or a simple enum (§7.5). Values of struct, list, map, optional and function types,
and of enums with payloads, cannot be compared.

The result has type `bool`.

### Semantics

The relational operators compare integers. `==` is `true` for two integers that are equal, two
booleans that are the same, two strings of the same length with the same bytes in the same
order, or two values of a simple enum that are the same variant. `a != b` is `!(a == b)`.

## 13.9 Logical operators

### Constraints

The operands of `&&` and `||` shall have type `bool`; the result has type `bool`.

### Semantics

`a && b` evaluates `a`. If it is `false`, the result is `false` and `b` is not evaluated.
Otherwise the result is the value of `b`.

`a || b` evaluates `a`. If it is `true`, the result is `true` and `b` is not evaluated.
Otherwise the result is the value of `b`.

NOTE An operand that is not evaluated cannot stop the program.

## 13.10 Examples

{{example: expr_precedence.cap}}

{{example: expr_order.cap}}

{{example: expr_arithmetic.cap}}

{{example: expr_bitwise.cap}}

{{example: expr_short_circuit.cap}}

{{example: expr_list_filled.cap}}

{{example: stop_list_size.cap}}

{{example: reject/expr_bitwise_mixed.cap}}

{{example: reject/expr_compare_struct.cap}}
