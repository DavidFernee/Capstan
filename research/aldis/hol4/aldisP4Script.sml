open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisKDFTheory aldisLib;

val _ = new_theory "aldisP4";

(* The P4 key schedule, one session. Alice's identity ia and ephemeral ea;
   Bob's identity ib, signed prekey spk and one-time prekey opk (all
   elliptic-curve scalars); Bob's ML-KEM prekey pq. The session key is
   KDF (DH1, DH2, DH3, DH4, ss) applied to the transcript. *)
Definition p4_tr_def:
  p4_tr pub ia ib spk opk ea pqpk ct =
    (pub ia, pub ib, pub spk, pub opk, pub ea, pqpk, ct)
End

Definition p4_sk_def:
  p4_sk pub dh ia ib spk opk ea ss tr KDF =
    KDF (dh ia (pub spk), dh ea (pub ib), dh ea (pub spk), dh ea (pub opk),
         ss) tr
End

(* The adversary sees the transcript and whatever the scenario leaks. fin
   gives the adversary either the session key or a random one. *)
Definition p4_game_def:
  p4_game sc pub dh kg enc KDF leak fin =
    bind (unif sc) (\ia. bind (unif sc) (\ib. bind (unif sc) (\spk.
    bind (unif sc) (\opk. bind (unif sc) (\ea. bind kg (\pq.
    bind (enc (FST pq)) (\cs.
      fin (p4_tr pub ia ib spk opk ea (FST pq) (FST cs),
           leak ia ib spk opk ea (SND pq))
          (p4_sk pub dh ia ib spk opk ea (SND cs)
             (p4_tr pub ia ib spk opk ea (FST pq) (FST cs)) KDF))))))))
End

Definition p4_real_def:
  p4_real A = \vw sk. A vw sk
End

Definition p4_rand_def:
  p4_rand outs A = \vw (sk : 'o). bind (unif outs) (\o'. A vw o')
End

Definition p4_adv_def:
  p4_adv sc pub dh kg enc KDF leak outs A =
    abs (win (p4_game sc pub dh kg enc KDF leak (p4_real A)) -
         win (p4_game sc pub dh kg enc KDF leak (p4_rand outs A)))
End


val p4_defs = [p4_adv_def, kdf_adv_def, kdf_real_def, kdf_rand_def,
               p4_game_def, p4_real_def, p4_rand_def, p4_tr_def, p4_sk_def,
               dh_setup_def, kem_setup_def, v_def, k_def, r_def, win_def,
               pr_def, ex_bind, ex_ret];

(* Scenario DH3: both identity keys, the one-time prekey and the ML-KEM
   secret are revealed; Alice's ephemeral and Bob's signed prekey are not.
   This is the main case of P4.1, and P4.3 (classical). *)
Definition leak3_def: leak3 ia ib spk opk ea pqsk = (ia, ib, opk, pqsk)
End
Definition rest3_def:
  rest3 sc kg enc =
    bind (unif sc) (\ia. bind (unif sc) (\ib. bind (unif sc) (\opk.
    bind kg (\pq. bind (enc (FST pq)) (\cs. ret (ia, ib, opk, pq, cs))))))
End
Definition view3_def:
  view3 pub X Y (ia, ib, opk, pq, cs) =
    ((pub ia, pub ib, Y, pub opk, X, FST pq, FST cs), (ia, ib, opk, SND pq))
End
Definition rin3_def:
  rin3 pub dh X Y (ia, ib, opk, pq, cs) =
    ((dh ia Y, dh ib X, dh opk X, SND cs),
     (pub ia, pub ib, Y, pub opk, X, FST pq, FST cs))
End
Definition kdf3_def:
  kdf3 KDF g ((d1, d2, d4, ss), tr) = KDF (d1, d2, g, d4, ss) tr
End

Theorem P4_dh3:
  !sc pub dh elems kg enc KDF outs A.
    (!x y. dh y (pub x) = dh x (pub y)) ==>
    p4_adv sc pub dh kg enc KDF leak3 outs A <=
      ddh_adv sc pub dh elems
        (dred (rest3 sc kg enc) (view3 pub) (rin3 pub dh) (kdf3 KDF) A) +
      prf_adv (kdf3 KDF) elems outs
        (kred_C1 (dh_setup sc pub dh (rest3 sc kg enc) (view3 pub)
                           (rin3 pub dh))) A
Proof
  rpt strip_tac >>
  `p4_adv sc pub dh kg enc KDF leak3 outs A =
   kdf_adv (dh_setup sc pub dh (rest3 sc kg enc) (view3 pub) (rin3 pub dh))
           (kdf3 KDF) outs A` by
    (rewrite_tac[p4_adv_def, kdf_adv_def] >> AP_TERM_TAC >>
     `!a b c d. a = c /\ b = d ==> a - b = c - d` by rw[] >>
     pop_assum irule >>
     simp ([leak3_def, rest3_def, view3_def, rin3_def, kdf3_def] @ p4_defs) >>
     conj_tac >> EXS_TAC (simp[] >> NO_TAC)) >>
  pop_assum SUBST1_TAC >> irule dh_secret
QED

(* Scenario DH1: Alice's ephemeral, Bob's identity and one-time prekey and the ML-KEM secret are revealed; Alice's identity and Bob's signed prekey are not (P4.1, ephemeral leakage). *)
Definition leak1_def: leak1 ia ib spk opk ea pqsk = (ib, opk, ea, pqsk)
End
Definition rest1_def:
  rest1 sc kg enc =
    bind (unif sc) (\ib. bind (unif sc) (\opk. bind (unif sc) (\ea. 
    bind kg (\pq. bind (enc (FST pq)) (\cs. ret (ib, opk, ea, pq, cs))))))
End
Definition view1_def:
  view1 pub X Y (ib, opk, ea, pq, cs) = ((X, pub ib, Y, pub opk, pub ea, FST pq, FST cs), (ib, opk, ea, SND pq))
End
Definition rin1_def:
  rin1 pub dh X Y (ib, opk, ea, pq, cs) = ((dh ea (pub ib), dh ea Y, dh ea (pub opk), SND cs), (X, pub ib, Y, pub opk, pub ea, FST pq, FST cs))
End
Definition kdf1_def:
  kdf1 KDF g ((d2, d3, d4, ss), tr) = KDF (g, d2, d3, d4, ss) tr
End

Theorem P4_dh1:
  !sc pub dh elems kg enc KDF outs A.
    (!x y. dh y (pub x) = dh x (pub y)) ==>
    p4_adv sc pub dh kg enc KDF leak1 outs A <=
      ddh_adv sc pub dh elems
        (dred (rest1 sc kg enc) (view1 pub) (rin1 pub dh) (kdf1 KDF) A) +
      prf_adv (kdf1 KDF) elems outs
        (kred_C1 (dh_setup sc pub dh (rest1 sc kg enc) (view1 pub)
                           (rin1 pub dh))) A
Proof
  rpt strip_tac >>
  `p4_adv sc pub dh kg enc KDF leak1 outs A =
   kdf_adv (dh_setup sc pub dh (rest1 sc kg enc) (view1 pub) (rin1 pub dh))
           (kdf1 KDF) outs A` by
    (rewrite_tac[p4_adv_def, kdf_adv_def] >> AP_TERM_TAC >>
     `!a b c d. a = c /\ b = d ==> a - b = c - d` by rw[] >>
     pop_assum irule >>
     simp ([leak1_def, rest1_def, view1_def, rin1_def, kdf1_def] @ p4_defs) >>
     conj_tac >> EXS_TAC (simp[] >> NO_TAC)) >>
  pop_assum SUBST1_TAC >> irule dh_secret
QED

(* Scenario DH2: Alice's identity, Bob's signed and one-time prekeys and the ML-KEM secret are revealed; Alice's ephemeral and Bob's identity are not (P4.1). *)
Definition leak2_def: leak2 ia ib spk opk ea pqsk = (ia, spk, opk, pqsk)
End
Definition rest2_def:
  rest2 sc kg enc =
    bind (unif sc) (\ia. bind (unif sc) (\spk. bind (unif sc) (\opk. 
    bind kg (\pq. bind (enc (FST pq)) (\cs. ret (ia, spk, opk, pq, cs))))))
End
Definition view2_def:
  view2 pub X Y (ia, spk, opk, pq, cs) = ((pub ia, Y, pub spk, pub opk, X, FST pq, FST cs), (ia, spk, opk, SND pq))
End
Definition rin2_def:
  rin2 pub dh X Y (ia, spk, opk, pq, cs) = ((dh ia (pub spk), dh spk X, dh opk X, SND cs), (pub ia, Y, pub spk, pub opk, X, FST pq, FST cs))
End
Definition kdf2_def:
  kdf2 KDF g ((d1, d3, d4, ss), tr) = KDF (d1, g, d3, d4, ss) tr
End

Theorem P4_dh2:
  !sc pub dh elems kg enc KDF outs A.
    (!x y. dh y (pub x) = dh x (pub y)) ==>
    p4_adv sc pub dh kg enc KDF leak2 outs A <=
      ddh_adv sc pub dh elems
        (dred (rest2 sc kg enc) (view2 pub) (rin2 pub dh) (kdf2 KDF) A) +
      prf_adv (kdf2 KDF) elems outs
        (kred_C1 (dh_setup sc pub dh (rest2 sc kg enc) (view2 pub)
                           (rin2 pub dh))) A
Proof
  rpt strip_tac >>
  `p4_adv sc pub dh kg enc KDF leak2 outs A =
   kdf_adv (dh_setup sc pub dh (rest2 sc kg enc) (view2 pub) (rin2 pub dh))
           (kdf2 KDF) outs A` by
    (rewrite_tac[p4_adv_def, kdf_adv_def] >> AP_TERM_TAC >>
     `!a b c d. a = c /\ b = d ==> a - b = c - d` by rw[] >>
     pop_assum irule >>
     simp ([leak2_def, rest2_def, view2_def, rin2_def, kdf2_def] @ p4_defs) >>
     conj_tac >> EXS_TAC (simp[] >> NO_TAC)) >>
  pop_assum SUBST1_TAC >> irule dh_secret
QED

(* Scenario DH4: both identity keys, the signed prekey and the ML-KEM secret are revealed; Alice's ephemeral and the one-time prekey are not, having been erased (P4.6, forward secrecy). *)
Definition leak4_def: leak4 ia ib spk opk ea pqsk = (ia, ib, spk, pqsk)
End
Definition rest4_def:
  rest4 sc kg enc =
    bind (unif sc) (\ia. bind (unif sc) (\ib. bind (unif sc) (\spk. 
    bind kg (\pq. bind (enc (FST pq)) (\cs. ret (ia, ib, spk, pq, cs))))))
End
Definition view4_def:
  view4 pub X Y (ia, ib, spk, pq, cs) = ((pub ia, pub ib, pub spk, Y, X, FST pq, FST cs), (ia, ib, spk, SND pq))
End
Definition rin4_def:
  rin4 pub dh X Y (ia, ib, spk, pq, cs) = ((dh ia (pub spk), dh ib X, dh spk X, SND cs), (pub ia, pub ib, pub spk, Y, X, FST pq, FST cs))
End
Definition kdf4_def:
  kdf4 KDF g ((d1, d2, d3, ss), tr) = KDF (d1, d2, d3, g, ss) tr
End

Theorem P4_dh4:
  !sc pub dh elems kg enc KDF outs A.
    (!x y. dh y (pub x) = dh x (pub y)) ==>
    p4_adv sc pub dh kg enc KDF leak4 outs A <=
      ddh_adv sc pub dh elems
        (dred (rest4 sc kg enc) (view4 pub) (rin4 pub dh) (kdf4 KDF) A) +
      prf_adv (kdf4 KDF) elems outs
        (kred_C1 (dh_setup sc pub dh (rest4 sc kg enc) (view4 pub)
                           (rin4 pub dh))) A
Proof
  rpt strip_tac >>
  `p4_adv sc pub dh kg enc KDF leak4 outs A =
   kdf_adv (dh_setup sc pub dh (rest4 sc kg enc) (view4 pub) (rin4 pub dh))
           (kdf4 KDF) outs A` by
    (rewrite_tac[p4_adv_def, kdf_adv_def] >> AP_TERM_TAC >>
     `!a b c d. a = c /\ b = d ==> a - b = c - d` by rw[] >>
     pop_assum irule >>
     simp ([leak4_def, rest4_def, view4_def, rin4_def, kdf4_def] @ p4_defs) >>
     conj_tac >> EXS_TAC (simp[] >> NO_TAC)) >>
  pop_assum SUBST1_TAC >> irule dh_secret
QED

(* Scenario KEM: every elliptic-curve secret is revealed, as to a quantum
   adversary; the ML-KEM secret is not (P4.2, harvest now, decrypt later;
   P4.3 post-quantum). *)
Definition leak5_def: leak5 ia ib spk opk ea (pqsk : 'pqsk) = (ia, ib, spk, opk, ea)
End
Definition rest5_def:
  rest5 sc =
    bind (unif sc) (\ia. bind (unif sc) (\ib. bind (unif sc) (\spk.
    bind (unif sc) (\opk. bind (unif sc) (\ea. ret (ia, ib, spk, opk, ea))))))
End
Definition view5_def:
  view5 pub pk ct (ia, ib, spk, opk, ea) =
    ((pub ia, pub ib, pub spk, pub opk, pub ea, pk, ct), (ia, ib, spk, opk, ea))
End
Definition rin5_def:
  rin5 pub dh pk ct (ia, ib, spk, opk, ea) =
    ((dh ia (pub spk), dh ea (pub ib), dh ea (pub spk), dh ea (pub opk)),
     (pub ia, pub ib, pub spk, pub opk, pub ea, pk, ct))
End
Definition kdf5_def:
  kdf5 KDF g ((d1, d2, d3, d4), tr) = KDF (d1, d2, d3, d4, g) tr
End

Theorem P4_kem:
  !sc pub dh kg enc keys KDF outs A.
    p4_adv sc pub dh kg enc KDF leak5 outs A <=
      kem_adv kg enc keys
        (kred (rest5 sc) (view5 pub) (rin5 pub dh) (kdf5 KDF) A) +
      prf_adv (kdf5 KDF) keys outs
        (kred_C1 (kem_setup kg enc (rest5 sc) (view5 pub) (rin5 pub dh))) A
Proof
  rpt strip_tac >>
  `p4_adv sc pub dh kg enc KDF leak5 outs A =
   kdf_adv (kem_setup kg enc (rest5 sc) (view5 pub) (rin5 pub dh))
           (kdf5 KDF) outs A` by
    (rewrite_tac[p4_adv_def, kdf_adv_def] >> AP_TERM_TAC >>
     `!a b c d. a = c /\ b = d ==> a - b = c - d` by rw[] >>
     pop_assum irule >>
     simp ([leak5_def, rest5_def, view5_def, rin5_def, kdf5_def] @ p4_defs) >>
     conj_tac >> EXS_TAC (simp[] >> NO_TAC)) >>
  pop_assum SUBST1_TAC >> irule kem_secret
QED

val _ = export_theory();
