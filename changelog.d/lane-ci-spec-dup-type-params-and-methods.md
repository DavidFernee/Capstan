- An impl that defines a method of its interface twice is now refused (section 9.3): the second body used to
  replace the first silently. An interface whose type parameters repeat a name, `interface I<T, T>`, is now
  refused as a generic function's or struct's already was (sections 8.2 and 9.2). Both were found by the
  rule-by-rule audit of the specification.
