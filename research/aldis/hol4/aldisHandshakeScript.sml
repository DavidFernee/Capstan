(* ========================================================================= *)
(* Aldis P4: the hybrid handshake (P-384 ECDH x3-4 plus ML-KEM-1024).        *)
(*                                                                           *)
(* Agent a's identity keys: signing 4a, Diffie-Hellman 4a+1, KEM 4a+2.       *)
(* Keys an honest agent generates are numbers k with k MOD 4 = 3, fresh.    *)
(* The attacker is the server and network; agents in `bad` are compromised. *)
(* ========================================================================= *)
Theory aldisHandshake
Ancestors
  aldisDY arithmetic pred_set list

Definition sigk_def:
  sigk a = 4 * a
End

Definition idh_def:
  idh a = 4 * a + 1
End

(* Bob's signature on a prekey, typed by role: 12 SPK, 13 OPK, 14 ML-KEM. *)
Definition psig_def:
  psig b t k = Sig (sigk b) (Tag t (Pub k))
End

(* A transcript: a, b, SPK, optional OPK, KEM prekey, Alice's ephemeral,  *)
(* KEM ciphertext.                                                        *)
Datatype:
  hst = HS num num num (num option) num num msg
End

Definition encO_def:
  (encO NONE = Tag 13 (Num 0)) /\
  (encO (SOME k) = Tag 13 (Pub k))
End

(* Typed transcript encoding: every value carries its role tag. *)
Definition encT_def:
  encT (HS a b spk opk pq e ct) =
    Tag 20 (Pair (Tag 17 (Pub (idh a))) (Pair (Tag 18 (Pub (idh b)))
      (Pair (Tag 12 (Pub spk)) (Pair (encO opk) (Pair (Tag 14 (Pub pq))
      (Pair (Tag 15 (Pub e)) (Tag 16 ct)))))))
End

(* The four Diffie-Hellman values, as either side computes them. *)
Definition dhs_def:
  dhs (HS a b spk opk pq e ct) =
    Pair (dh (idh a) spk) (Pair (dh e (idh b)) (Pair (dh e spk)
      (case opk of NONE => Num 0 | SOME k => dh e k)))
End

(* The session key: KDF over the DH values, the KEM secret and a hash of *)
(* the whole transcript.                                                  *)
Definition kdf_def:
  kdf tx ss = Hash (Tag 10 (Pair (dhs tx) (Pair ss (Hash (encT tx)))))
End

(* Alice's initial message.  It names Alice's identity key, her ephemeral, *)
(* the ciphertext and the prekeys used, and carries the first AEAD message.*)
Definition initm_def:
  initm (HS a b spk opk pq e ct) x =
    Tag 21 (Pair (Pub (idh a)) (Pair (Pub e) (Pair ct
      (Pair (Pair (Pub spk) (Pair (encO opk) (Pub pq))) x))))
End

Definition opk_of_def:
  opk_of (HS a b spk opk pq e ct) = opk
End
Definition pq_of_def:
  pq_of (HS a b spk opk pq e ct) = pq
End
Definition ek_of_def:
  ek_of (HS a b spk opk pq e ct) = e
End
Definition ct_of_def:
  ct_of (HS a b spk opk pq e ct) = ct
End

Datatype:
  hev = Says msg
      | Gen num num                  (* agent generates private key k       *)
      | GenN num num                 (* agent generates secret nonce n      *)
      | AliceDone num num hst msg msg  (* Alice a to b: transcript, key,   *)
                                       (* and the initial message she sends *)
      | BobAccept num num hst msg    (* Bob b accepts a's initial message   *)
      | Retire num num               (* Bob b retires last-resort KEM key   *)
End

Definition spies_def:
  spies kn tr = kn UNION { m | MEM (Says m) tr \/
                               ?a b tx k. MEM (AliceDone a b tx k m) tr }
End

Inductive reach:
[~nil:]
  (!bad kn. reach bad kn [])
[~gen:]
  (!bad kn tr a k.
     reach bad kn tr /\ a NOTIN bad /\ k MOD 4 = 3 /\ Key k NOTIN parts kn /\
     (!b. ~MEM (Gen b k) tr) ==>
     reach bad kn (Gen a k :: tr))
[~genn:]
  (!bad kn tr a n.
     reach bad kn tr /\ a NOTIN bad /\ Nonce n NOTIN parts kn /\
     (!b. ~MEM (GenN b n) tr) ==>
     reach bad kn (GenN a n :: tr))
[~prekey:]
  (!bad kn tr b t k.
     reach bad kn tr /\ b NOTIN bad /\ MEM (Gen b k) tr /\
     (t = 12 \/ t = 13 \/ t = 14) /\ (!t'. ~MEM (Says (psig b t' k)) tr) ==>
     reach bad kn (Says (psig b t k) :: tr))
[~alice:]
  (!bad kn tr a b spk opk pq e n p.
     reach bad kn tr /\ a NOTIN bad /\
     derive (spies kn tr) (psig b 12 spk) /\
     derive (spies kn tr) (psig b 14 pq) /\
     (!k. opk = SOME k ==> derive (spies kn tr) (psig b 13 k)) /\
     MEM (Gen a e) tr /\ MEM (GenN a n) tr ==>
     reach bad kn
       (AliceDone a b (HS a b spk opk pq e (Kem pq (Nonce n)))
          (kdf (HS a b spk opk pq e (Kem pq (Nonce n))) (Nonce n))
          (initm (HS a b spk opk pq e (Kem pq (Nonce n)))
             (Senc (kdf (HS a b spk opk pq e (Kem pq (Nonce n))) (Nonce n))
                   (Num p))) :: tr))
[~bob:]
  (!bad kn tr a b spk opk pq e ss y.
     reach bad kn tr /\ b NOTIN bad /\
     derive (spies kn tr)
       (initm (HS a b spk opk pq e (Kem pq ss))
              (Senc (kdf (HS a b spk opk pq e (Kem pq ss)) ss) y)) /\
     MEM (Gen b spk) tr /\ MEM (Gen b pq) tr /\
     (!k. opk = SOME k ==> MEM (Gen b k) tr) /\ ~MEM (Retire b pq) tr /\
     (* one-time prekey: never used before *)
     (!k. opk = SOME k ==>
          !a' tx m'. MEM (BobAccept b a' tx m') tr ==> opk_of tx <> SOME k) /\
     (* last resort: replay cache of (EK, ciphertext) for this KEM key *)
     (opk = NONE ==>
          !a' tx m'. MEM (BobAccept b a' tx m') tr ==>
            ~(opk_of tx = NONE /\ pq_of tx = pq /\ ek_of tx = e /\
              ct_of tx = Kem pq ss)) ==>
     reach bad kn
       (BobAccept b a (HS a b spk opk pq e (Kem pq ss))
          (initm (HS a b spk opk pq e (Kem pq ss))
                 (Senc (kdf (HS a b spk opk pq e (Kem pq ss)) ss) y)) :: tr))
[~retire:]
  (!bad kn tr b pq. reach bad kn tr /\ b NOTIN bad ==>
     reach bad kn (Retire b pq :: tr))
End

(* The attacker starts with no honest identity key, no honest signature, *)
(* and no hashes, Diffie-Hellman values or ciphertexts.                  *)
Definition clean_def:
  clean bad kn <=>
    (!a. a NOTIN bad ==>
         Key (sigk a) NOTIN parts kn /\ Key (idh a) NOTIN parts kn /\
         !m. Sig (sigk a) m NOTIN parts kn) /\
    (!x. Hash x NOTIN parts kn) /\ (!x y. Dh x y NOTIN parts kn) /\
    (!k x. Senc k x NOTIN parts kn)
End

Theorem spies_nil[simp]:
  spies kn [] = kn
Proof
  rw[spies_def, EXTENSION]
QED

Theorem spies_cons[simp]:
  (spies kn (Says m :: tr) = m INSERT spies kn tr) /\
  (spies kn (Gen a k :: tr) = spies kn tr) /\
  (spies kn (GenN a n :: tr) = spies kn tr) /\
  (spies kn (AliceDone a b tx sk m :: tr) = m INSERT spies kn tr) /\
  (spies kn (BobAccept b a tx m :: tr) = spies kn tr) /\
  (spies kn (Retire b pq :: tr) = spies kn tr)
Proof
  rw[spies_def, EXTENSION] >> metis_tac[]
QED

Theorem subs_psig:
  subs (psig b t k) = {psig b t k; Tag t (Pub k); Pub k}
Proof
  rw[psig_def, subs_def, EXTENSION] >> metis_tac[]
QED

Theorem subs_encO:
  (Key k NOTIN subs (encO o')) /\ (Dh x y NOTIN subs (encO o')) /\
  (Hash h NOTIN subs (encO o')) /\ (Sig s m NOTIN subs (encO o')) /\
  (Senc j z NOTIN subs (encO o'))
Proof
  Cases_on `o'` >> rw[encO_def, subs_def]
QED

(* What the parts of an honest initial message can and cannot contain. *)
Theorem subs_initm:
  (Key k NOTIN subs (initm (HS a b spk opk pq e (Kem pq (Nonce n))) (Senc sk (Num p)))) /\
  (Dh x y NOTIN subs (initm (HS a b spk opk pq e (Kem pq (Nonce n))) (Senc sk (Num p)))) /\
  (Hash h NOTIN subs (initm (HS a b spk opk pq e (Kem pq (Nonce n))) (Senc sk (Num p)))) /\
  (Sig j m NOTIN subs (initm (HS a b spk opk pq e (Kem pq (Nonce n))) (Senc sk (Num p)))) /\
  (Senc jk z IN subs (initm (HS a b spk opk pq e (Kem pq (Nonce n))) (Senc sk (Num p)))
     <=> jk = sk /\ z = Num p)
Proof
  Cases_on `opk` >> rw[initm_def, subs_def, encO_def] >> metis_tac[]
QED

(* ---- Invariants ----------------------------------------------------------*)
Theorem invariants:
  !bad kn tr. reach bad kn tr ==> clean bad kn ==>
    (!k. Key k IN parts (spies kn tr) ==> Key k IN parts kn) /\
    (!x y. Dh x y NOTIN parts (spies kn tr)) /\
    (!x. Hash x NOTIN parts (spies kn tr)) /\
    (!b k. MEM (Gen b k) tr ==> Key k NOTIN parts kn /\ k MOD 4 = 3) /\
    (!b m. b NOTIN bad /\ Sig (sigk b) m IN parts (spies kn tr) ==>
           MEM (Says (Sig (sigk b) m)) tr) /\
    (!k x. Senc k x IN parts (spies kn tr) ==>
           ?a b tx m. MEM (AliceDone a b tx k m) tr)
Proof
  Induct_on `reach` >> rpt conj_tac >> rpt gen_tac >> rpt strip_tac >>
  gvs[clean_def, parts_insert, subs_psig, subs_initm, subs_encO] >>
  TRY (fs[psig_def, sigk_def] >> NO_TAC) >>
  metis_tac[]
QED

Theorem idh_mod:
  idh a MOD 4 = 1
Proof
  `idh a = a * 4 + 1` by simp[idh_def] >> simp[MOD_MULT]
QED

(* The attacker can never compute Alice's DH value with an honest Bob's SPK. *)
Theorem no_dh1:
  reach bad kn tr /\ clean bad kn /\ a NOTIN bad /\ MEM (Gen b spk) tr ==>
  ~synth (parts (spies kn tr)) (dh (idh a) spk)
Proof
  strip_tac >> drule invariants >> impl_tac >- simp[] >> strip_tac >>
  `Key spk NOTIN parts kn /\ spk MOD 4 = 3` by metis_tac[] >>
  `idh a MOD 4 = 1` by simp[idh_mod] >>
  `idh a <> spk` by (CCONTR_TAC >> gvs[]) >>
  `Key (idh a) NOTIN parts kn` by fs[clean_def] >>
  simp[dh_def] >> strip_tac >> drule synth_Dh >>
  rw[MIN_DEF, MAX_DEF] >> metis_tac[]
QED

Theorem no_kdf:
  reach bad kn tr /\ clean bad kn /\ a NOTIN bad /\ MEM (Gen b spk) tr ==>
  ~synth (parts (spies kn tr)) (kdf (HS a b spk opk pq e ct) ss)
Proof
  strip_tac >> drule_all no_dh1 >> drule invariants >> rw[] >>
  rw[kdf_def, dhs_def, synth_Hash, synth_Tag, synth_Pair] >>
  CCONTR_TAC >> fs[] >>
  metis_tac[parts_closed, subs_def, IN_INSERT, IN_UNION, subs_refl, dh_def]
QED

Theorem encO_11:
  encO x = encO y <=> x = y
Proof
  Cases_on `x` >> Cases_on `y` >> rw[encO_def]
QED

Theorem encT_11:
  encT tx = encT tx' <=> tx = tx'
Proof
  Cases_on `tx` >> Cases_on `tx'` >> rw[encT_def, encO_11, idh_def] >>
  eq_tac >> rw[]
QED

(* ---- P4.5 No re-encapsulation or key confusion ------------------------- *)
(* The session key determines the whole transcript, every key in its role  *)
(* and the KEM ciphertext, and the KEM secret.  So two sessions that share  *)
(* a KEM secret but differ in any key or ciphertext have different keys,   *)
(* and a prekey signature for one role is never valid for another.         *)
Theorem P4_5_binding:
  (!tx1 tx2 s1 s2. kdf tx1 s1 = kdf tx2 s2 <=> tx1 = tx2 /\ s1 = s2) /\
  (!b t k b' t' k'. psig b t k = psig b' t' k' <=> b = b' /\ t = t' /\ k = k')
Proof
  rw[kdf_def, encT_11, psig_def, sigk_def] >> eq_tac >> rw[]
QED

Theorem initm_11:
  initm (HS a b spk opk pq e ct) x = initm (HS a' b' spk' opk' pq' e' ct') x'
  <=> a = a' /\ spk = spk' /\ opk = opk' /\ pq = pq' /\ e = e' /\ ct = ct' /\
      x = x'
Proof
  rw[initm_def, encO_11, idh_def] >> eq_tac >> rw[]
QED

Theorem reach_cons:
  reach bad kn (ev::tr) ==> reach bad kn tr
Proof
  simp[Once reach_cases] >> rw[] >> fs[]
QED

Theorem reach_suffix:
  !t2 t1. reach bad kn (t2 ++ t1) ==> reach bad kn t1
Proof
  Induct >> rw[] >> metis_tac[reach_cons]
QED

Theorem derive_initm_senc:
  derive h (initm tx x) ==> derive h x
Proof
  Cases_on `tx` >> rw[initm_def] >>
  metis_tac[derive_rules]
QED

Theorem done_form:
  !bad kn tr. reach bad kn tr ==>
    !a b tx k m. MEM (AliceDone a b tx k m) tr ==>
      ?spk opk pq e n. tx = HS a b spk opk pq e (Kem pq (Nonce n)) /\
                       k = kdf tx (Nonce n)
Proof
  Induct_on `reach` >> rw[] >> gvs[] >> metis_tac[]
QED

Theorem accept_form:
  !bad kn tr. reach bad kn tr ==>
    !a b tx m. MEM (BobAccept b a tx m) tr ==>
      ?spk opk pq e ss y. tx = HS a b spk opk pq e (Kem pq ss) /\
                          m = initm tx (Senc (kdf tx ss) y) /\
                          MEM (Gen b pq) tr
Proof
  Induct_on `reach` >> rw[] >> gvs[] >> metis_tac[]
QED

(* ---- P4.4 Transcript agreement ---------------------------------------- *)
(* If honest Bob accepts an initial message from honest Alice, Alice ran   *)
(* the protocol with Bob and exactly the same transcript.                   *)
Theorem bob_agree:
  reach bad kn (BobAccept b a tx m :: tr) /\ clean bad kn /\ a NOTIN bad ==>
  ?k m'. MEM (AliceDone a b tx k m') tr
Proof
  simp[Once reach_cases] >> strip_tac >> gvs[] >>
  drule derive_initm_senc >> strip_tac >>
  drule derive_Senc >> strip_tac
  >- (drule_all invariants >> strip_tac >>
      `?a' b' tx' m'. MEM (AliceDone a' b' tx'
          (kdf (HS a b spk opk pq e (Kem pq ss)) ss) m') tr` by metis_tac[] >>
      drule_all done_form >> strip_tac >> gvs[P4_5_binding] >> metis_tac[]) >>
  metis_tac[no_kdf]
QED

Theorem P4_4_transcript_agreement:
  reach bad kn tr /\ clean bad kn /\ a NOTIN bad /\
  MEM (BobAccept b a tx m) tr ==> ?k m'. MEM (AliceDone a b tx k m') tr
Proof
  strip_tac >>
  qpat_x_assum `MEM _ _` (strip_assume_tac o REWRITE_RULE[MEM_SPLIT]) >>
  gvs[] >>
  `reach bad kn (BobAccept b a tx m :: l2)`
     by metis_tac[reach_suffix, APPEND_ASSOC, APPEND] >>
  drule_all bob_agree >> rw[] >> metis_tac[MEM_APPEND, MEM]
QED

(* ---- P4.7 Replay rejection ---------------------------------------------- *)
(* Bob accepts any given initial message at most once.                       *)
Theorem P4_7_replay_rejection:
  reach bad kn (BobAccept b a tx m :: tr) ==> ~?a' tx'. MEM (BobAccept b a' tx' m) tr
Proof
  simp[Once reach_cases] >> strip_tac >> gvs[] >> rpt strip_tac >>
  drule_all accept_form >> strip_tac >> gvs[initm_11] >>
  Cases_on `opk` >> fs[] >> res_tac >>
  fs[opk_of_def, pq_of_def, ek_of_def, ct_of_def]
QED

(* ---- P4.8 Fail closed ---------------------------------------------------- *)
(* No session completes without an ML-KEM contribution: Alice's key always *)
(* includes a secret encapsulated to a KEM prekey that an honest Bob really *)
(* signed, and Bob's key always includes what he decapsulated with his own  *)
(* KEM prekey.  There is no classical-only path.                           *)
Theorem P4_8_fail_closed_alice:
  !bad kn tr. reach bad kn tr ==> clean bad kn ==>
    !a b tx k m. MEM (AliceDone a b tx k m) tr ==>
      ?spk opk pq e n.
        tx = HS a b spk opk pq e (Kem pq (Nonce n)) /\ k = kdf tx (Nonce n) /\
        MEM (GenN a n) tr /\
        (b NOTIN bad ==> MEM (Says (psig b 14 pq)) tr)
Proof
  Induct_on `reach` >> rw[] >> gvs[] >> TRY (metis_tac[]) >>
  strip_tac >> drule_all invariants >> strip_tac >>
  fs[psig_def] >> drule derive_Sig >> rw[] >> fs[clean_def] >>
  metis_tac[]
QED

Theorem P4_8_fail_closed_bob:
  reach bad kn tr /\ MEM (BobAccept b a tx m) tr ==>
  ?spk opk pq e ss y.
    tx = HS a b spk opk pq e (Kem pq ss) /\
    m = initm tx (Senc (kdf tx ss) y) /\ MEM (Gen b pq) tr
Proof
  metis_tac[accept_form]
QED
