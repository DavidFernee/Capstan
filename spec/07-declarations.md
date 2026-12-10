# 7 Declarations

## 7.1 Programs

### Syntax

{{grammar: program declaration}}

### Constraints

Each struct, enum, interface, function and constant of a program has a name. No two of them
declared in one source file shall have the same name, whatever their kinds. Declarations in
different source files are subject to the rules for programs of several source files, which are
not yet stable (see Semantics below).

No struct, enum, function or constant shall have the name of a built-in function. No struct,
enum, interface, type parameter, function, constant, parameter, variable or binding shall have
the name of a built-in type. §C.4 lists those names. A parameter, variable or binding of a
function type shall not have the name of a function or of a built-in function either (§11.3);
one of any other type may.

NOTE 1 The reference implementation reports a use of a built-in name as `CWE-694`.

NOTE 2 A built-in type name is reserved for every kind of declaration because the syntax reads
it as a type wherever a statement may begin. The name of a built-in function is not reserved
for a variable that is not of a function type: such a variable cannot be called, so a call of
the name is still the built-in function and the name alone is still the variable, and
reserving the names would make every built-in function added later invalidate the programs
that already use its name for a variable. This is a decision of the language, not an
omission.

### Semantics

A program is the declarations of its source files. The order of declarations in a source file
has no effect on their meaning, with one exception: the order of constant declarations
(§7.3). A function, struct, enum or interface may be used before the place where it is
declared.

A declaration is *private* to its source file unless it is marked `export`: a private
declaration cannot be referred to from another source file. `private`, which may be written
before a function or a constant, states the default. How a program is composed of several
source files is not yet stable, including which names declarations in different source files
may share; every other rule of this document is stated for a program of one source file.

NOTE The reference implementation lets a private name belong to its source file: another source
file may declare the same name privately, each file's uses mean its own declaration, and a
private name may not hide an exported one. `docs/SPEC.md` ("A private name belongs to its
file") describes it.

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

The type shall not be `void`. The expression shall be assignable to the type.

A constant is a *literal constant* if its type is `int` and its expression, parentheses
aside, is a decimal, hexadecimal or character literal, or `-` applied to such a literal whose
value is not *INT_MIN*; or if its type is `bool` and its expression, parentheses aside, is
`true` or `false`.

The expression of a constant shall not *reach* a constant that is not a literal constant and is
declared later in the program text, or the constant itself. An expression reaches the constants
it names, and those reached by the body of every function or method it calls, every closure it
creates (§11.2), and every function those bodies call or closures they create, and so on. A
call of a generic function or of an interface method calls the function that its type
arguments designate (§8, §9). A call of a function value is not followed: the closure's body
is counted where the closure is created.

A constant shall not be the target of an assignment (§12.3).

### Semantics

A constant is a variable whose scope is the whole program and whose value is set once. A
literal constant has its value from the start of the execution. Before the entry point is
called, the other constants are initialised in the order of their declarations, each by
evaluating its expression. An initialiser is an ordinary expression: it may call functions,
and it may stop. By the constraint above, every constant it reads already has its value.

A constant of a reference type always designates the same object; the object itself can be
changed through it (§6.6).

NOTE The rule is decided on the program as written, before it runs: a call that could reach a
later constant is a violation even if the execution never makes it. The reference
implementation reports the violation as `CWE-457`.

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

{{example: decl_constant_literal.cap}}

{{example: names_builtin_variable.cap}}

{{example: reject/decl_missing_return.cap}}

{{example: reject/decl_duplicate_name.cap}}

{{example: reject/decl_const_read_early.cap}}

{{example: reject/decl_builtin_type_name.cap}}

{{example: reject/decl_trailing_comma.cap}}

{{example: reject/decl_empty_lists.cap}}
