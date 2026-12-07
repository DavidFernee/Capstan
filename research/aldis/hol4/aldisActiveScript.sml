open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisCCATheory aldisLib;

val _ = new_theory "aldisActive";

(* P4 against an active attacker over many sessions, post-quantum case.

   Bob has one ML-KEM prekey (kg, enc, dec), used by any number of sessions
   (the worst case: a last-resort prekey). The attacker holds every
   elliptic-curve secret. Alice's honest test session encapsulates to Bob's
   prekey; its elliptic-curve contribution e is drawn by E and known to the
   attacker; its transcript is Tr pk c e. Its key is H ss (e, tr).

   The attacker gets the test key (or a random one) and an oracle for Bob:
   for any session it builds, (e, c, tr), Bob decapsulates c and returns
   that session's key H (dec sk c) (e, tr). Only the test session's own
   match is refused. *)
Definition bob_def:
  bob dec H ks cs es tr0 =
    \q. if q = (es, cs, tr0) then NONE
        else SOME (H (dec (SND ks) (FST (SND q))) (FST q, SND (SND q)))
End

Definition act_real_def:
  act_real kg enc dec E Tr H A =
    bind kg (\ks. bind (enc (FST ks)) (\ck. bind E (\e.
      A (FST ks) (FST ck) e (H (SND ck) (e, Tr (FST ks) (FST ck) e))
        (bob dec H ks (FST ck) e (Tr (FST ks) (FST ck) e)))))
End

Definition act_rand_def:
  act_rand kg enc dec E Tr H outs A =
    bind kg (\ks. bind (enc (FST ks)) (\ck. bind E (\e. bind (unif outs) (\r.
      A (FST ks) (FST ck) e r
        (bob dec H ks (FST ck) e (Tr (FST ks) (FST ck) e))))))
End

Definition act_adv_def:
  act_adv kg enc dec E Tr H outs A =
    abs (win (act_real kg enc dec E Tr H A) -
         win (act_rand kg enc dec E Tr H outs A))
End

(* PRF with a challenge point, single-argument form. *)
Definition prfx_real_def:
  prfx_real H keys C1 C2 =
    bind C1 (\sx. bind (unif keys) (\kk.
      C2 (FST sx) (H kk (SND sx))
         (\x. if x = SND sx then NONE else SOME (H kk x))))
End
Definition prfx_rand_def:
  prfx_rand H keys outs C1 C2 =
    bind C1 (\sx. bind (unif keys) (\kk. bind (unif outs) (\r.
      C2 (FST sx) r (\x. if x = SND sx then NONE else SOME (H kk x)))))
End
Definition prfx_adv_def:
  prfx_adv H keys outs C1 C2 =
    abs (win (prfx_real H keys C1 C2) - win (prfx_rand H keys outs C1 C2))
End

(* Bob's oracle as the reductions answer it: the challenge ciphertext's
   secret is kk; other ciphertexts go to the KEM's own oracle. *)
Definition rbob_def:
  rbob H pk c e tr0 kk O1 =
    \q. if q = (e, c, tr0) then NONE
        else SOME (H (if FST (SND q) = c then kk else THE (O1 (FST (SND q))))
                     (FST q, SND (SND q)))
End

Definition actb_def:
  actb E Tr H A pk c kk O1 =
    bind E (\e. A pk c e (H kk (e, Tr pk c e)) (rbob H pk c e (Tr pk c e) kk O1))
End

Definition actbr_def:
  actbr E Tr H outs A pk c kk O1 =
    bind E (\e. bind (unif outs) (\r.
      A pk c e r (rbob H pk c e (Tr pk c e) kk O1)))
End

Definition actc1_def:
  actc1 kg enc E Tr =
    bind kg (\ks. bind (enc (FST ks)) (\ck. bind E (\e.
      ret ((ks, FST ck, e, Tr (FST ks) (FST ck) e),
           (e, Tr (FST ks) (FST ck) e)))))
End

Definition actc2_def:
  actc2 dec H A st v OH =
    A (FST (FST st)) (FST (SND st)) (FST (SND (SND st))) v
      (\q. if q = (FST (SND (SND st)), FST (SND st), SND (SND (SND st)))
           then NONE
           else SOME
             (if FST (SND q) = FST (SND st)
              then THE (OH (FST q, SND (SND q)))
              else H (dec (SND (FST st)) (FST (SND q))) (FST q, SND (SND q))))
End

val act_defs = [act_real_def, act_rand_def, cca_real_def, cca_rand_def,
                actb_def, actbr_def, win_def, pr_def, ex_bind, ex_ret];

Theorem rbob_correct:
  !dec H ks ck e tr0.
    dec (SND ks) (FST ck) = SND ck ==>
    rbob H (FST ks) (FST ck) e tr0 (SND ck)
         (dor (cdec dec) (FST ks) (SND ks) (FST ck)) =
    bob dec H ks (FST ck) e tr0
Proof
  rw[FUN_EQ_THM, rbob_def, bob_def, dor_def, cdec_def] >> rw[] >> fs[]
QED

Theorem act_hop0:
  !kg enc dec E Tr H A.
    correct kg enc dec ==>
    win (act_real kg enc dec E Tr H A) =
    win (cca_real kg enc (cdec dec) (actb E Tr H A))
Proof
  rw[correct_def] >> simp act_defs >>
  irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
  irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
  `dec (SND x) (FST x') = SND x'` by (first_x_assum irule >> rw[]) >>
  simp[rbob_correct]
QED

Theorem act_hop3:
  !kg enc dec E Tr H outs A.
    correct kg enc dec ==>
    win (act_rand kg enc dec E Tr H outs A) =
    win (cca_real kg enc (cdec dec) (actbr E Tr H outs A))
Proof
  rw[correct_def] >> simp act_defs >>
  irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
  irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
  `dec (SND x) (FST x') = SND x'` by (first_x_assum irule >> rw[]) >>
  simp[rbob_correct]
QED

val actp_defs = [prfx_real_def, prfx_rand_def, actc1_def, actc2_def,
                 cca_rand_def, actb_def, actbr_def, win_def, pr_def,
                 ex_bind, ex_ret];

Theorem act_hop1:
  !kg enc dec keys E Tr H A.
    win (cca_rand kg enc (cdec dec) keys (actb E Tr H A)) =
    win (prfx_real H keys (actc1 kg enc E Tr) (actc2 dec H A))
Proof
  rw actp_defs >> EXEQL_TAC >> AP_THM_TAC >> AP_TERM_TAC >> AP_TERM_TAC >>
  rw[FUN_EQ_THM, rbob_def, dor_def, cdec_def] >> rw[] >> fs[] >>
  PairCases_on `q` >> fs[]
QED

Theorem act_hop2:
  !kg enc dec keys E Tr H outs A.
    win (cca_rand kg enc (cdec dec) keys (actbr E Tr H outs A)) =
    win (prfx_rand H keys outs (actc1 kg enc E Tr) (actc2 dec H A))
Proof
  rw actp_defs >> EXEQL_TAC >> AP_THM_TAC >> AP_TERM_TAC >> AP_TERM_TAC >>
  rw[FUN_EQ_THM, rbob_def, dor_def, cdec_def] >> rw[] >> fs[] >>
  PairCases_on `q` >> fs[]
QED

(* Active, many-session security of the post-quantum part of P4. Against
   an attacker who holds every elliptic-curve secret, injects any number of
   sessions of its own to Bob and learns each of their keys, the test
   session's key is indistinguishable from random, if ML-KEM is IND-CCA
   and the KDF is a PRF keyed by the shared secret. *)
Theorem P4_active_pq:
  !kg enc dec keys E Tr H outs A.
    correct kg enc dec ==>
    act_adv kg enc dec E Tr H outs A <=
      cca_adv kg enc (cdec dec) keys (actb E Tr H A) +
      prfx_adv H keys outs (actc1 kg enc E Tr) (actc2 dec H A) +
      cca_adv kg enc (cdec dec) keys (actbr E Tr H outs A)
Proof
  rpt strip_tac >> rewrite_tac[act_adv_def, cca_adv_def, prfx_adv_def] >>
  simp[act_hop0, act_hop3] >>
  rewrite_tac[GSYM act_hop1, GSYM act_hop2] >> REAL_ARITH_TAC
QED

val _ = export_theory();
