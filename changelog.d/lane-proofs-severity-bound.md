- Record the v1.0 severity ceiling that David adopted on 23 December 2026 (#1149, #1081): any
  unresolved in-scope finding with a CVSS v4.0 Base score of 4.0 or higher blocks 1.0, with no
  waivers. `verification/lean/SEVERITY-BOUND.md` points to the release scorecard as the
  authoritative rule and defines the score, library-style worst-case scoring, chains, disputed
  ratings, the frozen scope, what counts as a resolution, the in-scope union and the trusted base.
- Add Lean proofs for the ceiling's research track: a conditional transfer theorem with a
  countermodel and two trivial instantiations, the SB-1 to SB-4 bounds over FIRST's CVSS v4.0 Base
  tables (25 theorems in all), 71 transaction-model theorems (observations, bounded replies, return,
  admission, series, revocation, principals and independence) and 13 Bosun recovery theorems, with
  evaluator cross-checks. `check-sb1.cjs` checks the tables against FIRST's calculator and asserts
  that the 522 differences from Red Hat's calculator are all +0.1 within the same band.
