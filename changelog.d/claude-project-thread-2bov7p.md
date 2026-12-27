- **Topsail, the web platform, has its first part**: `lib/topsail/request.cap` reads a visitor's request in one strict
  form and gives it whole or not at all. A request that two readers could take in two ways is refused, so one can't be
  hidden inside another. There is no server yet: nothing listens, answers or runs a route.
- **No request can make the reader fail, take more memory than was agreed, or run for ever**: 167 statements, proved in
  the HOL kernel. `docs/topsail/SECURITY-PROOF.md` says what is claimed, and `docs/topsail/THREAT-MODEL.md` lists the
  attacks a web server must rule out, with those still to come.
