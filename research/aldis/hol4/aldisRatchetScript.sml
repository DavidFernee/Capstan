(* ========================================================================= *)
(* Aldis P5: the receiving side of the ratchet.                              *)
(*                                                                           *)
(* Part 1 is the receive function itself: header index, chain advance,      *)
(* skipped-key store, and a commit that happens only after the AEAD check. *)
(* Part 2 is a trace model for integrity against the network attacker.      *)
(* Scope: one receiving chain.  The elliptic-curve step that opens a new    *)
(* chain is not yet modelled; it reuses this per-chain logic.               *)
(* ========================================================================= *)
Theory aldisRatchet
Ancestors
  aldisDY arithmetic pred_set list rich_list

Definition mk_of_def:
  mk_of ck = Hash (Tag 40 ck)
End

Definition next_def:
  next ck = Hash (Tag 41 ck)
End

Definition advance_def:
  advance ck k = FUNPOW next k ck
End

Definition decrypt_def:
  (decrypt mk (Senc k x) = if k = mk then SOME x else NONE) /\
  (decrypt mk _ = NONE)
End

Datatype:
  rst = <| ck : msg; n : num; skipped : (num # msg) list |>
End

Definition maxskip_def:
  maxskip = 1000n
End

Definition lookup_def:
  (lookup i [] = NONE) /\
  (lookup i ((j,k)::r) = if i = j then SOME (k:msg) else lookup i r)
End

Theorem lookup_NONE:
  !l. lookup i l = NONE <=> ~MEM i (MAP FST l)
Proof
  Induct >> TRY (Cases_on `h`) >> rw[lookup_def]
QED

(* Keys for the messages n .. i-1 that were skipped, kept for late arrival. *)
Definition skipkeys_def:
  skipkeys ck n i = GENLIST (\d. (n + d, mk_of (advance ck d))) (i - n)
End

(* Receive message number i with ciphertext c.  Returns the new state and *)
(* the plaintext, if any.  Every path that rejects returns the old state. *)
Definition recv_def:
  recv st (i, c) =
    if i < st.n then
      case lookup i st.skipped of
        NONE => (st, NONE)
      | SOME mk =>
          (case decrypt mk c of
             NONE => (st, NONE)
           | SOME x => (st with skipped := FILTER (\p. FST p <> i) st.skipped,
                        SOME x))
    else if i - st.n > maxskip then (st, NONE)
    else
      let cki = advance st.ck (i - st.n) in
      case decrypt (mk_of cki) c of
        NONE => (st, NONE)
      | SOME x => (<| ck := next cki; n := i + 1;
                      skipped := st.skipped ++ skipkeys st.ck st.n i |>,
                   SOME x)
End

(* ---- P5.8 No state change on failure ----------------------------------- *)
Theorem P5_8_no_state_change_on_failure:
  recv st m = (st', NONE) ==> st' = st
Proof
  PairCases_on `m` >> rw[recv_def] >> BasicProvers.EVERY_CASE_TAC >> fs[] >> rw[]
QED

(* ---- P5.10 Replay rejection --------------------------------------------- *)
Definition wf_def:
  wf st <=> !j k. MEM (j,k) st.skipped ==> j < st.n
End

(* `gone i st`: message i can never be accepted again from state st. *)
Definition gone_def:
  gone i st <=> i < st.n /\ ~MEM i (MAP FST st.skipped)
End

Theorem MEM_skipkeys:
  MEM j (MAP FST (skipkeys ck n i)) <=> n <= j /\ j < i
Proof
  rw[skipkeys_def, MAP_GENLIST, MEM_GENLIST, combinTheory.o_DEF] >>
  eq_tac >> rw[] >> qexists_tac `j - n` >> simp[]
QED

Theorem recv_wf:
  wf st ==> wf (FST (recv st m))
Proof
  PairCases_on `m` >> rw[recv_def, wf_def] >> BasicProvers.EVERY_CASE_TAC >> fs[] >>
  rw[] >> fs[MEM_FILTER] >> TRY (res_tac >> simp[] >> NO_TAC) >>
  fs[skipkeys_def, MEM_GENLIST]
QED

Theorem gone_after_accept:
  wf st /\ recv st (i,c) = (st1, SOME x) ==> gone i st1
Proof
  rw[recv_def, wf_def, gone_def] >> BasicProvers.EVERY_CASE_TAC >> fs[] >> rw[] >>
  fs[MEM_MAP, MEM_FILTER, MEM_skipkeys] >>
  rpt strip_tac >> rename1 `MEM y _` >> Cases_on `y` >> fs[] >>
  res_tac >> fs[]
QED

Theorem gone_preserved:
  gone i st ==> gone i (FST (recv st m))
Proof
  PairCases_on `m` >> rw[recv_def, gone_def] >> BasicProvers.EVERY_CASE_TAC >> fs[] >>
  rw[] >> fs[MEM_MAP, MEM_FILTER, MEM_skipkeys] >> rpt strip_tac >>
  rename1 `MEM y _` >> Cases_on `y` >> fs[] >>
  TRY (fs[skipkeys_def, MEM_GENLIST] >> rw[] >> fs[] >> NO_TAC) >>
  metis_tac[pairTheory.FST]
QED

Theorem gone_rejects:
  gone i st ==> recv st (i,c) = (st, NONE)
Proof
  rw[gone_def, recv_def] >> fs[GSYM lookup_NONE]
QED

Definition runs_def:
  runs st ms = FOLDL (\s m. FST (recv s m)) st ms
End

(* Once message i has been accepted, no later message numbered i, whatever *)
(* its ciphertext and whatever arrived in between, is ever accepted again. *)
Theorem P5_10_replay_rejection:
  wf st /\ recv st (i,c) = (st1, SOME x) ==>
  !ms c'. recv (runs st1 ms) (i,c') = (runs st1 ms, NONE)
Proof
  strip_tac >> drule_all gone_after_accept >> strip_tac >>
  `!ms s. gone i s ==> gone i (runs s ms)`
     by (Induct >> rw[runs_def] >> fs[runs_def] >> metis_tac[gone_preserved]) >>
  metis_tac[gone_rejects]
QED

(* ---- P5.2 Integrity and authenticity ------------------------------------ *)
(* Session s's chain starts from a root derived from the session secret,   *)
(* which the handshake (P4) keeps from the attacker.                        *)
Definition root_def:
  root s = Hash (Tag 42 (Nonce s))
End

Definition mkey_def:
  mkey s i = Hash (Tag 40 (Pair (Num i) (advance (root s) i)))
End

Datatype:
  rev = Sent num num num        (* sender, in session s, message i, payload *)
      | Deliver num num num     (* receiver accepts payload p as message i *)
End

Definition spies_def:
  spies kn tr = kn UNION
    { Senc (mkey s i) (Num p) | s, i, p | MEM (Sent s i p) tr }
End

Inductive reach:
[~nil:]
  (!kn. reach kn [])
[~send:]
  (!kn tr s i p. reach kn tr ==> reach kn (Sent s i p :: tr))
[~deliver:]
  (!kn tr s i p.
     reach kn tr /\ derive (spies kn tr) (Senc (mkey s i) (Num p)) ==>
     reach kn (Deliver s i p :: tr))
End

Theorem advance_hash:
  !i r. (?x. r = Hash x) ==> ?x. advance r i = Hash x
Proof
  Induct >> rw[advance_def, FUNPOW_SUC, next_def]
QED

Theorem advance_root_11:
  !i. advance (root s) i = advance (root s') i <=> s = s'
Proof
  `!i r r'. advance r i = advance r' i <=> r = r'`
    suffices_by rw[root_def] >>
  Induct >> rw[advance_def, FUNPOW_SUC, next_def] >> fs[advance_def]
QED

Theorem mkey_11:
  mkey s i = mkey s' i' <=> s = s' /\ i = i'
Proof
  rw[mkey_def] >> eq_tac >> rw[] >> fs[advance_root_11]
QED

Theorem parts_spies:
  z IN parts (spies kn tr) <=> z IN parts kn \/
    ?s i p. MEM (Sent s i p) tr /\ (z = Senc (mkey s i) (Num p) \/ z = Num p)
Proof
  rw[spies_def, parts_def, PULL_EXISTS] >> eq_tac >> rw[] >> fs[subs_def] >>
  metis_tac[subs_def, IN_INSERT, subs_refl]
QED

(* Without the session secret, no chain key can be built. *)
Theorem chain_secret:
  !i G. synth G (advance (root s) i) /\ (!x. Hash x NOTIN G) /\
        (!y z. y IN G /\ z IN subs y ==> z IN G) ==> Nonce s IN G
Proof
  Induct >> rpt strip_tac
  >- (fs[advance_def, root_def, synth_Hash, synth_Tag] >>
      first_x_assum irule >> qexists_tac `Tag 42 (Nonce s)` >> simp[subs_def]) >>
  fs[advance_def, FUNPOW_SUC, next_def, synth_Hash, synth_Tag]
  >- (`?x. FUNPOW next i (root s) = Hash x`
        by metis_tac[advance_hash, advance_def, root_def] >>
      `FUNPOW next i (root s) IN G`
        by (first_x_assum irule >>
            qexists_tac `Tag 41 (FUNPOW next i (root s))` >> simp[subs_def]) >>
      metis_tac[]) >>
  metis_tac[]
QED

Theorem no_mkey:
  (!x. Hash x NOTIN parts kn) /\ Nonce s NOTIN parts kn ==>
  ~synth (parts (spies kn tr)) (mkey s i)
Proof
  strip_tac >>
  `!x. Hash x NOTIN parts (spies kn tr)` by rw[parts_spies, mkey_def] >>
  `Nonce s NOTIN parts (spies kn tr)` by rw[parts_spies] >>
  `!y z. y IN parts (spies kn tr) /\ z IN subs y ==> z IN parts (spies kn tr)`
     by metis_tac[parts_closed] >>
  strip_tac >>
  qpat_x_assum `synth _ (mkey _ _)` (strip_assume_tac o
     SIMP_RULE (srw_ss()) [mkey_def, synth_Hash, synth_Tag, synth_Pair]) >>
  `?x. advance (root s) i = Hash x` by metis_tac[advance_hash, root_def] >>
  TRY (qpat_x_assum `!x. Hash x NOTIN parts (spies _ _)`
         (qspec_then `Tag 40 (Pair (Num i) (advance (root s) i))` mp_tac) >>
       simp[] >> NO_TAC) >>
  TRY (`advance (root s) i IN parts (spies kn tr)`
         by (first_x_assum irule >>
             qexists_tac `Tag 40 (Pair (Num i) (advance (root s) i))` >>
             simp[subs_def]) >> gvs[] >> NO_TAC) >>
  TRY (`advance (root s) i IN parts (spies kn tr)`
         by (first_x_assum irule >>
             qexists_tac `Pair (Num i) (advance (root s) i)` >>
             simp[subs_def]) >> gvs[] >> NO_TAC) >>
  `Nonce s IN parts (spies kn tr)` suffices_by fs[] >>
  irule chain_secret >> rpt conj_tac >> TRY (first_assum ACCEPT_TAC) >>
  qexists_tac `i` >> first_assum ACCEPT_TAC
QED

(* Payloads the receiver accepts in an uncompromised session were sent in *)
(* that session, as that message number, unchanged.                        *)
Theorem P5_2_integrity:
  !kn tr. reach kn tr ==>
    (!x. Hash x NOTIN parts kn) /\ (!k x. Senc k x NOTIN parts kn) ==>
    !s i p. Nonce s NOTIN parts kn /\ MEM (Deliver s i p) tr ==>
            MEM (Sent s i p) tr
Proof
  Induct_on `reach` >> rw[] >> fs[] >>
  drule derive_Senc >> strip_tac >- (
    fs[parts_spies, mkey_11] >> metis_tac[]) >>
  metis_tac[no_mkey]
QED
