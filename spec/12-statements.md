# 12 Statements

## 12.1 Blocks

### Syntax

{{grammar: block statement simple-statement}}

### Semantics

A block executes its statements in order. A block is a scope: a variable declared in a block
is in scope from the end of its declaration to the end of the block.

Every body of an `if`, `while`, `for` or `match` statement is a block; the braces are required.

## 12.2 Variable declarations and definite initialisation

### Syntax

{{grammar: variable-declaration}}

### Constraints

A variable declaration shall have an initialiser. The reference implementation reports its
absence as `CWE-457`.

The type shall not be `void`, and the initialiser shall be assignable to it (§6.1).

The name shall not be the name of a variable, parameter or binding that is in scope at the
declaration, nor the name of a constant: a declaration cannot hide another. The reference
implementation reports the violation as `CAP-SHADOW`. Two blocks neither of which contains the
other may declare variables of the same name.

If the initialiser is a result (§12.4), the variable is subject to the constraint of §12.4 on
names that hold results.

### Semantics

A variable declaration evaluates the initialiser, creates a variable and stores the value in
it. The scope of the variable begins after the declaration, so the initialiser cannot refer to
the variable it initialises.

Every variable therefore holds a value of its type from the moment it exists. The same holds
for parameters (initialised by the call, §7.2), bindings (initialised by `if (let ...)`,
§12.5, and by `match`, §12.7), constants (§7.3), fields (initialised by `new`, §13.4) and
elements (which exist only once a value has been stored, §14.3 and §14.4). No expression can
read a variable, field or element that has not been given a value.

## 12.3 Assignment

### Syntax

{{grammar: assignment increment}}

### Constraints

The left-hand expression, the *target*, shall be

- the name of a variable, parameter or binding (not of a constant, and, in a closure body, not
  of a capture);
- a field access `e.f` (§13.4); or
- an index expression `e[i]` (§13.4).

If the target is a name and the right-hand expression of `=` is a result (§12.4), the name is
subject to the constraint of §12.4 on names that hold results. Assigning to a name does not
read it.

For `=`, the right-hand expression shall be assignable to the type of the target.

For `+=`, the target and the right-hand expression shall both have type `int` or both have
type `string`. For `-=` they shall both have type `int`. If the target of `+=` or `-=` is an
index expression `e[i]`, then `e` shall be built only from names, field accesses and index
expressions, and `i` and every index in `e` shall be a name or an integer literal.

`t++` and `t--` are `t += 1` and `t -= 1`, and are subject to the same constraints. They are
statements, not expressions.

### Semantics

`t = e` proceeds in this order:

1. if `t` is `a.f`, `a` is evaluated; if `t` is `a[i]`, `a` and then `i` are evaluated;
2. `e` is evaluated;
3. the value is stored in the variable `t`, in field `f` of the object, or in element `i` of
   the list. If `t` is `a[i]` and `i` is negative or not less than the length of the list at
   this moment, the program stops with `CWE-787`.

`t += e` and `t -= e` proceed in this order:

1. the operand expressions of `t` are evaluated, once, as in step 1 above;
2. the current value of `t` is read. If `t` is `a[i]` and `i` is out of range, the program
   stops with `CWE-125`;
3. `e` is evaluated;
4. the result of `+` or `-` applied to the value read and the value of `e` is computed (§13.6);
5. the result is stored, as in step 3 above.

NOTE In step 5 the index is checked again, because evaluating `e` may have shortened the list.

## 12.4 Expression statements

### Constraints

An expression used as a statement shall be a call: a function call, a call of a function
value, or a method call (§13.4).

A *result* is a value produced by a call of a function, method or function value, or by a `?`
expression (§10.3), whose type is or contains an enum type (§7.5), an instance of a generic enum
such as `Result<T, E>` (§8, §10) included, or an optional type `T?` whose `T` is one: a type
that is one of these, or a list or map type whose element type, or a struct type one of whose
fields' types, is or contains one (`List<Result<int, E>>`, a struct with a `Saved` field). An
enum declared `data enum` (not yet stable, `spec/not-yet-stable.md`) holds data rather than an
outcome: it is such a type only if the type of a field of one of its variants is or contains
one, as a struct is by its fields. What
the methods of lists and maps (§14.3, §14.4) return is an element, not a result. A function
type (§11) is not an enum type.

The value of the call shall not be a result: a result says how the call went, and the statement
would discard it unread. The same holds for a call in parentheses, and for the clauses of a
`for` statement (§12.6).

A variable, parameter or binding that is given a result shall, from the point where it is given
it, be read on every path before the result is lost. A name is given a result by its
declaration (§12.2), by an assignment with `=` (§12.3), by `if (let ...)` (§12.5), or as a
binding of a `case` (§12.7) whose type is an enum type or an optional one, of a `match` whose
subject is a result or a name that may hold one. A name is *read* when an expression evaluates
it, except as the target of `=`; a name of a struct, list or map type that holds a result is
read only as described below. On a path, the result is *lost* where the name is given another
value, where the scope of the name ends, where the function returns (a `?` that returns its
`Err` included, §10.3), or where a `break` or `continue` statement leaves the scope of the
name. A path through a `while` or `for` statement may repeat its body any number of times.

A result moves with the value that holds it, whatever its name: a name is also given a result
when it is given the value of a name that may, on some path to that point, hold one that has
not been read (`b = r;`, `r = r;`); a new value built from such a name or from a call that
produces a result (a struct value, an enum value, or a closure that captures such a name, §11);
the value of a call given such a closure, when its type can hold a function value; the value an
`if (let ...)` unwraps from such a name; an element or field taken out of such a name, by an
index expression, a field access, or the methods `pop`, `remove_at` and `get` (§14.3, §14.4);
or a `case` binding as above. A closure that holds a result is read when it is called or
otherwise evaluated.

A result stored into a field or an element of an object (`b.s = f()`, `xs[i] = f()`), or added
to a list or map by `push`, `set`, `insert` or `append` called on any path from a variable
(`w.xs.push(f())`), is given to the variable at the root of the object (`b`, `xs`, `w`). This
holds for a parameter's object too. Each function is responsible for the results it creates:
callers for those of the calls they make, callees for those of theirs. A result that a call in
the function produced, directly or through variables, copies, wrapping or taking (`p.push(f())`,
`T s = f(); p.push(s);`, `p.last = s`), shall be read in the function before it is stored into
a parameter's object, or the parameter shall be read after it (returned, for example). A value
that entered the function from outside (a parameter's value, or a closure's capture) is the
caller's, and storing it into a parameter's object asks nothing of the function
(`void put(Box b, Saved s) { b.s = s; }`). The value of a call is a result the function created,
whatever the callee does with its arguments (`p.push(id(s))` stores a new result; `p.push(new
Box{s: s})` stores the parameter's value).

A call given a result, or a value that holds one, together with another argument that can take
it may store the result there; the caller does not look into the callee. An argument *can take*
a result when its type can hold, at any depth (through lists, maps, optional types, struct fields
and the fields of enum variants), a type of result that the type of the first argument can hold
at any depth. So a callee that stores only a part of the argument (`q.push(b.s)`, or a value a
`match` takes out of it), or that wraps it first, is covered. An argument of a struct type can
take it in any field at that depth; an argument of any other type only in a list or map inside
it. The program is complete, so a value of a function type is taken to hold what any closure of
that type in the program captures (§11): it can take a result in the lists and maps those
closures capture, and, as the first argument, it holds the results they capture. The result is
then given:

- for an argument written as a path from a variable (`store(xs, f())`, `set(b, r)`, or `o` of an
  optional list type), to that variable, as if it had been stored into it;
- for an argument of a function type written as a path, to that variable and every variable
  that shares an object with it (the objects its closure captured, including those given to a
  call whose value is the function value, `storer(xs)`). Only a local variable given nothing but
  closures written in the function, none of which captured such an object, is given nothing;
- for a closure written in the call, to each of its captures that can take the result.

Any other argument that can take the result (`store(same(xs), f())`, `store(copy_of(xs), f())`,
`store(fresh(), f())`) may be a new value or a copy, so no name could be relied on to read it
afterwards: the call is refused, and the remedy is to bind the value to a name.

The caller shall then read those variables afterwards (`store(xs, f()); count(xs);`). A closure
created with a result and such a value both captured is treated the same way. A single argument
whose type has a list or map inside it that can take a result held in another
field of the same struct or variant, at any depth (a struct with a field `Saved s` and a field
`List<Saved> xs`, or a list of such structs), may have that result moved within it rather than
read, so passing it does not read it either: the result is given back to its variable. A list or
map whose elements are results is still read by passing it on. Such calls shall be statements of
their own, or part of one: in a condition, a `match` subject or the value of a `return`
statement the variable is not followed after the call, and the call is refused. A function that only inspects its arguments is refused in the same way; reading the
variable after the call is the remedy.

A variable of a list or map type that holds a result is *read* only when it is used whole: as an
argument of a call (except a parameter's object passed on to a function: the parameter, or a
closure's capture, itself, a variable that may share its object (an optional copy, and what `if
(let ...)` unwraps from one, included), a new value that holds it, or a closure that captured it; that reads nothing of what this function stored in it, so only
iterating over it, reading its fields or returning it reads it), as the value of a `return` statement, as a value stored or copied
(which moves the result, as above), or as a field of a new value.
Taking an element out of it does not read it, nor does calling a method of a list or map on any
path from it. A variable or parameter of a struct type is followed field by field: each of its
fields whose type is an obligation type is held on its own (a field of a struct type by its own
such fields, in turn), and the variable is read on a path when every one of them is read on that
path, or when the variable is used whole as above. A field of an enum type, or an optional one,
is read wherever it is evaluated (which moves its result, as a taken element is); a field of a
list or map type is read when it is used whole. Reading a field whose type is not an obligation
type (`b.n`) reads nothing. A list or map is also read by each of these
statements, when it ends because its condition is false, having taken every element; a `break`,
`return` or `?` that leaves the statement early leaves the variable unread on that path, so what
it still holds must be read there in some other way (passed on or returned, for example):

- `for (int i = 0; i < xs.len(); i += 1) B`, where on every path through `B` the expression
  `xs[i]` is evaluated before any `break`, `continue` or `return`, and `B` neither assigns to `i`
  nor changes `xs` (assigns to it or into it, or calls `push`, `pop`, `set`, `insert`, `append`,
  `clear`, `remove`, `remove_at` or `sort` on a path from it): it reads `xs`;
- the same form over a list `ks` declared once, as `List<K> ks = m.keys();`, and never changed,
  where on every path through `B` the expression `m.get(ks[i])` is evaluated in the same way and
  `B` changes neither `m` nor `ks`: it reads `m`;
- `while (q.len() > 0) B`, where on every path through `B` the expression `q.pop()` is evaluated
  in the same way and `B` changes `q` in no other way: it reads `q`;
- `for (int i = 0; i < w.f.len(); i += 1) B` over a list in a field of a variable `w` (a path of
  fields), where on every path through `B` the expression `w.f[i]` is evaluated in the same way
  and `B` neither assigns to `i` nor changes the list `w.f` (assigns to it, to anything above it
  such as `w`, or into it, or calls one of the methods above on it); other fields of `w` may
  change: it reads `w.f`.

In each form, the expression the body evaluates (`xs[i]`, `m.get(ks[i])`, `q.pop()` or
`w.f[i]`) takes an element, which is a result of its own and shall be read on every path through
`B`, before `B` ends or a `break`, `continue` or `return` leaves it, by the rules above: an
element of an enum type, or an optional one, wherever it is evaluated; an element of a list or
map type when it is used whole; an element of a struct type when each of its fields whose type
is an obligation type is read (`bs[i].s` and `bs[i].t`), or when it is used whole, for example
by being given to a variable (`Box b = bs[i];`, after which the variable holds it). Reading
another field of the element (`bs[i].n`), or calling a method of a list or map on it that reads
no element (`ll[i].len()`), reads nothing; if the element is not read, the statement does not
read the container.

No other loop reads a container: a counting `while` (`while (i < xs.len()) { ... i += 1; }`),
a take inside an inner loop of the body, which may run no times, and direct nested indexing
(`ll[i][j]` in an inner loop) do not; for the last, bind the inner list first
(`List<T> inner = ll[i];`) and iterate over it. A program that
needs one copies the element to a local in the canonical body, or passes the container whole to
a function.

On a list or map that may hold a result that has not been read, an operation that can drop an
element shall not be used unless the element was taken first: the expression statements
`xs.pop();` and `xs.remove_at(i);`, the method `m.remove(k)` (which yields only a `bool`)
wherever it appears, `xs.clear()`, an assignment `xs[i] = v`, and `m.set(k, v)`, which may
replace an entry. The element was taken first in these cases (the same index or key written the
same way):

- a declaration earlier in the same block takes it (`T old = xs[i];` or `T? old = m.get(k);`);
- a statement `if (let old = m.get(k)) { ... }` earlier in the same block takes it;
- the operation is in the first block of `if (let old = m.get(k))`;
- for `m.set(k, v)` only, the operation is in the first block of `if (!m.has(k))`, where nothing
  is replaced.

In each case nothing between the take (or the guard) and the operation shall change the
container through any name that shares it, pass it to a function, or assign a name the index or
key uses. The operation shall be the first that changes the container there, and shall not be
inside a loop that does not also contain the take or the guard. What was taken is then a result
of its own, by the rules above. `m.set(K, v)` also replaces nothing, and is allowed, when:

- `m` is a variable declared with `new Map<T>()` in the function, and is never assigned, shared
  with another name, or passed to a function before the set;
- every key ever stored in `m` is a constant (a literal or a named constant), and all of them
  differ;
- no set of `m` is inside a loop.

A computed key still needs one of the forms above. `xs.pop()` as an expression,
`xs.remove_at(i)` given to a name, and `xs.sort()` drop nothing. A container that holds no
unread result may be changed freely.

Names that share an object (`ys = xs`, `List<T> ys = b.xs`, `b.xs = xs`, `new Bag{xs: xs}`,
`outer.push(xs)`, and a variable of a function type given a closure that captured such a name,
or given another such variable) all hold what is stored into it. A result stored through one of them is
given to every name that shares the object by then, and each of them shall be read as above
and is subject to the operations above. When the store is inside a loop, every name that may
ever share the object counts. A parameter of a type that can hold a result may hold the caller's
unread results. So may a closure's capture, since a closure is a function of its captures. For
the operations above, such a parameter counts as holding them, so a function that clears or pops
a list it was given without reading it is refused. Passing a container whole to a function
otherwise remains a use of it.

A result given to a field or an element shall also not be replaced by the next statement of the
same block that touches the same field or element, when the statements between them are
declarations, assignments and expression statements that contain no call and do not read the
object.

There is no form of statement that discards a result; a program examines it with `match`
(§12.7), propagates it with `?` (§10.3), or passes it on. The reference implementation reports
a violation of these constraints as `CWE-252`, in every mode. If its analysis of a function
does not reach a fixed point, it refuses the function rather than guess.

### Semantics

The expression is evaluated and its value, if it has one, is discarded.

## 12.5 `if`

### Syntax

{{grammar: if-statement}}

### Constraints

Without `let`, the condition shall have type `bool`.

With `let`, the expression shall have an optional type `T?`. The identifier is a *binding* of
type `T`, subject to the constraint on names of §12.2, whose scope is the first block. If the
expression is a result (§12.4), so is the value the binding is given.

### Semantics

Without `let`: the condition is evaluated; if it is `true` the first block is executed,
otherwise the `else` part, if there is one.

With `let`: the expression is evaluated. If its value is not `none`, a variable for the binding
is created holding that value, and the first block is executed. Otherwise the `else` part, if
there is one, is executed.

`else if` is an `else` part that is itself an `if` statement.

## 12.6 Loops

### Syntax

{{grammar: while-statement for-statement break-statement continue-statement}}

### Constraints

The condition of a `while` or `for` statement shall have type `bool`.

`break` and `continue` shall appear inside the block of a `while` or `for` statement.

### Semantics

`while (c) B` evaluates `c`; if it is `false` the statement is complete; otherwise it executes
`B` and repeats.

`for (init; c; step) B` executes `init` once, then behaves as `while (c)` with `B` followed by
`step`. The whole statement is a scope: a variable declared by `init` is in scope in `c`,
`step` and `B`, and nowhere else.

`break` completes the innermost enclosing loop. `continue` ends the current execution of the
innermost enclosing loop's block; in a `for` statement, `step` is then executed before the
condition is evaluated again.

## 12.7 `match`

### Syntax

{{grammar: match-statement case-clause else-clause}}

### Constraints

The subject, the expression after `match`, shall have an enum type (§7.5).

Each `case` shall name a variant of that enum, and no two cases shall name the same variant. A
case shall list as many identifiers as its variant's payload has fields. Each is a binding
with the type of the corresponding field, subject to the constraint on names of §12.2, whose
scope is the case's block.

**Exhaustiveness.** Every variant of the enum shall be named by a case, unless the statement
has an `else` clause. The reference implementation reports a violation as `CWE-478`.

The statement shall have at least one `case`: a `match` with only an `else` clause never
examines its subject, and would discard a result without examining it (§12.4). The reference
implementation reports a violation as `CWE-252`.

If the subject is a result or a name that may hold one, the bindings of its cases are subject to
the constraint of §12.4 on names that hold results.

### Semantics

The subject is evaluated once. If a case names the variant of its value, variables for that
case's bindings are created holding the payload's values, in order, and the case's block is
executed. Otherwise the block of the `else` clause is executed.

Exactly one block is executed. There is no fall-through from one case to the next.

## 12.8 `return`, and functions that always return

### Syntax

{{grammar: return-statement}}

### Constraints

The constraints on `return` are given with functions (§7.2) and closures (§11.2).

A statement *always returns* if it is

- a `return` statement;
- a block containing a statement that always returns;
- an `if` statement with an `else` part, both of whose branches always return;
- a `while` statement whose condition is the literal `true` and whose block contains no `break`
  that would complete it; or
- a `match` statement that satisfies §12.7 and each of whose blocks always returns.

NOTE This is a rule about the form of the program. A body that cannot in fact reach its end,
but does not have one of these forms, is rejected (§7.2).

### Semantics

`return e;` evaluates `e` and completes the call of the enclosing function, method or closure
with that value. `return;` completes it without a value.

## 12.9 Examples

{{example: stmt_control.cap}}

{{example: stmt_match.cap}}

{{example: stmt_assignment_order.cap}}

{{example: stmt_field_assignment_order.cap}}

{{example: reject/stmt_uninitialised.cap}}

{{example: reject/stmt_shadow.cap}}

{{example: reject/stmt_match_not_exhaustive.cap}}

{{example: reject/stmt_ignored_result.cap}}

{{example: reject/stmt_result_assigned.cap}}
