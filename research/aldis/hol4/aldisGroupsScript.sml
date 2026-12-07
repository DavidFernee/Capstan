(* ========================================================================= *)
(* Aldis P6: group membership (MLS-style commits and epochs).                *)
(*                                                                           *)
(* A group's history is the list of commits applied to it, newest first.    *)
(* Each commit names its signer and the new member and admin lists.  The    *)
(* epoch id is a hash chain over the history.  The delivery server is the   *)
(* attacker.  Members in `bad` are compromised.                              *)
(* ========================================================================= *)
Theory aldisGroups
Ancestors
  aldisDY arithmetic pred_set list

Datatype:
  cmt = Cm num (num list) (num list)     (* signer, members, admins *)
End

Definition encn_def:
  (encn [] = Tag 9 (Num 0)) /\
  (encn (x::r) = Pair (Agent x) (encn r))
End

Definition encc_def:
  encc (Cm y ms ads) = Pair (Agent y) (Pair (encn ms) (encn ads))
End

Definition eid_def:
  (eid g [] = Hash (Tag 30 (Num g))) /\
  (eid g (c::h) = Hash (Tag 31 (Pair (encc c) (eid g h))))
End

(* Membership and admins after a history, from the creator's initial lists. *)
Definition mems_def:
  (mems init g [] = FST (init g)) /\
  (mems init g (Cm y ms ads :: h) = ms)
End

Definition adms_def:
  (adms init g [] = SND (init g)) /\
  (adms init g (Cm y ms ads :: h) = ads)
End

Theorem encn_11:
  !l l'. encn l = encn l' <=> l = l'
Proof
  Induct >> gen_tac >> Cases_on `l'` >> rw[encn_def]
QED

Theorem encc_11:
  encc c = encc c' <=> c = c'
Proof
  Cases_on `c` >> Cases_on `c'` >> rw[encc_def, encn_11]
QED

(* ---- P6.2 Membership agreement ------------------------------------------ *)
(* The epoch id fixes the group and its entire history, so all members in  *)
(* the same epoch agree on exactly who is in it, and who the admins are.   *)
Theorem eid_11:
  !h g g' h'. eid g h = eid g' h' <=> g = g' /\ h = h'
Proof
  Induct >- (rpt gen_tac >> Cases_on `h'` >> rw[eid_def]) >>
  rpt gen_tac >> rename1 `_ = eid g2 h2` >> Cases_on `h2` >>
  fs[eid_def, encc_11] >> metis_tac[]
QED

Theorem P6_2_membership_agreement:
  eid g h = eid g' h' ==>
  g = g' /\ mems init g h = mems init g' h' /\ adms init g h = adms init g' h'
Proof
  rw[eid_11]
QED

(* ---- P6.4 No server additions ------------------------------------------- *)
Definition csig_def:
  csig y g h ms ads = Sig y (Tag 32 (Pair (eid g h) (Pair (encn ms) (encn ads))))
End

Datatype:
  gev = Intent num num (cmt list) (num list) (num list)
          (* admin y signs and sends a commit on epoch (g,h) *)
      | Accept num num (cmt list)
          (* member m accepts history h of group g *)
End

Definition spies_def:
  spies kn tr = kn UNION
    { csig y g h ms ads | y, g, h, ms, ads | MEM (Intent y g h ms ads) tr }
End

Inductive reach:
[~nil:]
  (!bad kn init. reach bad kn init [])
[~intent:]
  (!bad kn init tr y g h ms ads.
     reach bad kn init tr /\ y NOTIN bad ==>
     reach bad kn init (Intent y g h ms ads :: tr))
[~join:]
  (!bad kn init tr m g.
     reach bad kn init tr ==> reach bad kn init (Accept m g [] :: tr))
[~accept:]
  (!bad kn init tr m g h y ms ads.
     reach bad kn init tr /\ MEM (Accept m g h) tr /\
     MEM y (adms init g h) /\
     derive (spies kn tr) (csig y g h ms ads) ==>
     reach bad kn init (Accept m g (Cm y ms ads :: h) :: tr))
End

Definition clean_def:
  clean bad kn <=>
    !y. y NOTIN bad ==> Key y NOTIN parts kn /\ !m. Sig y m NOTIN parts kn
End

Theorem subs_encn:
  !l. (!k x. Sig k x NOTIN subs (encn l)) /\ (!k. Key k NOTIN subs (encn l))
Proof
  Induct >> rw[encn_def, subs_def]
QED

Theorem subs_csig:
  (Sig k m IN subs (csig y g h ms ads) <=> Sig k m = csig y g h ms ads) /\
  Key k NOTIN subs (csig y g h ms ads)
Proof
  Cases_on `h` >> rw[csig_def, eid_def, subs_def, subs_encn] >>
  metis_tac[subs_encn]
QED

Theorem parts_spies:
  z IN parts (spies kn tr) <=> z IN parts kn \/
    ?y g h ms ads. MEM (Intent y g h ms ads) tr /\ z IN subs (csig y g h ms ads)
Proof
  rw[spies_def, parts_def, PULL_EXISTS] >> metis_tac[]
QED

Theorem csig_11:
  csig y g h ms ads = csig y' g' h' ms' ads' <=>
  y = y' /\ g = g' /\ h = h' /\ ms = ms' /\ ads = ads'
Proof
  rw[csig_def, eid_11, encn_11] >> metis_tac[]
QED

(* An honest admin's commit signature means that admin really sent it. *)
Theorem honest_commit:
  reach bad kn init tr /\ clean bad kn /\ y NOTIN bad /\
  derive (spies kn tr) (csig y g h ms ads) ==> MEM (Intent y g h ms ads) tr
Proof
  rw[] >> `derive (spies kn tr) (Sig y (Tag 32 (Pair (eid g h)
              (Pair (encn ms) (encn ads)))))` by fs[csig_def] >>
  drule derive_Sig >> rw[parts_spies] >> fs[clean_def, subs_csig] >>
  gvs[csig_11, GSYM csig_def] >> metis_tac[csig_def]
QED

(* Nobody becomes a member except through a commit, in the history the     *)
(* member accepted, that an admin of the previous epoch signed; and if that *)
(* admin is honest, the admin really made that commit.  In particular the  *)
(* server alone can add no one.                                             *)
Theorem P6_4_no_server_additions:
  !bad kn init tr. reach bad kn init tr ==> clean bad kn ==>
    !m g h x. MEM (Accept m g h) tr /\ MEM x (mems init g h) /\
              ~MEM x (FST (init g)) ==>
      ?pre y ms ads h0.
        h = pre ++ Cm y ms ads :: h0 /\ MEM x ms /\
        ~MEM x (mems init g h0) /\ MEM y (adms init g h0) /\
        (y NOTIN bad ==> MEM (Intent y g h0 ms ads) tr)
Proof
  Induct_on `reach` >> rw[] >> fs[mems_def] >>
  TRY (first_x_assum drule_all >> rw[] >> metis_tac[]) >>
  Cases_on `MEM x (mems init g h)`
  >- (first_x_assum drule_all >> rw[] >>
      qexists_tac `Cm y ms ads :: pre` >> simp[] >> metis_tac[])
  >> qexists_tac `[]` >> simp[] >> metis_tac[honest_commit]
QED
