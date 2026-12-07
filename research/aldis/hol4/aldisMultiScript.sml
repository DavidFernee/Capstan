open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisLib;

val _ = new_theory "aldisMulti";

(* n independent draws from D, newest last (snoc) or newest first (cons). *)
Definition repsnoc_def:
  (repsnoc D 0 = ret []) /\
  (repsnoc D (SUC i) = bind (repsnoc D i) (\vs. bind D (\v. ret (vs ++ [v]))))
End

Definition repcons_def:
  (repcons D 0 = ret []) /\
  (repcons D (SUC i) = bind D (\v. bind (repcons D i) (\vs. ret (v :: vs))))
End

(* All n sessions real, against all n random. R and Q are one session's
   real and random views (for example, its transcript with its real or a
   random key). *)
Definition multi_adv_def:
  multi_adv R Q n A =
    abs (win (bind (repsnoc R n) A) - win (bind (repcons Q n) A))
End

Definition mhyb_def:
  mhyb R Q n A i =
    bind (repsnoc R (n - i)) (\rs. bind (repcons Q i) (\qs. A (rs ++ qs)))
End

(* The one-session adversary for step i simulates the other sessions. *)
Definition mred_def:
  mred R Q n A i = \v.
    bind (repsnoc R (n - SUC i)) (\rs. bind (repcons Q i) (\qs.
      A (rs ++ v :: qs)))
End

Definition one_adv_def:
  one_adv R Q B = abs (win (bind R B) - win (bind Q B))
End

val mdefs = [mhyb_def, mred_def, repsnoc_def, repcons_def, win_def, pr_def,
             ex_bind, ex_ret];

Theorem mhyb_real:
  !R Q n A i. i < n ==> win (mhyb R Q n A i) = win (bind R (mred R Q n A i))
Proof
  rpt strip_tac >> `n - i = SUC (n - SUC i)` by decide_tac >>
  simp mdefs >>
  rewrite_tac[GSYM listTheory.APPEND_ASSOC, listTheory.APPEND] >> EXEQ_TAC
QED

Theorem mhyb_rand:
  !R Q n A i. i < n ==>
    win (mhyb R Q n A (SUC i)) = win (bind Q (mred R Q n A i))
Proof
  rpt strip_tac >> simp mdefs >> EXEQ_TAC
QED

Theorem mhyb_0:
  !R Q n A. win (mhyb R Q n A 0) = win (bind (repsnoc R n) A)
Proof
  simp mdefs
QED

Theorem mhyb_n:
  !R Q n A. win (mhyb R Q n A n) = win (bind (repcons Q n) A)
Proof
  simp mdefs
QED

(* Many independent sessions: an adversary that sees n sessions, with all
   their keys real or all random, has at most the sum of n one-session
   advantages, against explicit one-session adversaries. *)
Theorem many_sessions:
  !R Q n A.
    multi_adv R Q n A <= rsum (\i. one_adv R Q (mred R Q n A i)) n
Proof
  rpt gen_tac >> rewrite_tac[multi_adv_def, GSYM mhyb_0, GSYM mhyb_n] >>
  qspecl_then [`\i. win (mhyb R Q n A i)`, `n`] mp_tac hybrid >>
  simp[] >> strip_tac >>
  irule REAL_LE_TRANS >> first_assum (irule_at Any) >>
  `!m. m <= n ==>
       rsum (\i. abs (win (mhyb R Q n A i) - win (mhyb R Q n A (SUC i)))) m =
       rsum (\i. one_adv R Q (mred R Q n A i)) m` by
    (Induct >> rw[rsum_def] >> simp[one_adv_def, mhyb_real, mhyb_rand]) >>
  simp[]
QED

val _ = export_theory();
