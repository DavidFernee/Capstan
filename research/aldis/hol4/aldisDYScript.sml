(* ========================================================================= *)
(* Aldis: symbolic (Dolev-Yao) message algebra shared by every protocol      *)
(* model.  The attacker controls the network and can apply every operation   *)
(* in `derive`.  The main result, derive_synth_parts, bounds what it can      *)
(* learn: anything it derives can be built from parts of what it has seen.   *)
(* ========================================================================= *)
Theory aldisDY
Ancestors
  arithmetic pred_set list

(* Messages.  Keys are numbered: Key k is a private key or symmetric secret, *)
(* Pub k the matching public key.  Tag t m is a typed encoding: tag t names  *)
(* the algorithm and role of m, so values of different roles never collide. *)
Datatype:
  msg = Agent num
      | Num num
      | Nonce num
      | Key num
      | Pub num
      | Tag num msg
      | Pair msg msg
      | Hash msg
      | Sig num msg
      | Senc msg msg
      | Kem num msg
      | Dh num num
End

(* Diffie-Hellman shared value of private key a and public key Pub b.       *)
(* Normalised so that dh a b = dh b a.                                       *)
Definition dh_def:
  dh a b = Dh (MIN a b) (MAX a b)
End

Theorem dh_comm:
  dh a b = dh b a
Proof
  rw[dh_def, MIN_DEF, MAX_DEF]
QED

Theorem dh_eq_Dh:
  dh a b = Dh x y ==> a = x \/ a = y
Proof
  rw[dh_def, MIN_DEF, MAX_DEF] >> rw[]
QED

(* Sub-messages visible to someone who sees m, treating every ciphertext as *)
(* if it were open (an over-approximation).  Hashes are never opened.       *)
Definition subs_def:
  (subs (Tag t m) = (Tag t m) INSERT subs m) /\
  (subs (Pair a b) = (Pair a b) INSERT (subs a UNION subs b)) /\
  (subs (Sig k m) = (Sig k m) INSERT subs m) /\
  (subs (Senc k m) = (Senc k m) INSERT subs m) /\
  (subs (Kem p m) = (Kem p m) INSERT subs m) /\
  (subs x = {x})
End

Theorem subs_refl[simp]:
  !m. m IN subs m
Proof
  Cases >> rw[subs_def]
QED

Theorem subs_trans:
  !x y z. y IN subs x /\ z IN subs y ==> z IN subs x
Proof
  Induct >> rw[subs_def] >> fs[subs_def] >> metis_tac[]
QED

Definition parts_def:
  parts H = { y | ?x. x IN H /\ y IN subs x }
End

Theorem parts_union[simp]:
  parts (A UNION B) = parts A UNION parts B
Proof
  rw[parts_def, EXTENSION] >> metis_tac[]
QED

Theorem parts_insert:
  parts (m INSERT H) = subs m UNION parts H
Proof
  rw[parts_def, EXTENSION] >> metis_tac[]
QED

Theorem parts_empty[simp]:
  parts {} = {}
Proof
  rw[parts_def, EXTENSION]
QED

Theorem parts_inc:
  m IN H ==> m IN parts H
Proof
  rw[parts_def] >> metis_tac[subs_refl]
QED

Theorem parts_closed:
  y IN parts H /\ z IN subs y ==> z IN parts H
Proof
  rw[parts_def] >> metis_tac[subs_trans]
QED

(* What can be built from a set G of known messages. *)
Inductive synth:
[~inj:]   (!G m. m IN G ==> synth G m)
[~agent:] (!G n. synth G (Agent n))
[~num:]   (!G n. synth G (Num n))
[~pub:]   (!G k. synth G (Pub k))
[~tag:]   (!G t m. synth G m ==> synth G (Tag t m))
[~pair:]  (!G a b. synth G a /\ synth G b ==> synth G (Pair a b))
[~hash:]  (!G m. synth G m ==> synth G (Hash m))
[~sig:]   (!G k m. Key k IN G /\ synth G m ==> synth G (Sig k m))
[~senc:]  (!G k m. synth G k /\ synth G m ==> synth G (Senc k m))
[~kem:]   (!G p m. synth G m ==> synth G (Kem p m))
[~dh:]    (!G a b. Key a IN G ==> synth G (dh a b))
End

Theorem synth_Key[simp]:
  synth G (Key k) <=> Key k IN G
Proof
  simp[Once synth_cases, dh_def]
QED

Theorem synth_Nonce[simp]:
  synth G (Nonce n) <=> Nonce n IN G
Proof
  simp[Once synth_cases, dh_def]
QED

Theorem synth_Tag:
  synth G (Tag t m) <=> Tag t m IN G \/ synth G m
Proof
  simp[Once synth_cases, dh_def] >> metis_tac[]
QED

Theorem synth_Pair:
  synth G (Pair a b) <=> Pair a b IN G \/ (synth G a /\ synth G b)
Proof
  simp[Once synth_cases, dh_def] >> metis_tac[]
QED

Theorem synth_Hash:
  synth G (Hash m) <=> Hash m IN G \/ synth G m
Proof
  simp[Once synth_cases, dh_def] >> metis_tac[]
QED

Theorem synth_Sig:
  synth G (Sig k m) <=> Sig k m IN G \/ (Key k IN G /\ synth G m)
Proof
  simp[Once synth_cases, dh_def] >> metis_tac[]
QED

Theorem synth_Senc:
  synth G (Senc k m) <=> Senc k m IN G \/ (synth G k /\ synth G m)
Proof
  simp[Once synth_cases, dh_def] >> metis_tac[]
QED

Theorem synth_Kem:
  synth G (Kem p m) <=> Kem p m IN G \/ synth G m
Proof
  simp[Once synth_cases, dh_def] >> metis_tac[]
QED

Theorem synth_Dh:
  synth G (Dh x y) ==> Dh x y IN G \/ Key x IN G \/ Key y IN G
Proof
  simp[Once synth_cases] >> rw[] >> metis_tac[dh_eq_Dh]
QED

(* The attacker's full deductive power over what it has seen, H. *)
Inductive derive:
[~inj:]    (!H m. m IN H ==> derive H m)
[~agent:]  (!H n. derive H (Agent n))
[~num:]    (!H n. derive H (Num n))
[~pub:]    (!H k. derive H (Pub k))
[~tag:]    (!H t m. derive H m ==> derive H (Tag t m))
[~untag:]  (!H t m. derive H (Tag t m) ==> derive H m)
[~pair:]   (!H a b. derive H a /\ derive H b ==> derive H (Pair a b))
[~fst:]    (!H a b. derive H (Pair a b) ==> derive H a)
[~snd:]    (!H a b. derive H (Pair a b) ==> derive H b)
[~hash:]   (!H m. derive H m ==> derive H (Hash m))
[~sig:]    (!H k m. derive H (Key k) /\ derive H m ==> derive H (Sig k m))
[~sigmsg:] (!H k m. derive H (Sig k m) ==> derive H m)
[~senc:]   (!H k m. derive H k /\ derive H m ==> derive H (Senc k m))
[~sdec:]   (!H k m. derive H (Senc k m) /\ derive H k ==> derive H m)
[~kem:]    (!H p m. derive H m ==> derive H (Kem p m))
[~kdec:]   (!H p m. derive H (Kem p m) /\ derive H (Key p) ==> derive H m)
[~dh:]     (!H a b. derive H (Key a) ==> derive H (dh a b))
End

(* Main lemma: everything the attacker derives is built from parts of H. *)
Theorem derive_synth_parts:
  !H m. derive H m ==> synth (parts H) m
Proof
  Induct_on `derive` >> rw[] >>
  TRY (metis_tac[synth_rules, parts_inc]) >>
  fs[synth_Tag, synth_Pair, synth_Sig, synth_Senc, synth_Kem] >>
  metis_tac[synth_rules, parts_closed, subs_def, IN_INSERT, IN_UNION,
            subs_refl]
QED

(* Corollaries used by every protocol model. *)
Theorem derive_Sig:
  derive H (Sig k m) ==> Sig k m IN parts H \/ Key k IN parts H
Proof
  metis_tac[derive_synth_parts, synth_Sig]
QED

Theorem derive_Senc:
  derive H (Senc k m) ==> Senc k m IN parts H \/ synth (parts H) k
Proof
  metis_tac[derive_synth_parts, synth_Senc]
QED

Theorem derive_Key:
  derive H (Key k) ==> Key k IN parts H
Proof
  metis_tac[derive_synth_parts, synth_Key]
QED

Theorem derive_Nonce:
  derive H (Nonce n) ==> Nonce n IN parts H
Proof
  metis_tac[derive_synth_parts, synth_Nonce]
QED
