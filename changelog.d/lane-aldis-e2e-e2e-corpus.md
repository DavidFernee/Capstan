- Step 7's byte comparison covers Aldis P8: `tests/native/e2e/aldis_{next,media,connect}.cap` hold
  the bodies of `lib/aldis/call_state.cap` verbatim, and `tests/aldis/call_state_corpus.py` checks
  that they stay the library's bodies and that their trees are the ones `lib/hol/aldis_call.cap`
  proves things about.
