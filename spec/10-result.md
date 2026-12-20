# 10 `Result` and the `?` operator

## 10.1 General

The `?` operator propagates failure. It applies to values of a generic enum that the program
itself declares, named `Result`; there is no built-in `Result` type.

## 10.2 The `Result` enum

### Constraints

A program that uses `?` shall declare a generic enum named `Result` with two type parameters,
whose variants are `Ok`, with a payload of one field whose type is the first type parameter,
and `Err`, with a payload of one field whose type is the second:

```
enum Result<T, E> { Ok(T value), Err(E error) }
```

### Semantics

`Result` is an ordinary enum (§7.5, §8). Its values are created and matched like those of any
other.

## 10.3 The `?` operator

### Syntax

{{grammar: postfix-expression postfix-operator}}

### Constraints

The operand of `?` shall have a type `Result<T, E>`. The operator shall appear in the body of
a function, method or closure whose result type is `Result<U, E>` for the same `E`, for any
`U`. The type of `e?` is `T`.

`?` shall appear only in a variable declaration, an assignment, an expression statement, a
`return` statement or the condition of an `if` statement, and not in the condition or the
clauses of a `while` or `for` statement.

`?` shall not appear in the right-hand operand of `&&` or `||`.

Within the statement that contains it, nothing shall be evaluated before the operand of the
first `?` except literals, names, enum values without payload expressions, fields of those,
and `!` applied to those. In particular no call, arithmetic operator or index shall come
before it in the order of evaluation (§13.2).

NOTE The reference implementation reports violations of the constraints above as
`CAP-TRY`.

If `T` is an enum type (§7.5), `e?` shall not be an expression statement by itself: the
statement would discard the value `e?` takes out of `Ok` (§12.4). The reference implementation
reports a violation as `CWE-252`. If `T` is not an enum type, `e?;` is allowed and propagates
an `Err`.

### Semantics

`e?` evaluates `e`. If the value is `Ok(v)`, the value of `e?` is `v` and evaluation of the
enclosing statement continues. If the value is `Err(x)`, the enclosing function returns
`Err(x)`, as a value of its own result type, and nothing further of the statement is evaluated.

A statement may contain several `?` operators; they take effect in the order of evaluation.

NOTE The constraints make `?` equivalent to a rewriting of the statement in which the operand
is first stored in a new variable and a `match` (§12.7) either returns or continues. Nothing
that the program could observe is reordered by it.

## 10.4 Examples

{{example: result_try.cap}}

{{example: reject/result_try_order.cap}}
