# Who can ring a Schooner phone

The rules, and four still screens drawn from them. The design is in
[RFC-schooner-phone-calls.md](../../../../docs/schooner/RFC-schooner-phone-calls.md).

| File | What it does |
|---|---|
| `calls.cap` | The rules: what rings, what stays quiet, what the owner can open. `calls_test.sh` tries them in every mixture |
| `screens.cap` | The screens: a notice, the calls that didn't ring, who can ring, and letting anyone ring |
| `build.sh OUT` | Draws them, and all four together as `phone-calls.png`. Needs `make build/capstanc` and Pillow |

Nothing can be pressed, and nothing is a real phone: there is no modem, network or key. Every person, organization and
number is invented; the numbers are from the ranges the ACMA keeps for fiction. The pictures' clock times, dates and
counts are written in by hand; which calls stayed quiet comes from the rules. How emergency services ring back isn't settled, so
these rules may not be used in anybody's phone.
