- Generics follow V0.5-DESIGN.md (David's decision, 8 December 2026): a call's type arguments are
  inferred from its value arguments only, and `new` needs explicit type arguments; enum values may
  still take theirs from the expected type (an amendment to the design). Limits are the design's:
  256 instances per generic and nesting depth 32 (with 4,096 instances in all).
