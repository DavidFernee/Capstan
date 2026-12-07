- Aldis P8 call state machine (`lib/aldis/call_state.cap`): `call_next(state, event)`,
  `call_media_allowed(state)` and `call_connect_allowed(state)` over integer codes, total, with
  only the user's accept leading into Connecting; written in the subset the HOL kernel's semantics
  covers so that the native code can be proved, with tests in `tests/aldis/call_state_tests.cap`.
