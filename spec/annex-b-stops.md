# Annex B (normative) Stops

## B.1 General

This annex lists every condition under which a program in the stable core stops (§15.3). A
conforming implementation stops a program in these conditions, with the identifier given, and
in no other condition.

The identifiers are those of the Common Weakness Enumeration (§2): each names the weakness
that the stop prevents.

## B.2 Stops caused by an operation

| Identifier | Operation | Condition | Clause |
|---|---|---|---|
| `CWE-190` | `a + b` | the sum is outside *INT_MIN* to *INT_MAX* | §13.6 |
| `CWE-190` | `a * b` | the product is outside *INT_MIN* to *INT_MAX* | §13.6 |
| `CWE-190` | `a / b` | *a* is *INT_MIN* and *b* is −1 | §13.6 |
| `CWE-190` | `-a` | *a* is *INT_MIN* | §13.5 |
| `CWE-190` | `a << n` | 0 ≤ *n* ≤ 63 and *a* × 2^*n* is outside *INT_MIN* to *INT_MAX* | §13.7 |
| `CWE-191` | `a - b` | the difference is outside *INT_MIN* to *INT_MAX* | §13.6 |
| `CWE-369` | `a / b`, `a % b` | *b* is 0 | §13.6 |
| `CWE-1335` | `a << n`, `a >> n`, `a >>> n`, `wrapping_shl(a, n)` | *n* < 0 or *n* > 63 | §13.7, §14.5 |
| `CWE-125` | `xs[i]` read | *i* < 0 or *i* ≥ the length of `xs` | §13.4 |
| `CWE-125` | `xs[i] += e`, `xs[i] -= e` (the read) | *i* < 0 or *i* ≥ the length of `xs` | §12.3 |
| `CWE-125` | `xs.remove_at(i)` | *i* < 0 or *i* ≥ the length of `xs` | §14.3 |
| `CWE-125` | `s.at(i)` | *i* < 0 or *i* ≥ the length of `s` | §14.2 |
| `CWE-125` | `s.slice(a, b)` | *a* < 0, or *b* < *a*, or *b* > the length of `s` | §14.2 |
| `CWE-787` | `xs[i] = e`, and the store of `xs[i] += e` and `xs[i] -= e` | *i* < 0 or *i* ≥ the length of `xs` | §12.3 |
| `CWE-787` | `xs.insert(i, v)` | *i* < 0 or *i* > the length of `xs` | §14.3 |
| `CWE-704` | `char_str(c)` | *c* < 0 or *c* > 255 | §14.5 |
| `CWE-681` | the call of `main` completes with a value | the value is < 0 or > 255 | §15.2 |

NOTE The identifier follows the operator, not the direction of the overflow: `a - b` reports
`CWE-191` whichever bound the difference passes, so `INT_MAX - (-1)` stops with `CWE-191`,
although the result would be too large, not too small. This is the language's rule, kept by
decision: the stop of each operator has one identifier.

## B.3 Stops caused by resources

| Identifier | Condition | Clause |
|---|---|---|
| `CWE-674` | the depth of active calls exceeds what the implementation supports | §15.3 |
| `CWE-400` | the storage in use by the program would exceed the implementation's limit | §14.6 |
| `CWE-789` | a single string, list or map would exceed the implementation's limit on the size of one; or `new List<T>(n, v)` with `n` negative | §14.6, §13.4 |

## B.4 Other identifiers of the reference implementation (informative)

The reference implementation's runtime can report other identifiers. None can be reached by a
conforming program that uses only the stable core:

- `CWE-617` ("match reached an impossible value") and `CWE-682`, `CWE-476` and `CWE-190` raised
  from inside the runtime's storage management are internal consistency checks; reaching one is
  a defect of the implementation;
- `CWE-1284` and `CWE-20` are reported at start-up for an invalid value of an environment
  variable that configures the runtime (§C.3);
- `CWE-681` is also reported by the built-in function `exit`, which is not yet stable, for a
  status outside 0 to 255, as for the value `main` returns (§15.2);
- `CWE-617` is also reported by the built-in function `assert`, and `CWE-367`,
  `CWE-639`, `CWE-863`, `CWE-789` (for limits on input) and `CWE-843` belong to features that
  are not yet stable.
