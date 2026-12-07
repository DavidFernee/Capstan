(* ========================================================================= *)
(* Aldis P3/P11: the key transparency log, auditors, monitoring, and the    *)
(* visible-recovery rule.                                                    *)
(*                                                                           *)
(* A log is a list of entries; a tree head commits to the whole list.  An    *)
(* auditor countersigns a head with Key x.  Auditors in badA are corrupt.   *)
(* The server is the attacker: it may show anyone any head it can derive.   *)
(* Every client and owner has a quorum of auditors whose countersignatures  *)
(* it requires; the theorems assume the quorum contains an honest auditor. *)
(* ========================================================================= *)
Theory aldisLog
Ancestors
  aldisDY arithmetic pred_set list

Definition encm_def:
  (encm [] = Tag 9 (Num 0)) /\
  (encm (e::r) = Pair e (encm r))
End

Definition cs_def:
  cs x L = Sig x (Tag 5 (Hash (encm L)))
End

(* Entries belonging to account ow: key entries and recovery notices. *)
Definition recn_def:
  recn ow t0 = Tag 7 (Pair (Agent ow) (Num t0))
End

Definition entry_of_def:
  entry_of ow e <=> (?p. e = Tag 6 (Pair (Agent ow) p)) \/ (?t0. e = recn ow t0)
End

Definition prefix_def:
  prefix l1 l2 <=> ?r. l2 = l1 ++ r
End

Datatype:
  lev = Says msg
      | Issue num msg            (* owner ow itself adds entry e             *)
      | Accept num (msg list)    (* client c accepts head L                  *)
      | Check num (msg list)     (* owner ow's device checks head L           *)
      | Complete num num         (* account ow's recovery completes at time t *)
End

Definition spies_def:
  spies kn tr = kn UNION { m | MEM (Says m) tr }
End

Inductive reach:
[~nil:]
  (!badA kn Q wt. reach badA kn Q wt [])
[~issue:]
  (!badA kn Q wt tr ow e. reach badA kn Q wt tr ==>
     reach badA kn Q wt (Issue ow e :: tr))
[~countersign:]
  (!badA kn Q wt tr x L.
     reach badA kn Q wt tr /\ x NOTIN badA /\
     (!L'. MEM (Says (cs x L')) tr ==> prefix L' L) ==>
     reach badA kn Q wt (Says (cs x L) :: tr))
[~accept:]
  (!badA kn Q wt tr c L.
     reach badA kn Q wt tr /\
     (!x. x IN Q c ==> derive (spies kn tr) (cs x L)) /\
     (!L'. MEM (Accept c L') tr ==> prefix L' L) ==>
     reach badA kn Q wt (Accept c L :: tr))
[~check:]
  (!badA kn Q wt tr ow L.
     reach badA kn Q wt tr /\
     (!x. x IN Q ow ==> derive (spies kn tr) (cs x L)) ==>
     reach badA kn Q wt (Check ow L :: tr))
[~complete:]
  (!badA kn Q wt tr ow L t0 now.
     reach badA kn Q wt tr /\
     (!x. x IN Q ow ==> derive (spies kn tr) (cs x L)) /\
     MEM (recn ow t0) L /\ t0 + wt <= now ==>
     reach badA kn Q wt (Complete ow now :: tr))
End

Definition clean_def:
  clean badA kn <=>
    !x. x NOTIN badA ==> Key x NOTIN parts kn /\ !m. Sig x m NOTIN parts kn
End

(* The alarm an owner's check raises: entries for ow that ow did not add. *)
Definition alarms_def:
  alarms ow L tr = { e | MEM e L /\ entry_of ow e /\ ~MEM (Issue ow e) tr }
End

Theorem spies_cons[simp]:
  (spies kn (Says m :: tr) = m INSERT spies kn tr) /\
  (spies kn (Issue ow e :: tr) = spies kn tr) /\
  (spies kn (Accept c L :: tr) = spies kn tr) /\
  (spies kn (Check ow L :: tr) = spies kn tr) /\
  (spies kn (Complete ow t :: tr) = spies kn tr)
Proof
  rw[spies_def, EXTENSION] >> metis_tac[]
QED

Theorem subs_cs:
  (Sig k m IN subs (cs x L) <=> Sig k m = cs x L) /\
  Key k NOTIN subs (cs x L)
Proof
  rw[cs_def, subs_def] >> metis_tac[]
QED

Theorem encm_11:
  !L M. encm L = encm M <=> L = M
Proof
  Induct >> gen_tac >> Cases_on `M` >> rw[encm_def]
QED

Theorem cs_11:
  cs x L = cs y M <=> x = y /\ L = M
Proof
  rw[cs_def, encm_11] >> metis_tac[]
QED

Theorem prefix_EL:
  prefix l1 l2 ==> LENGTH l1 <= LENGTH l2 /\
                   !i. i < LENGTH l1 ==> EL i l2 = EL i l1
Proof
  rw[prefix_def] >> simp[rich_listTheory.EL_APPEND1]
QED

Theorem prefix_refl[simp]:
  prefix l l
Proof
  rw[prefix_def] >> qexists_tac `[]` >> simp[]
QED

Theorem prefix_trans:
  prefix a b /\ prefix b c ==> prefix a c
Proof
  rw[prefix_def] >> metis_tac[APPEND_ASSOC]
QED

Theorem prefix_long:
  (prefix a b \/ prefix b a) /\ LENGTH a <= LENGTH b ==> prefix a b
Proof
  rw[prefix_def] >> fs[] >> `r = []` by (Cases_on `r` >> fs[]) >> fs[] >>
  qexists_tac `[]` >> simp[]
QED

Theorem reach_cons:
  reach badA kn Q wt (e::tr) ==> reach badA kn Q wt tr
Proof
  simp[Once reach_cases] >> rw[] >> fs[]
QED

Theorem reach_suffix:
  !t2 t1. reach badA kn Q wt (t2 ++ t1) ==> reach badA kn Q wt t1
Proof
  Induct >> rw[] >> metis_tac[reach_cons]
QED

(* Honest auditors' keys never leak; their signatures were really issued. *)
Theorem honest_invariant:
  !badA kn Q wt tr. reach badA kn Q wt tr ==> clean badA kn ==>
    !x. x NOTIN badA ==>
      Key x NOTIN parts (spies kn tr) /\
      !m. Sig x m IN parts (spies kn tr) ==> MEM (Says (Sig x m)) tr
Proof
  Induct_on `reach` >> rw[] >>
  fs[clean_def, spies_def, parts_insert, subs_cs] >>
  rpt strip_tac >> fs[subs_cs] >> metis_tac[]
QED

Theorem honest_cs_origin:
  reach badA kn Q wt tr /\ clean badA kn /\ x NOTIN badA /\
  derive (spies kn tr) (cs x L) ==> MEM (Says (cs x L)) tr
Proof
  rw[cs_def] >> drule derive_Sig >> metis_tac[honest_invariant, cs_def]
QED

(* An honest auditor's countersigned heads form one chain. *)
Theorem auditor_chain:
  !badA kn Q wt tr. reach badA kn Q wt tr ==>
    !x L1 L2. x NOTIN badA /\ MEM (Says (cs x L1)) tr /\
              MEM (Says (cs x L2)) tr ==> prefix L1 L2 \/ prefix L2 L1
Proof
  Induct_on `reach` >> rw[] >> fs[cs_11] >> metis_tac[prefix_refl]
QED

(* What a client accepted carries real countersignatures from the honest *)
(* auditors in its quorum.                                               *)
Theorem accepted_cs:
  !badA kn Q wt tr. reach badA kn Q wt tr ==> clean badA kn ==>
    !x. x NOTIN badA ==>
      (!c L. MEM (Accept c L) tr /\ x IN Q c ==> MEM (Says (cs x L)) tr) /\
      (!ow L. MEM (Check ow L) tr /\ x IN Q ow ==> MEM (Says (cs x L)) tr)
Proof
  Induct_on `reach` >> rw[] >> fs[] >>
  metis_tac[honest_cs_origin, reach_rules]
QED

(* ---- P3.1 Append-only ----------------------------------------------------*)
(* A head a client accepts never removes or changes any entry of a head it *)
(* accepted earlier.                                                       *)
Theorem P3_1_append_only:
  reach badA kn Q wt (t2 ++ Accept c L :: t1) /\ MEM (Accept c L') t1 ==>
  LENGTH L' <= LENGTH L /\ !i. i < LENGTH L' ==> EL i L = EL i L'
Proof
  strip_tac >> drule reach_suffix >> simp[Once reach_cases] >> rw[] >>
  metis_tac[prefix_EL]
QED

(* ---- P3.2 No split views ------------------------------------------------ *)
(* If an honest auditor is in both quorums, two clients can never accept    *)
(* heads that disagree: one is always a prefix of the other.                *)
Theorem P3_2_no_split_views:
  reach badA kn Q wt tr /\ clean badA kn /\ x NOTIN badA /\
  x IN Q c1 /\ x IN Q c2 /\ MEM (Accept c1 L1) tr /\ MEM (Accept c2 L2) tr ==>
  prefix L1 L2 \/ prefix L2 L1
Proof
  rpt strip_tac >>
  drule accepted_cs >> disch_then drule >> disch_then drule >> strip_tac >>
  `MEM (Says (cs x L1)) tr /\ MEM (Says (cs x L2)) tr` by metis_tac[] >>
  drule auditor_chain >> disch_then irule >> metis_tac[]
QED

(* ---- P3.3 Owner detection ------------------------------------------------ *)
(* If any client has accepted a head containing an entry for account ow that *)
(* ow did not add, ow's next check of a head at least as new raises an alarm *)
(* naming that entry.                                                       *)
Theorem P3_3_owner_detection:
  reach badA kn Q wt tr /\ clean badA kn /\ x NOTIN badA /\
  x IN Q c /\ x IN Q ow /\ MEM (Accept c L1) tr /\ MEM e L1 /\
  entry_of ow e /\ ~MEM (Issue ow e) tr /\
  MEM (Check ow L2) tr /\ LENGTH L1 <= LENGTH L2 ==>
  e IN alarms ow L2 tr
Proof
  strip_tac >>
  drule accepted_cs >> disch_then drule >> disch_then drule >> strip_tac >>
  `MEM (Says (cs x L1)) tr` by metis_tac[] >>
  `MEM (Says (cs x L2)) tr` by metis_tac[] >>
  `prefix L1 L2` by (
     irule prefix_long >> conj_tac >- first_assum ACCEPT_TAC >>
     qspecl_then [`badA`,`kn`,`Q`,`wt`,`tr`] mp_tac auditor_chain >>
     impl_tac >- first_assum ACCEPT_TAC >>
     disch_then (qspecl_then [`x`,`L1`,`L2`] mp_tac) >> simp[]) >>
  fs[alarms_def, prefix_def]
QED

(* ---- P11.2 Visible recovery -------------------------------------------- *)
(* A recovery completes only after a notice of it has been in the public    *)
(* log, countersigned by an honest auditor, for the waiting period wt.      *)
Theorem P11_2_visible_recovery_aux:
  !badA kn Q wt tr. reach badA kn Q wt tr ==> clean badA kn ==>
    !x ow now. x NOTIN badA /\ x IN Q ow /\ MEM (Complete ow now) tr ==>
      ?L t0. MEM (Says (cs x L)) tr /\ MEM (recn ow t0) L /\ t0 + wt <= now
Proof
  Induct_on `reach` >> rw[] >> fs[] >> TRY (metis_tac[]) >>
  qexistsl_tac [`L`,`t0`] >> simp[] >>
  irule honest_cs_origin >> simp[] >> metis_tac[]
QED

Theorem P11_2_visible_recovery:
  reach badA kn Q wt tr /\ clean badA kn /\ x NOTIN badA /\ x IN Q ow /\
  MEM (Complete ow now) tr ==>
  ?L t0. MEM (Says (cs x L)) tr /\ MEM (recn ow t0) L /\ t0 + wt <= now
Proof
  metis_tac[P11_2_visible_recovery_aux]
QED
