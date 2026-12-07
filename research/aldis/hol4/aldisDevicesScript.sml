(* ========================================================================= *)
(* Aldis P1/P2: signed device lists, linking consent, activation, removal.   *)
(*                                                                           *)
(* Account a signs with Key a.  Accounts in `bad` are compromised: their     *)
(* keys are in the attacker's initial knowledge kn.  The server and network   *)
(* are the attacker: contacts accept any device list the attacker can        *)
(* derive, provided its signature verifies.                                  *)
(* ========================================================================= *)
Theory aldisDevices
Ancestors
  aldisDY arithmetic pred_set list

(* A device list: account, version, and (device, activation time) pairs. *)
Definition encl_def:
  (encl [] = Tag 9 (Num 0)) /\
  (encl ((d,t)::r) = Pair (Pair (Agent d) (Num t)) (encl r))
End

Definition dl_def:
  dl a v ds = Sig a (Tag 2 (Pair (Agent a) (Pair (Num v) (encl ds))))
End

Datatype:
  dev = Says msg
      | Confirm num num               (* user of account a confirmed device d  *)
                                      (* after the six-word check phrases match *)
      | Seen num num num ((num # num) list)  (* contact c verified a's list v *)
      | EncTo num num num num         (* contact c encrypts to a's device d at *)
                                      (* time t                                *)
End

Definition spies_def:
  spies kn tr = kn UNION { m | MEM (Says m) tr }
End

(* Protocol rules.  Honest primaries sign only lists of confirmed devices.  *)
(* Contacts verify signatures and use only the newest version they have    *)
(* seen, and only devices whose activation time has passed.               *)
Inductive reach:
[~nil:]
  (!bad kn. reach bad kn [])
[~confirm:]
  (!bad kn tr a d. reach bad kn tr /\ a NOTIN bad ==>
     reach bad kn (Confirm a d :: tr))
[~publish:]
  (!bad kn tr a v ds.
     reach bad kn tr /\ a NOTIN bad /\
     (!d t. MEM (d,t) ds ==> MEM (Confirm a d) tr) ==>
     reach bad kn (Says (dl a v ds) :: tr))
[~seen:]
  (!bad kn tr c a v ds.
     reach bad kn tr /\ derive (spies kn tr) (dl a v ds) ==>
     reach bad kn (Seen c a v ds :: tr))
[~encto:]
  (!bad kn tr c a v ds d t now.
     reach bad kn tr /\ MEM (Seen c a v ds) tr /\ MEM (d,t) ds /\ t <= now /\
     (!v' ds'. MEM (Seen c a v' ds') tr ==> v' <= v) ==>
     reach bad kn (EncTo c a d now :: tr))
End

(* The attacker starts with no honest account's key and no honest signature. *)
Definition clean_def:
  clean bad kn <=>
    !a. a NOTIN bad ==> Key a NOTIN parts kn /\ !x. Sig a x NOTIN parts kn
End

Theorem subs_encl:
  !ds. (!k x. Sig k x NOTIN subs (encl ds)) /\ (!k. Key k NOTIN subs (encl ds))
Proof
  Induct >> TRY (Cases_on `h`) >> rw[encl_def, subs_def]
QED

Theorem subs_dl:
  (Sig k x IN subs (dl a v ds) <=> Sig k x = dl a v ds) /\
  Key k NOTIN subs (dl a v ds)
Proof
  rw[dl_def, subs_def, subs_encl] >> metis_tac[subs_encl]
QED

Theorem spies_cons[simp]:
  (spies kn (Says m :: tr) = m INSERT spies kn tr) /\
  (spies kn (Confirm a d :: tr) = spies kn tr) /\
  (spies kn (Seen c a v ds :: tr) = spies kn tr) /\
  (spies kn (EncTo c a d t :: tr) = spies kn tr)
Proof
  rw[spies_def, EXTENSION] >> metis_tac[]
QED

(* Honest keys never leak, and every honest signature was really issued. *)
Theorem honest_invariant:
  !bad kn tr. reach bad kn tr ==> clean bad kn ==>
    !a. a NOTIN bad ==>
      Key a NOTIN parts (spies kn tr) /\
      !x. Sig a x IN parts (spies kn tr) ==> MEM (Says (Sig a x)) tr
Proof
  Induct_on `reach` >> rw[] >>
  fs[clean_def, spies_def, parts_insert, subs_dl] >>
  rpt strip_tac >> fs[subs_dl] >> metis_tac[]
QED

Theorem honest_list_origin:
  reach bad kn tr /\ clean bad kn /\ a NOTIN bad /\
  derive (spies kn tr) (dl a v ds) ==> MEM (Says (dl a v ds)) tr
Proof
  rw[dl_def] >> drule derive_Sig >> metis_tac[honest_invariant, dl_def]
QED

Theorem encl_11:
  !ds ds'. encl ds = encl ds' <=> ds = ds'
Proof
  Induct >> gen_tac >> Cases_on `ds'` >>
  TRY (Cases_on `h`) >> TRY (Cases_on `h'`) >> rw[encl_def]
QED

Theorem dl_11:
  dl a v ds = dl a' v' ds' <=> a = a' /\ v = v' /\ ds = ds'
Proof
  rw[dl_def, encl_11] >> metis_tac[]
QED

(* ---- P1.2 Account ownership ------------------------------------------- *)
(* Any account entry an honest client will accept was signed by that       *)
(* account itself.                                                         *)
Theorem P1_2_account_ownership:
  reach bad kn tr /\ clean bad kn /\ a NOTIN bad /\
  MEM (Seen c a v ds) tr ==> MEM (Says (dl a v ds)) tr
Proof
  qsuff_tac `!bad kn tr. reach bad kn tr ==> clean bad kn ==>
     !c a v ds. a NOTIN bad /\ MEM (Seen c a v ds) tr ==>
                MEM (Says (dl a v ds)) tr` >- metis_tac[] >>
  Induct_on `reach` >> rw[] >> fs[] >>
  metis_tac[honest_list_origin, reach_rules]
QED

(* ---- P2.1 Consent ------------------------------------------------------ *)
(* A device appears in an honestly signed list, and so receives anything,  *)
(* only if the account's user confirmed it.                                *)
Theorem P2_1_consent_list:
  !bad kn tr. reach bad kn tr ==>
    !a v ds d t. MEM (Says (dl a v ds)) tr /\ a NOTIN bad /\ MEM (d,t) ds ==>
                 MEM (Confirm a d) tr
Proof
  Induct_on `reach` >> rw[] >> fs[dl_11] >> metis_tac[]
QED

(* ---- P2.5 Server cannot add devices -------------------------------------*)
Theorem P2_5_server_cannot_add_devices:
  !bad kn tr. reach bad kn tr ==> clean bad kn ==>
    !c a d now. MEM (EncTo c a d now) tr /\ a NOTIN bad ==>
      ?v ds t. MEM (Says (dl a v ds)) tr /\ MEM (d,t) ds /\ t <= now
Proof
  Induct_on `reach` >> rw[] >> fs[] >>
  TRY (metis_tac[]) >>
  metis_tac[P1_2_account_ownership, reach_rules]
QED

Theorem P2_1_consent:
  reach bad kn tr /\ clean bad kn /\ a NOTIN bad /\ MEM (EncTo c a d now) tr ==>
  MEM (Confirm a d) tr
Proof
  metis_tac[P2_5_server_cannot_add_devices, P2_1_consent_list]
QED

(* ---- P2.4 Activation delay ---------------------------------------------- *)
(* Nothing is sent to a device before the activation time in a list that    *)
(* the account really signed.                                                *)
Theorem P2_4_activation_delay:
  reach bad kn tr /\ clean bad kn /\ a NOTIN bad /\ MEM (EncTo c a d now) tr ==>
  ?v ds t. MEM (Says (dl a v ds)) tr /\ MEM (d,t) ds /\ t <= now
Proof
  metis_tac[P2_5_server_cannot_add_devices]
QED

(* ---- P2.6 Removal -------------------------------------------------------- *)
(* Once a contact has seen a list of version v without device d (a removal  *)
(* or a cancel), it encrypts to d only from a list of version >= v that      *)
(* contains d, that is, only if the account has re-added d since.            *)
Theorem P2_6_removal:
  reach bad kn (EncTo c a d now :: tr) /\
  MEM (Seen c a v ds) tr /\ (!t. ~MEM (d,t) ds) ==>
  ?v' ds' t. MEM (Seen c a v' ds') tr /\ v <= v' /\ MEM (d,t) ds' /\ t <= now
Proof
  simp[Once reach_cases] >> rw[] >> metis_tac[]
QED
