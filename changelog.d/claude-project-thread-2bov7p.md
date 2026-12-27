- **Topsail, the web platform, has its first part**: `lib/topsail/request.cap` reads a visitor's request in one strict
  form and gives it whole or not at all. A request that two readers could take in two ways is refused, so one can't be
  hidden inside another. There is no server yet: nothing listens.
- **Topsail's answers can't be misused**: `lib/topsail/answer.cap` makes a page only from `Html<Document>` and data only
  from `JsonText`, and can send a visitor on only to a page of the same site. A program can't write a header of its own or
  take off the strict ones, so no page runs script or shows inside another site's.
- **No request or answer can make them fail, take more memory than was agreed, or run for ever**: 272 statements, proved in
  the HOL kernel. `docs/topsail/SECURITY-PROOF.md` says what is claimed, and `docs/topsail/THREAT-MODEL.md` lists the
  attacks a web server must rule out, with those still to come.
