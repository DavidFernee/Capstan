# 7 Declarations

## 7.1 Programs

### Syntax

{{grammar: program declaration}}

### Constraints

Each struct, enum, interface, function and constant of a program has a name. No two of them
shall have the same name, whatever their kinds and whichever source files declare them.

No struct, enum, function or constant shall have the name of a built-in function, and no
struct, enum, interface or type parameter shall have the name of a built-in type. §C.4 lists
those names.

NOTE The reference implementation reports a use of a built-in name as `CWE-694`.

### Semantics

A program is the declarations of its source files. The order of declarations in a source file
has no effect on their meaning, with one exception: the order of constant declarations
(§7.3). A function, struct, enum or interface may be used before the place where it is
declared.

A declaration is *private* to its source file unless it is marked `export`: a private
declaration cannot be referred to from another source file. `private`, which may be written
before a function or a constant, states the default. How a program is composed of several
source files is not yet stable; every other rule of this document is stated for a program of
one source file.

## 7.2 Functions

### Syntax

{{grammar: function-declaration parameters parameter block}}

### Constraints

The parameters of a function shall have different names. A parameter's type shall not be
`void`.

If the result type is not `void`, the body shall *always return* (§12.8), and every `return`
statement in it shall have an expression assignable to the result type. If the result type is
`void`, no `return` statement in the body shall have an expression.

### Semantics

A function declaration introduces a function. Calling it (§13.4) creates a new variable for
each parameter, initialised with the corresponding argument, and executes the body. The call
completes when a `return` statement is executed, or, in a function whose result type is
`void`, when the end of the body is reached. The value of the call is the value of the
`return` statement's expression.

A parameter is a variable whose scope is the function body. Assigning to a parameter changes
that variable only; it has no effect on the caller's variables. If the parameter is a
reference, the object it designates is the one the caller passed (§6.6).

Functions may call themselves and each other without restriction. The depth of calls a program
may reach is an implementation limit (§15.3).

## 7.3 Constants

### Syntax

{{grammar: constant-declaration}}

### Constraints

The type shall not be `void`. The expression shall be assignable to the type. The expression
shall not refer to a constant declared later in the program text, or to the constant itself.

A constant shall not be the target of an assignment (§12.3).

### Semantics

A constant is a variable whose scope is the whole program and whose value is set once. Before
the entry point is called, the constants are initialised in the order of their declarations,
each by evaluating its expression. An initialiser is an ordinary expression: it may call
functions, and it may stop.

A constant of a reference type always designates the same object; the object itself can be
changed through it (§6.6).

**Open issue.** An initialiser can call a function that reads a constant declared later in the
program text, which has not been initialised when the function runs. This draft does not
specify that execution, and §4.3 does not apply to it: it is the one place in the stable core
where behaviour is not defined. A conforming program shall not do it. §E.1 records what the
reference implementation does.

## 7.4 Structs and methods

### Syntax

{{grammar: struct-declaration field-declaration method-declaration}}

### Constraints

The fields of a struct shall have different names. A field's type shall not be `void`.

The constraints on functions (§7.2) apply to each method. A method shall not declare a
parameter named `self`.

### Semantics

A struct declaration introduces a struct type whose objects have one variable for each field.
Objects are created by `new` (§13.4), which gives every field a value.

A method is a function with one additional parameter that precedes those written: `self`, of
the struct's type, which receives the object on which the method is called (§13.4). In a
generic struct, the type of `self` is the struct applied to its own type parameters, and the
method is generic in them (§8).

Methods are not fields: a method cannot be read as a value, and two methods of one struct
shall have different names.

## 7.5 Enums

### Syntax

{{grammar: enum-declaration variant payload-field}}

### Constraints

An enum shall have at least one variant. The variants of an enum shall have different names. A
payload field's type shall not be `void`.

### Semantics

An enum declaration introduces an enum type with the variants listed. A variant written with a
parenthesised list has a *payload* of one value for each field listed; the names of payload
fields document the declaration and are not otherwise used. An enum none of whose variants has
a payload is a *simple enum*.

Values are created by enum value expressions (§13.4) and examined by `match` (§12.7).

## 7.6 The entry point

### Constraints

A program shall declare exactly one function named `main`, with no parameters and no type
parameters, and with result type `int` or `void`.

### Semantics

Execution of a program is specified in §15.

## 7.7 Examples

{{example: decl_functions.cap}}

{{example: decl_struct_methods.cap}}

{{example: decl_constants.cap}}

{{example: reject/decl_missing_return.cap}}

{{example: reject/decl_duplicate_name.cap}}
