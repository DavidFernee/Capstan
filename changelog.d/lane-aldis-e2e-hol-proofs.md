- Aldis P8's call state machine proved in the HOL kernel (`lib/hol/aldis_call.cap`,
  `docs/architecture/ALDIS-CALL-E2E.md`): its bodies as `cap_sem` trees return the specification's
  value for every input (totality), no event but the user's accept reaches an accepted state, for
  one step and for whole runs (consent before media, P8.1), and unexpected events change nothing
  (P8.3); theorem 6 instantiated carries each property to the value the native code returns.
