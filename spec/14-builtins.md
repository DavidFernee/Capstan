# 14 Built-in operations

## 14.1 General

This clause specifies the methods of the built-in types and the built-in functions of the
stable core. Each is called as §13.4 specifies; its arguments are evaluated first, in order.
A built-in method or function is not a value and cannot be redeclared (§7.1).

The number of arguments shall be the number given, and each argument shall be assignable to
the type given.

NOTE The examples in this document write their results with the built-in function `println`,
which is not part of the stable core (see [Not yet stable](not-yet-stable.md)). For the purpose
of the examples, `println(s)` with `s` of type `string` writes `s` and a line feed to the
program's standard output. Fixed text (a literal, a constant, `int_to_str()` of an `int`, or an
interpolated `int` or `bool`) is written as its bytes stand. Any part of `s` computed at run
time, which includes the value of a `string` variable, is written as `escape_log()` encodes it:
a control byte other than the line feed of a literal shows as `\x` and two hexadecimal digits
(a horizontal tab as `\x09`), and a backslash shows as two backslashes.

## 14.2 Methods of `string`

| Call | Result type | Result | Stops |
|---|---|---|---|
| `s.len()` | `int` | the length of `s` | |
| `s.at(i)` | `int` | byte `i` of `s`, counting from 0, as a value from 0 to 255 | with `CWE-125` unless 0 ≤ `i` < `s.len()` |
| `s.slice(a, b)` | `string` | the string of bytes `a` to `b` − 1 of `s`; empty if `a` equals `b` | with `CWE-125` unless 0 ≤ `a` ≤ `b` ≤ `s.len()` |

## 14.3 Methods of `List<T>`

`xs` is a list of length *n*.

| Call | Result type | Effect and result | Stops |
|---|---|---|---|
| `xs.len()` | `int` | *n* | |
| `xs.push(v)` | `void` | appends `v`: it becomes element *n* | |
| `xs.pop()` | `T?` | if *n* is 0, `none`; otherwise removes the last element and yields it | |
| `xs.insert(i, v)` | `void` | inserts `v` as element `i`; the elements from `i` on move up by one | with `CWE-787` unless 0 ≤ `i` ≤ *n* |
| `xs.remove_at(i)` | `T` | removes element `i` and yields it; later elements move down by one | with `CWE-125` unless 0 ≤ `i` < *n* |
| `xs.clear()` | `void` | removes every element | |
| `xs.sort()` | `void` | reorders the elements into ascending order | |

### Constraints

`sort` shall be called only on a `List<int>` or a `List<string>`.

### Semantics

`sort` orders integers by value. It orders strings by comparing them byte by byte, as values
from 0 to 255, at the first position where they differ; a string that is a proper prefix of
another comes first.

A method that changes a list changes the object: the change is seen through every reference
to the list (§6.6).

## 14.4 Methods of `Map<T>`

| Call | Result type | Effect and result |
|---|---|---|
| `m.has(k)` | `bool` | whether an entry with key `k` is present |
| `m.get(k)` | `T?` | the value of the entry with key `k`, or `none` if there is none |
| `m.set(k, v)` | `void` | if an entry with key `k` is present, replaces its value with `v`; otherwise adds the entry (`k`, `v`) after every other entry |
| `m.remove(k)` | `bool` | if an entry with key `k` is present, removes it and yields `true`; otherwise yields `false` |
| `m.keys()` | `List<string>` | a new list of the keys, in the order of the entries (§6.8) |

Keys are compared as strings are (§13.8). The list `keys` returns is independent of the map:
later changes to either do not affect the other.

## 14.5 Functions

| Call | Result type | Result | Stops |
|---|---|---|---|
| `int_to_str(i)` | `string` | the decimal digits of `i`, without leading zeros, preceded by `-` if `i` is negative | |
| `char_str(c)` | `string` | the string of length 1 whose byte is `c` | with `CWE-704` unless 0 ≤ `c` ≤ 255 |
| `wrapping_add(a, b)` | `int` | *a* + *b*, reduced modulo 2^64 into the range of `int` | |
| `wrapping_sub(a, b)` | `int` | *a* − *b*, reduced modulo 2^64 into the range of `int` | |
| `wrapping_mul(a, b)` | `int` | *a* × *b*, reduced modulo 2^64 into the range of `int` | |
| `wrapping_shl(a, n)` | `int` | *a* × 2^*n*, reduced modulo 2^64 into the range of `int` | with `CWE-1335` unless 0 ≤ `n` ≤ 63 |

"Reduced modulo 2^64 into the range of `int`" means: the unique integer in the range *INT_MIN*
to *INT_MAX* that differs from the exact result by a multiple of 2^64.

### Constraints

The second argument of `wrapping_shl` is subject to the constraint on literal shift counts of
§13.7.

## 14.6 Storage

### Semantics

Creating an object, a string or a function value, and adding an element or an entry, use
storage. An implementation shall stop the program with `CWE-400` when the storage in use by
the program would exceed the implementation's limit, and with `CWE-789` when a single string,
list or map would exceed the implementation's limit on the size of one. Both limits are
implementation-defined (§C.2). Storage that the program can no longer reach does not count
against the limit once the implementation has reclaimed it; when it is reclaimed is
implementation-defined and cannot be observed by the program otherwise.

## 14.7 Examples

{{example: builtins_string.cap}}

{{example: builtins_collections.cap}}

{{example: builtins_wrapping.cap}}
