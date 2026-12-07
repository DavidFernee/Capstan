open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory;

val _ = new_theory "aldisKEM";

Definition win_def:
  win (G : bool dist) = pr G (\b. b)
End

(* Real-or-random IND-CPA security of a KEM with key generation kg,
   encapsulation enc and key space keys. *)
Definition kem_real_def:
  kem_real kg enc A =
    bind kg (\ks. bind (enc (FST ks)) (\ck. A (FST ks) (FST ck) (SND ck)))
End

Definition kem_rand_def:
  kem_rand kg enc keys A =
    bind kg (\ks. bind (enc (FST ks))
      (\ck. bind (unif keys) (\r. A (FST ks) (FST ck) r)))
End

Definition kem_adv_def:
  kem_adv kg enc keys A =
    abs (win (kem_real kg enc A) - win (kem_rand kg enc keys A))
End

(* The hybrid KEM: both encapsulations run, and the combiner H derives the
   key from both shared secrets and the whole context: both public keys and
   both ciphertexts. *)
Definition hkg_def:
  hkg kg1 kg2 =
    bind kg1 (\a. bind kg2 (\b. ret ((FST a, FST b), (SND a, SND b))))
End

Definition henc_def:
  henc enc1 enc2 H pk =
    bind (enc1 (FST pk)) (\x. bind (enc2 (SND pk)) (\y.
      ret ((FST x, FST y),
           H (SND x) (SND y) (FST pk, SND pk, FST x, FST y))))
End

(* One-query PRF security of H in its first argument (C1 chooses the other
   inputs and a state) and in its second. *)
Definition prf1_real_def:
  prf1_real H keys1 C1 C2 =
    bind C1 (\sx. bind (unif keys1) (\k.
      C2 (FST sx) (H k (FST (SND sx)) (SND (SND sx)))))
End

Definition prf2_real_def:
  prf2_real H keys2 C1 C2 =
    bind C1 (\sx. bind (unif keys2) (\k.
      C2 (FST sx) (H (FST (SND sx)) k (SND (SND sx)))))
End

Definition prf_rand_def:
  prf_rand outs C1 C2 =
    bind C1 (\sx. bind (unif outs) (\r. C2 (FST sx) r))
End

Definition prf1_adv_def:
  prf1_adv H keys1 outs C1 C2 =
    abs (win (prf1_real H keys1 C1 C2) - win (prf_rand outs C1 C2))
End

Definition prf2_adv_def:
  prf2_adv H keys2 outs C1 C2 =
    abs (win (prf2_real H keys2 C1 C2) - win (prf_rand outs C1 C2))
End

(* The reductions. *)
Definition red_kem1_def:
  red_kem1 kg2 enc2 H A p1 c1 k =
    bind kg2 (\b. bind (enc2 (FST b)) (\y.
      A (p1, FST b) (c1, FST y) (H k (SND y) (p1, FST b, c1, FST y))))
End

Definition red_prf1_def:
  red_prf1 kg1 enc1 kg2 enc2 =
    bind kg1 (\a. bind (enc1 (FST a)) (\x. bind kg2 (\b.
      bind (enc2 (FST b)) (\y.
        ret (((FST a, FST b), (FST x, FST y)),
             (SND y, (FST a, FST b, FST x, FST y)))))))
End

Definition red_kem2_def:
  red_kem2 kg1 enc1 H A p2 c2 k =
    bind kg1 (\a. bind (enc1 (FST a)) (\x.
      A (FST a, p2) (FST x, c2) (H (SND x) k (FST a, p2, FST x, c2))))
End

Definition red_prf2_def:
  red_prf2 kg1 enc1 kg2 enc2 =
    bind kg2 (\b. bind (enc2 (FST b)) (\y. bind kg1 (\a.
      bind (enc1 (FST a)) (\x.
        ret (((FST a, FST b), (FST x, FST y)),
             (SND x, (FST a, FST b, FST x, FST y)))))))
End

Definition red_A_def:
  red_A A st r = A (FST st) (SND st) r
End


(* Proving two games equal by reordering independent samples: bring the
   right-hand side's first sample to the front of the left-hand side, using
   ex_swap, then compare the rest. *)
val ex_tm = prim_mk_const {Thy = "aldisProb", Name = "ex"};
fun dest_ex t =
  let val (f, args) = strip_comb t
  in if same_const f ex_tm andalso length args = 2
     then (hd args, hd (tl args))
     else raise mk_HOL_ERR "aldisKEM" "dest_ex" "not ex"
  end;
fun bring d tm =
  let val (d0, _) = dest_ex tm
  in if aconv d0 d then REFL tm
     else (RAND_CONV (ABS_CONV (bring d)) THENC
           Ho_Rewrite.ONCE_REWRITE_CONV [ex_swap] THENC DEPTH_CONV BETA_CONV) tm
  end;
fun EXEQ_TAC (asl, w) =
  let val (l, r) = dest_eq w
  in if aconv l r then ACCEPT_TAC (ALPHA l r) (asl, w)
     else
       let val (dr, _) = dest_ex r
       in (CONV_TAC (LHS_CONV (bring dr)) >> AP_TERM_TAC >>
           CONV_TAC FUN_EQ_CONV >> GEN_TAC >> BETA_TAC >> EXEQ_TAC) (asl, w)
       end
  end;

val game_defs = [win_def, pr_def, kem_real_def, kem_rand_def, hkg_def,
                 henc_def, prf1_real_def, prf2_real_def, prf_rand_def,
                 red_kem1_def, red_prf1_def, red_kem2_def, red_prf2_def,
                 red_A_def, ex_bind, ex_ret];

Theorem hop_real_kem1:
  win (kem_real (hkg kg1 kg2) (henc enc1 enc2 H) A) =
  win (kem_real kg1 enc1 (red_kem1 kg2 enc2 H A))
Proof
  simp game_defs >> EXEQ_TAC
QED

Theorem hop_kem1_prf1:
  win (kem_rand kg1 enc1 keys1 (red_kem1 kg2 enc2 H A)) =
  win (prf1_real H keys1 (red_prf1 kg1 enc1 kg2 enc2) (red_A A))
Proof
  simp game_defs >> EXEQ_TAC
QED

Theorem hop_prf1_rand:
  win (prf_rand outs (red_prf1 kg1 enc1 kg2 enc2) (red_A A)) =
  win (kem_rand (hkg kg1 kg2) (henc enc1 enc2 H) outs A)
Proof
  simp game_defs >> EXEQ_TAC
QED

Theorem hop_real_kem2:
  win (kem_real (hkg kg1 kg2) (henc enc1 enc2 H) A) =
  win (kem_real kg2 enc2 (red_kem2 kg1 enc1 H A))
Proof
  simp game_defs >> EXEQ_TAC
QED

Theorem hop_kem2_prf2:
  win (kem_rand kg2 enc2 keys2 (red_kem2 kg1 enc1 H A)) =
  win (prf2_real H keys2 (red_prf2 kg1 enc1 kg2 enc2) (red_A A))
Proof
  simp game_defs >> EXEQ_TAC
QED

Theorem hop_prf2_rand:
  win (prf_rand outs (red_prf2 kg1 enc1 kg2 enc2) (red_A A)) =
  win (kem_rand (hkg kg1 kg2) (henc enc1 enc2 H) outs A)
Proof
  simp game_defs >> EXEQ_TAC
QED

(* The hybrid KEM combiner theorem. The hybrid KEM's key is
   indistinguishable from random if the first KEM is secure and the combiner
   is a PRF in its first argument, and equally if the second KEM is secure
   and the combiner is a PRF in its second argument. Each bound names the
   explicit adversaries built from A. *)
Theorem hybrid_kem_combiner:
  !kg1 enc1 keys1 kg2 enc2 keys2 H outs A.
    kem_adv (hkg kg1 kg2) (henc enc1 enc2 H) outs A <=
      kem_adv kg1 enc1 keys1 (red_kem1 kg2 enc2 H A) +
      prf1_adv H keys1 outs (red_prf1 kg1 enc1 kg2 enc2) (red_A A) /\
    kem_adv (hkg kg1 kg2) (henc enc1 enc2 H) outs A <=
      kem_adv kg2 enc2 keys2 (red_kem2 kg1 enc1 H A) +
      prf2_adv H keys2 outs (red_prf2 kg1 enc1 kg2 enc2) (red_A A)
Proof
  rpt gen_tac >>
  rewrite_tac[kem_adv_def, prf1_adv_def, prf2_adv_def] >>
  conj_tac
  >- (rewrite_tac[hop_real_kem1, GSYM hop_kem1_prf1, GSYM hop_prf1_rand] >>
      REAL_ARITH_TAC) >>
  rewrite_tac[hop_real_kem2, GSYM hop_kem2_prf2, GSYM hop_prf2_rand] >>
  REAL_ARITH_TAC
QED

val _ = export_theory();
