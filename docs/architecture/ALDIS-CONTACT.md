# Aldis P1: contact only by invitation, and what is proved

**Status:** built and tested; the state machine is proved in the Capstan HOL kernel, December 2026.
The design is P1 in `research/aldis/SPECIFICATION.md`. This page says what holds, and why.

## What a program cannot write

| Bad state | Why it cannot be written |
|---|---|
| Reading a stranger's first message | `aldis_p4_receive` and `aldis_session_respond` take an `AldisAdmission`. It is an opaque struct made only in `lib/aldis/invitation.cap`, and only from a message that opened under an invitation still out |
| Being called by a stranger | `aldis_call_ring` takes a conversation, and Aldis starts one only from an admission or from this device's own `aldis_session_initiate` |
| Two people through one invitation | P4 uses the invitation up in the step that accepts the first message, and refuses if it is already used, taken back or past its end |
| Showing or answering a refused stranger | `aldis_contacts_receive` returns `Nothing`, which carries no reason |
| A setting that lets strangers in | There is none to call |

`AldisSession` itself is not opaque, so a program could still assemble one by hand from secrets it holds.
That gives a stranger nothing.

## What is proved

`lib/aldis/contact_state.cap` holds two functions in the subset of [E2E-SLICE.md](E2E-SLICE.md):
`contact_next(state, event)` and `contact_may_knock(state)`. States: none 0, invited 1, met 2, ended 3.
Events: from the network knock 1, other 2; from this device invite 3, withdraw 4, expire 5. Numbers in
the theorems stand for `n2w` of them; `KNEXT` and `KMAY` are the functions' meaning, and `KRUN es s` is
the state after a list of events.

```
next_exec, may_exec   the bodies return KNEXT and KMAY for every input, and never stop on a check
only_knock_meets      |- !s e. ~(s = 2) /\ KNEXT s e = 2 ==> s = 1 /\ e = 1
may_iff               |- !s. (KMAY s = 1) = (s = 1)
uninvited_run         |- !es. NOINV es ==> KRUN es 0 = 0
uninvited_run_shut    |- !es. NOINV es ==> ~(KMAY (KRUN es 0) = 1) /\ ~(KRUN es 0 = 2)
closed_run            |- !s es. ~(s = 0) /\ ~(s = 1) ==> KRUN es s = s
```

`NOINV es` says that no event in `es` is this device's own invitation. So `uninvited_run_shut` is P1.3
for the state machine: whatever arrives, in any number and order, nobody becomes a contact and no first
message may be read. `closed_run` is P1.4: a used, withdrawn or ended invitation never opens again.

`lib/hol/aldis_contact_e2e_tests.cap` carries `KNEXT` and `KMAY` to x86-64 by theorem 6, and
`tests/native/e2e_tv.py` compares the compiler's bytes for the same bodies, as for calls. The limits in
[ALDIS-CALL-E2E.md](ALDIS-CALL-E2E.md) apply here too: the proved bodies take their parameters as locals,
and the trusted base is the same.

## What is tested, not proved

- That `invitation.cap` feeds the state machine the right events, and that a knock opens only with the
  invitation's secret: `tests/aldis/p1_contacts.cap`, ten tests.
- That two phones meet through a hostile server which sees no public key and no part of the invitation,
  and that a changed first message gives Bob nothing: `tests/net/aldis_phones.py`.
- That AES-256-GCM cannot be forged is assumed, as everywhere in Aldis.

## Not built

The server's side (one answer for every id), delivery secrets, groups, check words after an invitation
is used, sending an invitation to a listed organization (designed in
`research/aldis/drafts/p01-p07-p09-p13-remaining-protocols.md`), and keeping invitations over a restart.

## Tests

`aldis_contact_tests.cap` takes about 2 CPU minutes and `aldis_contact_e2e_tests.cap` about 7. Like the
call proofs, neither is in `HOL_LIBS` in `tests/run.sh` yet. `call_state_corpus.py` is run there.
