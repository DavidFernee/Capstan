- **Topsail, the web platform, has its first part**: `lib/topsail/request.cap` reads a visitor's request in one strict
  form and gives it whole or not at all. A request that two readers could take in two ways is refused, so one can't be
  hidden inside another. There is no server yet: nothing listens.
- **Topsail's answers can't be misused**: `lib/topsail/answer.cap` makes a page only from `Html<Document>` and data only
  from `JsonText`, and can send a visitor on only to a page of the same site. A program can't write a header of its own or
  take off the strict ones, so no page runs script or shows inside another site's.
- **Routes run**: `run_routes(request)` answers a request by the program's `route` declarations. The compiler writes the function: the
  loader, then the policy, then the handler. A page that isn't there and one that the visitor may not see give the same answer. Only
  `GET` routes run so far, and their handlers may not change anything. A loader and a handler can't reach stored things yet.
- **No request or answer can make them fail, take more memory than was agreed, or run for ever**: 278 statements, proved in
  the HOL kernel. `docs/topsail/SECURITY-PROOF.md` says what is claimed, and `docs/topsail/THREAT-MODEL.md` lists the
  attacks a web server must rule out, with those still to come.
