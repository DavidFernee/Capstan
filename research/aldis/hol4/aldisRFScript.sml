open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisIntegrityTheory
     aldisLib;

val _ = new_theory "aldisRF";

Theorem foldr_const:
  !l (c:real). FOLDR (\x s. c + s) 0 l = &LENGTH l * c
Proof
  Induct >> rw[REAL, REAL_ADD_RDISTRIB] >>
  rewrite_tac[GSYM REAL_ADD, REAL_ADD_LDISTRIB] >> REAL_ARITH_TAC
QED

(* Uniform sampling from a non-empty list has total weight one. *)
Theorem ex_unif_const:
  !l (c:real). l <> [] ==> ex (unif l) (\x. c) = c
Proof
  rw[unif_def, ex_const_list, foldr_const] >>
  `&LENGTH l <> 0r` by (Cases_on `l` >> fs[]) >>
  simp[real_div, REAL_MUL_ASSOC] >>
  `inv (&LENGTH l) * &LENGTH l = 1r` by (irule REAL_MUL_LINV >> rw[]) >>
  simp[]
QED

(* A random function on the finite domain D: an independent uniform value
   at each point. *)
Definition rfun_def:
  (rfun [] outs = ret (\x. ARB)) /\
  (rfun (d::D) outs =
     bind (rfun D outs) (\f. bind (unif outs) (\o'.
       ret (\x. if x = d then o' else f x))))
End

Theorem rfun_const:
  !D outs (c:real). outs <> [] ==> ex (rfun D outs) (\f. c) = c
Proof
  Induct >> rw[rfun_def, ex_bind, ex_ret, ex_unif_const]
QED

(* At one point, a random function is uniform. *)
Theorem rfun_one:
  !D outs a g. outs <> [] /\ MEM a D ==>
    ex (rfun D outs) (\f. g (f a)) = ex (unif outs) g
Proof
  Induct >> rw[rfun_def, ex_bind, ex_ret]
  >- (simp[] >>
      `!f. ex (unif outs) (\o'. g o') = ex (unif outs) g` by
        (rw[] >> AP_TERM_TAC >> rw[FUN_EQ_THM]) >>
      simp[rfun_const])
  >> Cases_on `a = h` >> simp[]
  >- (`!f. ex (unif outs) (\o'. g o') = ex (unif outs) g` by
        (rw[] >> AP_TERM_TAC >> rw[FUN_EQ_THM]) >>
      simp[rfun_const])
  >> simp[ex_unif_const]
QED

(* At two distinct points, a random function gives two independent
   uniform values. *)
Theorem rfun_two:
  !D outs a b g. outs <> [] /\ ALL_DISTINCT D /\ MEM a D /\ MEM b D /\ a <> b ==>
    ex (rfun D outs) (\f. g (f a) (f b)) =
    ex (unif outs) (\u. ex (unif outs) (\v. g u v))
Proof
  Induct >- rw[] >> rpt strip_tac >>
  simp[rfun_def, ex_bind, ex_ret] >>
  Cases_on `a = h`
  >- (`b <> h /\ MEM b D` by (fs[] >> metis_tac[]) >> simp[] >>
      `ex (rfun D outs) (\f. ex (unif outs) (\o'. g o' (f b))) =
       ex (unif outs) (\o'. ex (rfun D outs) (\f. g o' (f b)))` by
        (qspecl_then [`rfun D outs`, `unif outs`, `\f o'. g o' (f b)`]
           mp_tac ex_swap >> simp[]) >>
      pop_assum SUBST1_TAC >> AP_TERM_TAC >>
      CONV_TAC FUN_EQ_CONV >> qx_gen_tac `w` >> BETA_TAC >>
      qspecl_then [`D`, `outs`, `b`, `\v. g w v`] mp_tac rfun_one >> simp[]) >>
  Cases_on `b = h`
  >- (`MEM a D` by fs[] >> simp[] >>
      `ex (unif outs) (\u. ex (unif outs) (\v. g u v)) =
       ex (unif outs) (\v. ex (unif outs) (\u. g u v))` by
        (qspecl_then [`unif outs`, `unif outs`, `\u v. g u v`]
           mp_tac ex_swap >> simp[]) >>
      pop_assum SUBST1_TAC >>
      `ex (rfun D outs) (\f. ex (unif outs) (\o'. g (f a) o')) =
       ex (unif outs) (\o'. ex (rfun D outs) (\f. g (f a) o'))` by
        (qspecl_then [`rfun D outs`, `unif outs`, `\f o'. g (f a) o'`]
           mp_tac ex_swap >> simp[]) >>
      pop_assum SUBST1_TAC >> AP_TERM_TAC >>
      CONV_TAC FUN_EQ_CONV >> qx_gen_tac `w` >> BETA_TAC >>
      qspecl_then [`D`, `outs`, `a`, `\u. g u w`] mp_tac rfun_one >> simp[]) >>
  `MEM a D /\ MEM b D` by fs[] >> fs[] >> simp[ex_unif_const]
QED

(* C.1: composition. The KDF is a PRF; replacing it by a random function on
   its finite input space D costs prfm_adv. Then, because every protocol
   labels its derivations with its own label and the encoding of
   (label, input) is injective, two derivations by different protocols are
   independent uniform keys: neither protocol's keys tell an attacker
   anything about the other's. *)
Definition prfm_adv_def:
  prfm_adv Fk keys D outs B =
    abs (win (bind (unif keys) (\kk. B (Fk kk))) - win (bind (rfun D outs) B))
End

Theorem C_1_composition:
  !enc D outs l1 l2 x y g.
    outs <> [] /\ ALL_DISTINCT D /\
    MEM (enc (l1, x)) D /\ MEM (enc (l2, y)) D /\
    (!a b c d. enc (a, b) = enc (c, d) ==> a = c /\ b = d) /\ l1 <> l2 ==>
    ex (rfun D outs) (\f. g (f (enc (l1, x))) (f (enc (l2, y)))) =
    ex (unif outs) (\u. ex (unif outs) (\v. g u v))
Proof
  rpt strip_tac >> irule rfun_two >> rw[] >> metis_tac[]
QED

val _ = export_theory();
