open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisKDFTheory
     aldisP4Theory aldisLib;

val _ = new_theory "aldisODH";

(* PRF-ODH (multi-query on the u side), as used in the TLS 1.3 analyses.
   The adversary sees pub u and pub v, picks a point xs, and gets
   H (dh u (pub v)) xs or a random value, with an oracle returning
   H (dh u S) x for any (S, x) but (pub v, xs). *)
Definition odh_orc_def:
  odh_orc dh H u V xs =
    \q. if q = (V, xs) then NONE else SOME (H (dh u (FST q)) (SND q))
End

Definition odh_real_def:
  odh_real sc pub dh H A0 A =
    bind (unif sc) (\u. bind (unif sc) (\v. bind (A0 (pub u) (pub v)) (\sx.
      A (FST sx) (H (dh u (pub v)) (SND sx))
        (odh_orc dh H u (pub v) (SND sx)))))
End

Definition odh_rand_def:
  odh_rand sc pub dh H outs A0 A =
    bind (unif sc) (\u. bind (unif sc) (\v. bind (A0 (pub u) (pub v)) (\sx.
      bind (unif outs) (\r. A (FST sx) r (odh_orc dh H u (pub v) (SND sx))))))
End

Definition odh_adv_def:
  odh_adv sc pub dh H outs A0 A =
    abs (win (odh_real sc pub dh H A0 A) - win (odh_rand sc pub dh H outs A0 A))
End

(* P4 against an active attacker, classical case (scenario DH4). Both
   identity keys, the signed prekey and the ML-KEM secret are revealed;
   Alice's ephemeral ea and Bob's one-time prekey opk are not. Bob uses opk
   in exactly one session; the attacker may run that session itself, with
   any ephemeral S and any transcript, any number of times, and learn its
   key. It may also supply Bob's other inputs, which it can compute anyway
   from the revealed keys. Only the test session's own match is refused. *)
Definition kdf4_def:
  kdf4 KDF g ((d1, d2, d3, ss), tr) = KDF (d1, d2, d3, g, ss) tr
End

Definition p4act_game_def:
  p4act_game sc pub dh kg enc KDF fin =
    bind (unif sc) (\ia. bind (unif sc) (\ib. bind (unif sc) (\spk.
    bind (unif sc) (\opk. bind (unif sc) (\ea. bind kg (\pq.
    bind (enc (FST pq)) (\cs.
      fin (p4_tr pub ia ib spk opk ea (FST pq) (FST cs), (ia, ib, spk, SND pq))
          (p4_sk pub dh ia ib spk opk ea (SND cs)
             (p4_tr pub ia ib spk opk ea (FST pq) (FST cs)) KDF)
          (odh_orc dh (kdf4 KDF) opk (pub ea)
             ((dh ia (pub spk), dh ea (pub ib), dh ea (pub spk), SND cs),
              p4_tr pub ia ib spk opk ea (FST pq) (FST cs))))))))))
End

Definition p4act_adv_def:
  p4act_adv sc pub dh kg enc KDF outs A =
    abs (win (p4act_game sc pub dh kg enc KDF (\vw sk orc. A vw sk orc)) -
         win (p4act_game sc pub dh kg enc KDF
                (\vw sk orc. bind (unif outs) (\r. A vw r orc))))
End

(* The reduction: it makes every key but ea and opk itself. *)
Definition odhA0_def:
  odhA0 sc pub dh kg enc U V =
    bind (unif sc) (\ia. bind (unif sc) (\ib. bind (unif sc) (\spk.
    bind kg (\pq. bind (enc (FST pq)) (\cs.
      ret (((pub ia, pub ib, pub spk, U, V, FST pq, FST cs),
            (ia, ib, spk, SND pq)),
           ((dh ia (pub spk), dh ib V, dh spk V, SND cs),
            (pub ia, pub ib, pub spk, U, V, FST pq, FST cs))))))))
End

Theorem P4_active_classical:
  !sc pub dh kg enc KDF outs A.
    (!x y. dh y (pub x) = dh x (pub y)) ==>
    p4act_adv sc pub dh kg enc KDF outs A =
    odh_adv sc pub dh (kdf4 KDF) outs (odhA0 sc pub dh kg enc) A
Proof
  rpt strip_tac >> rewrite_tac[p4act_adv_def, odh_adv_def] >> AP_TERM_TAC >>
  `!a b c d. a = c /\ b = d ==> a - b = c - d` by rw[] >>
  pop_assum irule >>
  simp [p4act_game_def, odh_real_def, odh_rand_def, odhA0_def, p4_tr_def,
        p4_sk_def, kdf4_def, odh_orc_def, win_def, pr_def, ex_bind, ex_ret] >>
  conj_tac >> EXS_TAC (simp[] >> NO_TAC)
QED

val _ = export_theory();
