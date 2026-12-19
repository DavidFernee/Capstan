- `capstan debug` on macOS signs the debug build it makes from `.cap` files, and only that build,
  with the hardened runtime and the `com.apple.security.get-task-allow` entitlement, so lldb can
  attach (decision 15 of 15 December 2026); `capstan build` never adds it, and a test checks
  that its output lacks it. The debug and profile builds now always use the driver's static-pie
  musl link and post-link check, as `capstan build` does, and a ready-built program is always
  checked before it is started.
