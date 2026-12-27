# Aldis P8 call state machine, proved down to machine code

**Status:** proved in the Capstan HOL kernel (`lib/hol/aldis_call.cap`; tests
`lib/hol/aldis_call_tests.cap`, about 2.5 CPU minutes, and `lib/hol/aldis_call_e2e_tests.cap`, which
re-proves theorems 4 to 6 and takes about 12), aldis-e2e lane, December 2026. This page describes only this
work. It is the code half of two theorems in the Aldis theorem register (`research/aldis/THEOREMS.md`):
**P8.1** "no audio or video leaves a device before its user accepts the call" and **P8.3** "every
call state has a defined response to every message; unexpected messages change nothing". Their
symbolic half is `research/aldis/hol4/aldisCallsScript.sml` (HOL4).

## The code

`lib/aldis/call_state.cap`, in the subset of [E2E-SLICE.md](E2E-SLICE.md) (int literals and
variables, `==`, `if`/`else`, `return`):

| Function | Meaning |
|---|---|
| `int call_next(int state, int event)` | the next state; total; every pair that is not a transition returns `state` |
| `int call_media_allowed(int state)` | 1 only in Active (3): audio and video may flow (P8.1) |
| `int call_connect_allowed(int state)` | 1 only in Connecting (2) and Active (3): a media connection may exist (P8.2) |

States: Idle 0, Ringing 1, Connecting 2 (the user accepted), Active 3, Ended 4. Events: from the
network Offer 1, NetMsg 2, MediaUp 3; from this device UserAccept 4, UserDecline 5, Timeout 6,
Hangup 7. The transitions are those of the HOL4 model's `step`, without call ids (the caller drops
a message for another call before it reaches `call_next`; that is P8.4, not covered here). The
named constants (`CALL_IDLE` ... `CALL_EV_HANGUP`) are for callers; the bodies use the literals,
because the subset has no globals, and the tests check that the two agree.

## What is proved, and at which level

**1. Capstan semantics (`cap_sem`'s `EXEC`).** The bodies are the trees `CALL_NEXT_BODY`,
`CALL_MEDIA_BODY` and `CALL_CONNECT_BODY`, with parameter `state` as variable 0 and `event` as
variable 1, exactly as `tools/e2e_tree.cap` numbers them. Their meaning is given by word
functions written as the same case tree: `CNEXT s e`, `CMEDIA s`, `CCONNECT s`. Proved from `EXEC`:

```
next_exec      |- !n st. EXEC (SUC^6 n) CALL_NEXT_BODY st = (SUC 0, (st, CNEXT (st 0) (st 1)))
media_exec     |- !n st. EXEC (SUC^2 n) CALL_MEDIA_BODY st = (SUC 0, (st, CMEDIA (st 0)))
connect_exec   |- !n st. EXEC (SUC^3 n) CALL_CONNECT_BODY st = (SUC 0, (st, CCONNECT (st 0)))
```

That is **totality** (P8.3, first half): for every store, so for every pair of 64-bit inputs, the
body returns (status 1), never stops on a failed check (2), never runs out of fuel (3) once it has
six units, and leaves the store unchanged. The rest is proved about the word functions, with
`ACCEPTED s = (s = n2w 2 \/ s = n2w 3)` ("the user has accepted"):

```
unexpected_unchanged     |- !s e. ~(s = 0 /\ e = 1) /\ ~(s = 1 /\ e = 4) /\ ~(s = 1 /\ e = 5) /\ ~(s = 1 /\ e = 6)
                                /\ ~(s = 2 /\ e = 3) /\ ~(s = 2 /\ e = 7) /\ ~(s = 3 /\ e = 7) ==> CNEXT s e = s
unknown_event_unchanged  |- !s e. ~(e = 1) /\ ... /\ ~(e = 7) ==> CNEXT s e = s
unknown_state_unchanged  |- !s e. ~(s = 0) /\ ~(s = 1) /\ ~(s = 2) /\ ~(s = 3) ==> CNEXT s e = s
consent_step             |- !s e. ~ACCEPTED s /\ ~(e = 4) ==> ~ACCEPTED (CNEXT s e)
network_cannot_accept    |- !s e. ~ACCEPTED s /\ (e = 1 \/ e = 2 \/ e = 3) ==> ~ACCEPTED (CNEXT s e)
only_accept_enters       |- !s e. ~ACCEPTED s /\ ACCEPTED (CNEXT s e) ==> s = 1 /\ e = 4
media_iff                |- !s. (CMEDIA s = 1) = (s = 3)
connect_iff              |- !s. (CCONNECT s = 1) = ACCEPTED s
consent_run              |- !es s. ~ACCEPTED s /\ NOACC es ==> ~ACCEPTED (RUNL es s)
consent_run_media        |- !es s. ~ACCEPTED s /\ NOACC es ==> ~(CMEDIA (RUNL es s) = 1) /\ ~(CCONNECT (RUNL es s) = 1)
```

(numbers here stand for `n2w` of them). `unexpected_unchanged` is P8.3's second half: every pair
outside the seven transitions, including unknown codes, changes nothing. `RUNL es s` feeds the list
of events `es` to `CNEXT` from `s` (list recursion), and `NOACC es` says no event in it is the
user's accept. `consent_run_media` is **consent before media** (P8.1) for whole runs: from Idle,
Ringing or Ended, no sequence of events without the user's accept (network messages, timeouts,
hang-ups, unknown codes, in any number and order) ever reaches a state where media, or even a media
connection, is allowed. Every prefix of such a sequence is such a sequence, so this holds at every
point of the run, not only at its end.

**2. x86-64, by theorem 6.** `fn_ok` ([E2E-SLICE.md](E2E-SLICE.md), `lib/hol/fn_correct.cap`) is
instantiated with each body, `nv` its number of parameters and `d = 1` (each expression pushes at
most once; `OKS` is proved for each body), and rewritten with the theorems above:

```
next_native  |- AT code k (FNC desc data lim so 2 CALL_NEXT_BODY k) ==> PC s = k ==> ~(stack limit reached) ==>
                ?m. code (PC (RUNM m code s)) = I_RET /\
                    REGS (RUNM m code s) 0 = CNEXT (MEM s (PA 2 rsp)) (MEM s (PA 3 rsp)) /\
                    rsp and rbp restored /\ memory outside the frame unchanged
```

and likewise `media_native` and `connect_native` with `CMEDIA` and `CCONNECT` of slot 0
(`PA 2 rsp` and `PA 3 rsp` are the first two slots). The panic branch of theorem 6 is discharged by
`next_exec`: the native code never reaches the overflow panic. The properties are then carried to
`rax` (`ac_native_prop`), each under the same three hypotheses:

```
next_native_consent      ~ACCEPTED (slot 0) /\ ~(slot 1 = 4) ==> ?m. ret reached /\ ~ACCEPTED rax
next_native_unexpected   (slot 0, slot 1) not a transition    ==> ?m. ret reached /\ rax = slot 0
media_native_active      ?m. ret reached /\ ((rax = 1) = (slot 0 = 3))
connect_native_accepted  ?m. ret reached /\ ((rax = 1) = ACCEPTED (slot 0))
```

Feeding `rax` back as the next call's state, `consent_run_media` applies to any sequence of such
native calls.

**3. `native.cap`'s bytes, by step 7.** `tests/native/e2e/aldis_next.cap`, `aldis_media.cap` and
`aldis_connect.cap` are each function's body, verbatim, in a function `f` whose first slots are
the parameters, declared. `tests/native/e2e_tv.py` (step 7, run by `tests/run.sh`) compares the
bytes `compiler/native.cap` emits for `f` with the model compiler's code proved in the kernel; the
proved body's code is a contiguous part of it. `tests/aldis/call_state_corpus.py` checks that each
corpus body is still the library's body, character for character, and that `tools/e2e_tree.cap`
makes of `f` the declarations followed by exactly the tree proved here. On 8 December 2026 all
nine corpus programs matched (`aldis_next` 698 bytes, `aldis_media` 134, `aldis_connect` 189, each
with 16 bytes left open by the model: the frame descriptor, the data base and limit offset, and the
stack-overflow jump).

## Trusted base

The HOL kernel (`lib/hol/kernel.cap`) and the Capstan compiler that runs it; the statement of
`EXEC` (`cap_sem.cap`) as the meaning of the subset (SPEC); the x86-64 model of `x64m.cap` for
the instructions used; the theorem-6 statement's side conditions (the code is in place at `k`,
execution starts there, and the stack-limit check passes); and, for the link to the shipped
compiler, translation validation by test (step 7) rather than proof (RFC section 22, D2). Everything
else, including `aldis_call.cap`'s proof procedures, is untrusted: every theorem is built by the
kernel's rules.

## What the subset could not express, and what is missing

- **Parameters and calls.** Stage 1 has no parameters: theorem 6 is about a body whose variables
  start as whatever the frame's slots hold. The theorems above take `state` and `event` to be
  slots 0 and 1, which is what a parameterless function sees. `native.cap` reads real parameters
  above the frame (`[rbp + 16 + 8(n-1-i)]`, E2E-CALLS.md step 4), so the native code of
  `call_next(int state, int event)` itself differs from the code proved here in its variable
  reads, and the corpus programs declare the parameters as locals. When stage 2's `VD m x` (the
  frame with parameters) and theorem 6' land, `next_native` should be restated for the real
  function and the corpus should compile `call_next` itself.
- **Sequences in code.** The subset has no calls and no arrays, so a run over a list of events
  cannot be a Capstan program here. The multi-step theorems (`consent_run`, `consent_run_media`)
  are proved in HOL over `CNEXT`, which the native code computes by level 2; the loop that feeds
  events (the caller) is not in the proved code.
- **Call ids (P8.4)** and **the media path itself (P8.2's "no packet parsed")** are outside these
  functions. `lib/aldis/call.cap` compares the ids and consults `call_connect_allowed` and
  `call_media_allowed` before it opens or seals a frame, and holds no keys before Accept. That is
  tested (`tests/aldis/p8_call.cap`), not proved.
- **Replay and CI.** `aldis_call_tests.cap` and `aldis_call_e2e_tests.cap` are not yet in `HOL_LIBS`
  in `tests/run.sh` (nor are the invitation proofs, [ALDIS-CONTACT.md](ALDIS-CONTACT.md)), nor in the independent replay (`replay.cap`); those files belong to other lanes
  (requested on #25). `call_state_corpus.py` is run by `tests/run.sh`. The corpus
  programs themselves are already picked up by `e2e_tv.py`, which takes every file in
  `tests/native/e2e/`.
