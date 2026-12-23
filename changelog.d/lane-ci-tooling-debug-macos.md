- `capstan debug` on macOS signs the debug build it makes from `.cap` files, and only that build,
  with the hardened runtime and the `com.apple.security.get-task-allow` entitlement, so lldb can
  attach (decision 15 of 15 December 2026); `capstan build` never adds it. The post-link check
  (`tools/aslr_dep_check.py`) now refuses every entitlement in a Mach-O signature, read from its
  XML and DER blobs, except `get-task-allow` on the debug build (`--debug-build`), so an
  entitlement that switches a hardened-runtime protection off is refused. A codesign failure is
  shown with how to fix it, and the debug build's directory is removed on exit, TERM and HUP.
