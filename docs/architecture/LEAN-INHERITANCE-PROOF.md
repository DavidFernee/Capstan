# What Lean proves about inheritance

`verification/lean/CapstanVerification/Inheritance.lean` models the rules of the inheritance design (`docs/proposals/INHERITANCE-V0.1.md`,
section 4) and proves the two statements its section 6, item 7 asks for. It was written against commit `5e17fe20` of that
document, with three rules made stricter while the feature was being built:

- returning `self` counts as not keeping it only in a method whose result is `Self`;
- `self as P`, and the result of a `Self` method called on `self`, are treated as `self` is;
- assigning to the parent inside a child is refused.

## The two statements

**`parent_is_private`.** Take any state an accepted program reaches, a guarding child in it, and any object above that child
in its chain of parents. Then:

- every reference to that object held in a variable, in a field or as the `self` of a method that may keep it was obtained
  by going past that very child, in code of the file that declares the child;
- the object is not in a value that has no name yet, so it cannot become the parent of anything else;
- no other object has it in the same place above it.

The reference the first point leaves out is the `self` of a running method that does not keep `self`. It ends with the
method.

**`types_are_exact`.** Every variable, field, `self` and parent holds an object that was made as exactly the class it is
declared with. So a child is never taken for its parent, and a parent never for a child.

## Each rule is needed

The model can run programs that break the rules. For each rule below there is a program that breaks it and reaches a state
where code that is not the child's holds the parent. By `not_exposed`, no accepted program does.

| Rule left out | Program |
|---|---|
| The parent is a new value (R6) | `needs_new_parent` |
| A maker returns only new values (R6) | `needs_honest_maker` |
| A method that keeps `self` is refused on a new parent (R6) | `needs_self_not_kept` |
| `c as P` is only for the child's file (R7) | `needs_hidden_parent` |
| The parent inside is never assigned | `needs_fixed_parent` |

`good_accepted` and `good_runs` show that the rules do not refuse everything: one accepted program makes a guarding child from
a maker's result followed by a `Self` method, then runs the parent's method on it.

## Limits

- It is about the rules, not the compiler. That `check_parents`, `keeps_self`, `is_new` and `is_maker` in
  `compiler/checker.cap` follow them is not proved.
- In the model whatever is called as `p.m()` is a method whose receiver is `self`, so the rule on keeping `self` always sees
  it. The compiler must keep to that: a top-level function named `P__m` can be called as `p.m()` too, and since `1529b20d`
  it must have `P` itself as its first parameter, called `self`.
- The statement is about the parent object itself. An object that a field of the parent refers to may be shared, as the
  design says.
- In the model any code may use a parent's fields, and may call any method that does not keep `self` whether offered or not.
  That accepts more programs, so the statements hold without those restrictions. It also means that the model says
  nothing about what `offering` hides.
- Lists and closures are not separate things in the model: both stand for objects with fields, and storing in a list or
  capturing is writing a field. Generics, interfaces, enums, actors, linear values and labels are left out.
- The file that hands the parent on with `c as P` is trusted with what happens to it afterwards, as in the design.

The axioms used are `propext` and `Quot.sound`. Run `lake build` in `verification/lean` to check the proofs, and
`lake env lean AxiomAudit.lean` to list the axioms.
