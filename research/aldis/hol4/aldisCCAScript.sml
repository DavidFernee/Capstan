open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisLib;

val _ = new_theory "aldisCCA";

(* IND-CCA, real or random. The adversary also gets a decapsulation oracle
   that answers every ciphertext but the challenge. dec takes the public
   key too, so that the hybrid KEM can put it into its context. *)
Definition dor_def:
  dor dec pk sk cs = \c. if c = cs then NONE else SOME (dec pk sk c)
End

Definition cca_real_def:
  cca_real kg enc dec A =
    bind kg (\ks. bind (enc (FST ks)) (\ck.
      A (FST ks) (FST ck) (SND ck) (dor dec (FST ks) (SND ks) (FST ck))))
End

Definition cca_rand_def:
  cca_rand kg enc dec keys A =
    bind kg (\ks. bind (enc (FST ks)) (\ck. bind (unif keys) (\r.
      A (FST ks) (FST ck) r (dor dec (FST ks) (SND ks) (FST ck)))))
End

Definition cca_adv_def:
  cca_adv kg enc dec keys A =
    abs (win (cca_real kg enc dec A) - win (cca_rand kg enc dec keys A))
End

(* Hybrid decapsulation: both shared secrets and the full context. *)
Definition hdec_def:
  hdec dec1 dec2 H pk sk c =
    H (dec1 (FST sk) (FST c)) (dec2 (SND sk) (SND c))
      (FST pk, SND pk, FST c, SND c)
End

Definition cdec_def:
  cdec dec = \(pk:'p) sk c. dec sk c
End

(* Perfect correctness on the support. *)
Definition correct_def:
  correct kg enc dec =
    !ks ck. MEM ks (MAP FST kg) /\ MEM ck (MAP FST (enc (FST ks))) ==>
            dec (SND ks) (FST ck) = SND ck
End

(* PRF security with a challenge point: the adversary picks the point,
   gets an oracle for every other point, and the value at the challenge
   point or a random one. Implied by PRF security of H. *)
Definition prfc_real_def:
  prfc_real H keys C1 C2 =
    bind C1 (\sx. bind (unif keys) (\kk.
      C2 (FST sx) (H kk (FST (SND sx)) (SND (SND sx)))
         (\xy. if xy = SND sx then NONE else SOME (H kk (FST xy) (SND xy)))))
End

Definition prfc_rand_def:
  prfc_rand H keys outs C1 C2 =
    bind C1 (\sx. bind (unif keys) (\kk. bind (unif outs) (\r.
      C2 (FST sx) r
         (\xy. if xy = SND sx then NONE else SOME (H kk (FST xy) (SND xy))))))
End

Definition prfc_adv_def:
  prfc_adv H keys outs C1 C2 =
    abs (win (prfc_real H keys C1 C2) - win (prfc_rand H keys outs C1 C2))
End

(* The hybrid's oracle, answered by a reduction that knows the second
   secret key and, for the challenge's first ciphertext, uses key kk. *)
Definition horc_def:
  horc dec2 H p1 b c1 c2 kk O1 =
    \c. if c = (c1, c2) then NONE
        else SOME (H (if FST c = c1 then kk else THE (O1 (FST c)))
                     (dec2 (SND b) (SND c)) (p1, FST b, FST c, SND c))
End

(* Reduction to the first KEM, giving the adversary the derived key. *)
Definition ccab1_def:
  ccab1 kg2 enc2 dec2 H A p1 c1 kk O1 =
    bind kg2 (\b. bind (enc2 (FST b)) (\y.
      A (p1, FST b) (c1, FST y) (H kk (SND y) (p1, FST b, c1, FST y))
        (horc dec2 H p1 b c1 (FST y) kk O1)))
End

(* The same, giving the adversary a random key. *)
Definition ccab1r_def:
  ccab1r kg2 enc2 dec2 H outs A p1 c1 kk O1 =
    bind kg2 (\b. bind (enc2 (FST b)) (\y. bind (unif outs) (\r.
      A (p1, FST b) (c1, FST y) r (horc dec2 H p1 b c1 (FST y) kk O1))))
End

(* Reduction to the PRF: it makes both key pairs, and queries H at the
   challenge's first shared secret through the oracle. *)
Definition ccac1_def:
  ccac1 kg1 enc1 kg2 enc2 =
    bind kg1 (\a. bind (enc1 (FST a)) (\x. bind kg2 (\b.
      bind (enc2 (FST b)) (\y.
        ret ((a, b, x, y), (SND y, (FST a, FST b, FST x, FST y)))))))
End

Definition ccac2_def:
  ccac2 dec1 dec2 H A st v OH =
    A (FST (FST st), FST (FST (SND st)))
      (FST (FST (SND (SND st))), FST (SND (SND (SND st)))) v
      (\c. if c = (FST (FST (SND (SND st))), FST (SND (SND (SND st))))
           then NONE
           else SOME
             (if FST c = FST (FST (SND (SND st)))
              then THE (OH (dec2 (SND (FST (SND st))) (SND c),
                            (FST (FST st), FST (FST (SND st)), FST c, SND c)))
              else H (dec1 (SND (FST st)) (FST c))
                     (dec2 (SND (FST (SND st))) (SND c))
                     (FST (FST st), FST (FST (SND st)), FST c, SND c)))
End


Theorem ex_cong_mem:
  !d f g. (!x. MEM x (MAP FST d) ==> f x = g x) ==> ex d f = ex d g
Proof
  Induct >> TRY (Cases_on `h`) >> rw[ex_def]
QED

Theorem horc_correct:
  !dec1 dec2 H a b x y2.
    dec1 (SND a) (FST x) = SND x ==>
    horc dec2 H (FST a) b (FST x) y2 (SND x)
         (dor (cdec dec1) (FST a) (SND a) (FST x)) =
    dor (hdec dec1 dec2 H) (FST a, FST b) (SND a, SND b) (FST x, y2)
Proof
  rw[FUN_EQ_THM, horc_def, dor_def, hdec_def, cdec_def] >> rw[] >> fs[]
QED

val cca_defs = [cca_real_def, cca_rand_def, hkg_def, henc_def, ccab1_def,
                ccab1r_def, win_def, pr_def, ex_bind, ex_ret];

(* Swap the second and third samples of the left-hand side, then descend
   through the first two with their membership known. *)
val swap12_tac =
  CONV_TAC (LHS_CONV (RAND_CONV (ABS_CONV
    (Ho_Rewrite.ONCE_REWRITE_CONV [ex_swap] THENC DEPTH_CONV BETA_CONV))));

Theorem cca_hop0:
  !kg1 enc1 dec1 kg2 enc2 dec2 H A.
    correct kg1 enc1 dec1 ==>
    win (cca_real (hkg kg1 kg2) (henc enc1 enc2 H) (hdec dec1 dec2 H) A) =
    win (cca_real kg1 enc1 (cdec dec1) (ccab1 kg2 enc2 dec2 H A))
Proof
  rw[correct_def] >> simp cca_defs >> swap12_tac >>
  irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
  irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
  `dec1 (SND x) (FST x') = SND x'` by (first_x_assum irule >> rw[]) >>
  simp[horc_correct]
QED

Theorem cca_hop3:
  !kg1 enc1 dec1 kg2 enc2 dec2 H outs A.
    correct kg1 enc1 dec1 ==>
    win (cca_rand (hkg kg1 kg2) (henc enc1 enc2 H) (hdec dec1 dec2 H) outs A) =
    win (cca_real kg1 enc1 (cdec dec1) (ccab1r kg2 enc2 dec2 H outs A))
Proof
  rw[correct_def] >> simp cca_defs >> swap12_tac >>
  irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
  irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
  `dec1 (SND x) (FST x') = SND x'` by (first_x_assum irule >> rw[]) >>
  simp[horc_correct]
QED

val prfc_defs = [prfc_real_def, prfc_rand_def, ccac1_def, ccac2_def,
                 cca_rand_def, ccab1_def, ccab1r_def, win_def, pr_def,
                 ex_bind, ex_ret];

Theorem cca_hop1:
  !kg1 enc1 dec1 keys1 kg2 enc2 dec2 H A.
    win (cca_rand kg1 enc1 (cdec dec1) keys1 (ccab1 kg2 enc2 dec2 H A)) =
    win (prfc_real H keys1 (ccac1 kg1 enc1 kg2 enc2) (ccac2 dec1 dec2 H A))
Proof
  rw prfc_defs >> EXEQL_TAC >> AP_THM_TAC >> AP_TERM_TAC >> AP_TERM_TAC >>
  rw[FUN_EQ_THM, horc_def, dor_def, cdec_def] >> rw[]
QED

Theorem cca_hop2:
  !kg1 enc1 dec1 keys1 kg2 enc2 dec2 H outs A.
    win (cca_rand kg1 enc1 (cdec dec1) keys1 (ccab1r kg2 enc2 dec2 H outs A)) =
    win (prfc_rand H keys1 outs (ccac1 kg1 enc1 kg2 enc2) (ccac2 dec1 dec2 H A))
Proof
  rw prfc_defs >> EXEQL_TAC >> AP_THM_TAC >> AP_TERM_TAC >> AP_TERM_TAC >>
  rw[FUN_EQ_THM, horc_def, dor_def, cdec_def] >> rw[]
QED

(* The hybrid KEM combiner against active attackers (IND-CCA). If the first
   KEM is IND-CCA secure and the combiner is a PRF keyed by the first
   shared secret, the hybrid KEM is IND-CCA secure. Putting both
   ciphertexts into the combiner's context is what makes the PRF reduction
   work: a decapsulation query that reuses the challenge's first ciphertext
   must change the second, and so queries the PRF at a different point. *)
Theorem hybrid_kem_combiner_cca:
  !kg1 enc1 dec1 keys1 kg2 enc2 dec2 H outs A.
    correct kg1 enc1 dec1 ==>
    cca_adv (hkg kg1 kg2) (henc enc1 enc2 H) (hdec dec1 dec2 H) outs A <=
      cca_adv kg1 enc1 (cdec dec1) keys1 (ccab1 kg2 enc2 dec2 H A) +
      prfc_adv H keys1 outs (ccac1 kg1 enc1 kg2 enc2) (ccac2 dec1 dec2 H A) +
      cca_adv kg1 enc1 (cdec dec1) keys1 (ccab1r kg2 enc2 dec2 H outs A)
Proof
  rpt strip_tac >> rewrite_tac[cca_adv_def, prfc_adv_def] >>
  simp[cca_hop0, cca_hop3] >>
  rewrite_tac[GSYM cca_hop1, GSYM cca_hop2] >> REAL_ARITH_TAC
QED

(* The symmetric half: the second KEM is IND-CCA secure and the combiner is
   a PRF keyed by the second shared secret. *)
Definition prfc2_real_def:
  prfc2_real H keys C1 C2 =
    bind C1 (\sx. bind (unif keys) (\kk.
      C2 (FST sx) (H (FST (SND sx)) kk (SND (SND sx)))
         (\xy. if xy = SND sx then NONE else SOME (H (FST xy) kk (SND xy)))))
End

Definition prfc2_rand_def:
  prfc2_rand H keys outs C1 C2 =
    bind C1 (\sx. bind (unif keys) (\kk. bind (unif outs) (\r.
      C2 (FST sx) r
         (\xy. if xy = SND sx then NONE else SOME (H (FST xy) kk (SND xy))))))
End

Definition prfc2_adv_def:
  prfc2_adv H keys outs C1 C2 =
    abs (win (prfc2_real H keys C1 C2) - win (prfc2_rand H keys outs C1 C2))
End

Definition horc2_def:
  horc2 dec1 H a p2 c1 c2 kk O2 =
    \c. if c = (c1, c2) then NONE
        else SOME (H (dec1 (SND a) (FST c))
                     (if SND c = c2 then kk else THE (O2 (SND c)))
                     (FST a, p2, FST c, SND c))
End

Definition ccab2_def:
  ccab2 kg1 enc1 dec1 H A p2 c2 kk O2 =
    bind kg1 (\a. bind (enc1 (FST a)) (\x.
      A (FST a, p2) (FST x, c2) (H (SND x) kk (FST a, p2, FST x, c2))
        (horc2 dec1 H a p2 (FST x) c2 kk O2)))
End

Definition ccab2r_def:
  ccab2r kg1 enc1 dec1 H outs A p2 c2 kk O2 =
    bind kg1 (\a. bind (enc1 (FST a)) (\x. bind (unif outs) (\r.
      A (FST a, p2) (FST x, c2) r (horc2 dec1 H a p2 (FST x) c2 kk O2))))
End

Definition ccad1_def:
  ccad1 kg1 enc1 kg2 enc2 =
    bind kg2 (\b. bind (enc2 (FST b)) (\y. bind kg1 (\a.
      bind (enc1 (FST a)) (\x.
        ret ((a, b, x, y), (SND x, (FST a, FST b, FST x, FST y)))))))
End

Definition ccad2_def:
  ccad2 dec1 dec2 H A st v OH =
    A (FST (FST st), FST (FST (SND st)))
      (FST (FST (SND (SND st))), FST (SND (SND (SND st)))) v
      (\c. if c = (FST (FST (SND (SND st))), FST (SND (SND (SND st))))
           then NONE
           else SOME
             (if SND c = FST (SND (SND (SND st)))
              then THE (OH (dec1 (SND (FST st)) (FST c),
                            (FST (FST st), FST (FST (SND st)), FST c, SND c)))
              else H (dec1 (SND (FST st)) (FST c))
                     (dec2 (SND (FST (SND st))) (SND c))
                     (FST (FST st), FST (FST (SND st)), FST c, SND c)))
End

(* The hybrid game sampled in the second KEM's order, as intermediate. *)
Definition gc2_def:
  gc2 kg1 enc1 dec1 kg2 enc2 dec2 H fin =
    bind kg2 (\b. bind (enc2 (FST b)) (\y. bind kg1 (\a.
      bind (enc1 (FST a)) (\x.
        fin (FST a, FST b) (FST x, FST y)
            (H (SND x) (SND y) (FST a, FST b, FST x, FST y))
            (dor (hdec dec1 dec2 H) (FST a, FST b) (SND a, SND b)
                 (FST x, FST y))))))
End

Theorem horc2_correct:
  !dec1 dec2 H a b x y1.
    dec2 (SND b) (FST x) = SND x ==>
    horc2 dec1 H a (FST b) y1 (FST x) (SND x)
          (dor (cdec dec2) (FST b) (SND b) (FST x)) =
    dor (hdec dec1 dec2 H) (FST a, FST b) (SND a, SND b) (y1, FST x)
Proof
  rw[FUN_EQ_THM, horc2_def, dor_def, hdec_def, cdec_def] >> rw[] >> fs[]
QED

Theorem cca2_hop0:
  !kg1 enc1 dec1 kg2 enc2 dec2 H A.
    correct kg2 enc2 dec2 ==>
    win (cca_real (hkg kg1 kg2) (henc enc1 enc2 H) (hdec dec1 dec2 H) A) =
    win (cca_real kg2 enc2 (cdec dec2) (ccab2 kg1 enc1 dec1 H A))
Proof
  rw[correct_def] >>
  `win (cca_real kg2 enc2 (cdec dec2) (ccab2 kg1 enc1 dec1 H A)) =
   win (gc2 kg1 enc1 dec1 kg2 enc2 dec2 H A)` by
    (simp [cca_real_def, ccab2_def, gc2_def, win_def, pr_def, ex_bind,
           ex_ret] >>
     irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
     irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
     `dec2 (SND x) (FST x') = SND x'` by (first_x_assum irule >> rw[]) >>
     simp[horc2_correct]) >>
  pop_assum SUBST1_TAC >>
  simp [cca_real_def, hkg_def, henc_def, gc2_def, win_def, pr_def, ex_bind,
        ex_ret] >> EXEQ_TAC
QED

Theorem cca2_hop3:
  !kg1 enc1 dec1 kg2 enc2 dec2 H outs A.
    correct kg2 enc2 dec2 ==>
    win (cca_rand (hkg kg1 kg2) (henc enc1 enc2 H) (hdec dec1 dec2 H) outs A) =
    win (cca_real kg2 enc2 (cdec dec2) (ccab2r kg1 enc1 dec1 H outs A))
Proof
  rw[correct_def] >>
  `win (cca_real kg2 enc2 (cdec dec2) (ccab2r kg1 enc1 dec1 H outs A)) =
   win (gc2 kg1 enc1 dec1 kg2 enc2 dec2 H
          (\pk ct kk orc. bind (unif outs) (\r. A pk ct r orc)))` by
    (simp [cca_real_def, ccab2r_def, gc2_def, win_def, pr_def, ex_bind,
           ex_ret] >>
     irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
     irule ex_cong_mem >> rpt strip_tac >> BETA_TAC >>
     `dec2 (SND x) (FST x') = SND x'` by (first_x_assum irule >> rw[]) >>
     simp[horc2_correct]) >>
  pop_assum SUBST1_TAC >>
  simp [cca_rand_def, hkg_def, henc_def, gc2_def, win_def, pr_def, ex_bind,
        ex_ret] >> EXEQ_TAC
QED

val prfc2_defs = [prfc2_real_def, prfc2_rand_def, ccad1_def, ccad2_def,
                  cca_rand_def, ccab2_def, ccab2r_def, win_def, pr_def,
                  ex_bind, ex_ret];

Theorem cca2_hop1:
  !kg1 enc1 dec1 kg2 enc2 dec2 keys2 H A.
    win (cca_rand kg2 enc2 (cdec dec2) keys2 (ccab2 kg1 enc1 dec1 H A)) =
    win (prfc2_real H keys2 (ccad1 kg1 enc1 kg2 enc2) (ccad2 dec1 dec2 H A))
Proof
  rw prfc2_defs >> EXEQL_TAC >> AP_THM_TAC >> AP_TERM_TAC >> AP_TERM_TAC >>
  rw[FUN_EQ_THM, horc2_def, dor_def, cdec_def] >> rw[]
QED

Theorem cca2_hop2:
  !kg1 enc1 dec1 kg2 enc2 dec2 keys2 H outs A.
    win (cca_rand kg2 enc2 (cdec dec2) keys2 (ccab2r kg1 enc1 dec1 H outs A)) =
    win (prfc2_rand H keys2 outs (ccad1 kg1 enc1 kg2 enc2) (ccad2 dec1 dec2 H A))
Proof
  rw prfc2_defs >> EXEQL_TAC >> AP_THM_TAC >> AP_TERM_TAC >> AP_TERM_TAC >>
  rw[FUN_EQ_THM, horc2_def, dor_def, cdec_def] >> rw[]
QED

Theorem hybrid_kem_combiner_cca2:
  !kg1 enc1 dec1 kg2 enc2 dec2 keys2 H outs A.
    correct kg2 enc2 dec2 ==>
    cca_adv (hkg kg1 kg2) (henc enc1 enc2 H) (hdec dec1 dec2 H) outs A <=
      cca_adv kg2 enc2 (cdec dec2) keys2 (ccab2 kg1 enc1 dec1 H A) +
      prfc2_adv H keys2 outs (ccad1 kg1 enc1 kg2 enc2) (ccad2 dec1 dec2 H A) +
      cca_adv kg2 enc2 (cdec dec2) keys2 (ccab2r kg1 enc1 dec1 H outs A)
Proof
  rpt strip_tac >> rewrite_tac[cca_adv_def, prfc2_adv_def] >>
  simp[cca2_hop0, cca2_hop3] >>
  rewrite_tac[GSYM cca2_hop1, GSYM cca2_hop2] >> REAL_ARITH_TAC
QED

(* P8.5: call-key secrecy against active attackers. The call key comes
   from the hybrid KEM; it is secret if either component is IND-CCA. *)
Theorem P8_5_call_key_secrecy_cca:
  !kg1 enc1 dec1 keys1 kg2 enc2 dec2 keys2 H outs A.
    correct kg1 enc1 dec1 /\ correct kg2 enc2 dec2 ==>
    cca_adv (hkg kg1 kg2) (henc enc1 enc2 H) (hdec dec1 dec2 H) outs A <=
      cca_adv kg1 enc1 (cdec dec1) keys1 (ccab1 kg2 enc2 dec2 H A) +
      prfc_adv H keys1 outs (ccac1 kg1 enc1 kg2 enc2) (ccac2 dec1 dec2 H A) +
      cca_adv kg1 enc1 (cdec dec1) keys1 (ccab1r kg2 enc2 dec2 H outs A) /\
    cca_adv (hkg kg1 kg2) (henc enc1 enc2 H) (hdec dec1 dec2 H) outs A <=
      cca_adv kg2 enc2 (cdec dec2) keys2 (ccab2 kg1 enc1 dec1 H A) +
      prfc2_adv H keys2 outs (ccad1 kg1 enc1 kg2 enc2) (ccad2 dec1 dec2 H A) +
      cca_adv kg2 enc2 (cdec dec2) keys2 (ccab2r kg1 enc1 dec1 H outs A)
Proof
  rw[hybrid_kem_combiner_cca, hybrid_kem_combiner_cca2]
QED

val _ = export_theory();
