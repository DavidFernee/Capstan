open HolKernel boolLib bossLib Parse;
open realTheory realLib;

val _ = new_theory "aldisProb";

(* A sub-distribution is a finite list of outcomes with weights. *)
Type dist = ``:('a # real) list``;

Definition ex_def:
  (ex [] g = 0r) /\
  (ex ((x,p)::d) g = p * g x + ex d g)
End

Definition ret_def:
  ret x = [(x, 1r)]
End

Definition scale_def:
  scale p l = MAP (\(y,q). (y, p * q)) l
End

Definition bind_def:
  (bind [] f = []) /\
  (bind ((x,p)::d) f = scale p (f x) ++ bind d f)
End

Definition unif_def:
  unif l = MAP (\x. (x, 1 / &LENGTH l)) l
End

Definition pr_def:
  pr d P = ex d (\x. if P x then 1r else 0)
End

Definition wf_def:
  wf d = EVERY (\(x,p). 0r <= p) d
End

Theorem ex_append:
  !d1 d2 g. ex (d1 ++ d2) g = ex d1 g + ex d2 g
Proof
  Induct >> TRY (Cases_on `h`) >> rw[ex_def] >> REAL_ARITH_TAC
QED

Theorem ex_scale:
  !l p g. ex (scale p l) g = p * ex l g
Proof
  Induct >> TRY (Cases_on `h`) >> rw[ex_def, scale_def] >>
  fs[scale_def] >> REAL_ARITH_TAC
QED

Theorem ex_ret:
  !x g. ex (ret x) g = g x
Proof
  rw[ex_def, ret_def]
QED

Theorem ex_bind:
  !d f g. ex (bind d f) g = ex d (\x. ex (f x) g)
Proof
  Induct >> TRY (Cases_on `h`) >> rw[ex_def, bind_def, ex_append, ex_scale]
QED

Theorem ex_add:
  !d g k. ex d (\x. g x + k x) = ex d g + ex d k
Proof
  Induct >> TRY (Cases_on `h`) >> rw[ex_def] >> REAL_ARITH_TAC
QED

Theorem ex_cmul:
  !d c g. ex d (\x. c * g x) = c * ex d g
Proof
  Induct >> TRY (Cases_on `h`) >> rw[ex_def] >> REAL_ARITH_TAC
QED

Theorem ex_zero:
  !d. ex d (\x. 0) = 0
Proof
  Induct >> TRY (Cases_on `h`) >> rw[ex_def]
QED

(* Independent samples can be taken in either order. *)
Theorem ex_swap:
  !d1 d2 k. ex d1 (\x. ex d2 (\y. k x y)) = ex d2 (\y. ex d1 (\x. k x y))
Proof
  Induct >- rw[ex_def, ex_zero] >>
  Cases_on `h` >> rw[ex_def] >>
  `!y. r * k q y + ex d1 (\x. k x y) =
       (\y. r * k q y) y + (\y. ex d1 (\x. k x y)) y` by rw[] >>
  pop_assum (fn th => simp[Once th]) >>
  rw[ex_add, ex_cmul] >>
  `(\y. k q y) = k q` by rw[FUN_EQ_THM] >> rw[]
QED

Theorem ex_mono:
  !d g k. wf d /\ (!x. g x <= k x) ==> ex d g <= ex d k
Proof
  Induct >- rw[ex_def] >> Cases >> rw[ex_def, wf_def] >>
  irule REAL_LE_ADD2 >> conj_tac
  >- (irule REAL_LE_LMUL_IMP >> fs[]) >>
  first_x_assum irule >> fs[wf_def]
QED

(* Two distributions are equivalent if every expectation agrees. *)
Definition deq_def:
  deq d1 d2 = !g. ex d1 g = ex d2 g
End

Theorem bind_ret_left:
  !x f. deq (bind (ret x) f) (f x)
Proof
  rw[deq_def, ex_bind, ex_ret] >> rw[ETA_AX]
QED

Theorem bind_ret_right:
  !d. deq (bind d ret) d
Proof
  rw[deq_def, ex_bind, ex_ret] >> rw[ETA_AX]
QED

Theorem bind_assoc:
  !d f k. deq (bind (bind d f) k) (bind d (\x. bind (f x) k))
Proof
  rw[deq_def, ex_bind]
QED

Theorem bind_comm:
  !d1 d2 f. deq (bind d1 (\x. bind d2 (\y. f x y)))
                (bind d2 (\y. bind d1 (\x. f x y)))
Proof
  rw[deq_def, ex_bind] >>
  qspecl_then [`d1`, `d2`, `\x y. ex (f x y) g`] mp_tac ex_swap >> rw[]
QED

Theorem wf_ret:
  !x. wf (ret x)
Proof
  rw[wf_def, ret_def]
QED

Theorem wf_bind:
  !d f. wf d /\ (!x. wf (f x)) ==> wf (bind d f)
Proof
  Induct >> TRY (Cases_on `h`) >> rw[wf_def, bind_def, scale_def] >>
  fs[wf_def, listTheory.EVERY_MAP] >>
  irule listTheory.EVERY_MONOTONIC >>
  qexists_tac `\(x,p). 0 <= p` >> rw[] >>
  Cases_on `x` >> fs[] >> irule REAL_LE_MUL >> rw[]
QED

Theorem wf_unif:
  !l. wf (unif l)
Proof
  simp[wf_def, unif_def, listTheory.EVERY_MAP] >> rw[] >> disj2_tac >>
  irule REAL_LE_DIV >> rw[]
QED

Theorem pr_nonneg:
  !d P. wf d ==> 0 <= pr d P
Proof
  rw[pr_def] >>
  `ex d (\x. 0) <= ex d (\x. if P x then 1 else 0)` by
    (irule ex_mono >> rw[]) >>
  fs[ex_zero]
QED

Theorem pr_split:
  !d (A:'a -> bool) B. pr d A = pr d (\z. A z /\ ~B z) + pr d (\z. A z /\ B z)
Proof
  Induct >- rw[pr_def, ex_def] >> Cases >> fs[pr_def, ex_def] >> rw[] >>
  first_x_assum (qspecl_then [`A`, `B`] SUBST1_TAC) >> fs[] >> REAL_ARITH_TAC
QED

Theorem pr_mono:
  !d (A:'a -> bool) B. wf d /\ (!z. A z ==> B z) ==> pr d A <= pr d B
Proof
  rw[pr_def] >> irule ex_mono >> rw[] >> metis_tac[]
QED

(* Shoup's difference lemma: two games whose outcome and "bad" flag agree
   whenever bad has not happened differ by at most the probability of bad. *)
Theorem difference_lemma:
  !G1 G2 (A:'a -> bool) (B:'a -> bool).
    wf G1 /\ wf G2 /\
    pr G1 (\z. A z /\ ~B z) = pr G2 (\z. A z /\ ~B z) /\
    pr G1 B = pr G2 B ==>
    abs (pr G1 A - pr G2 A) <= pr G1 B
Proof
  rpt strip_tac >>
  mp_tac (REAL_ARITH ``!x1 x2 y1 y2 n b. x1 = n + y1 /\ x2 = n + y2 /\
            y1 <= b /\ y2 <= b /\ 0 <= y1 /\ 0 <= y2 ==> abs (x1 - x2) <= b``) >>
  disch_then (qspecl_then [`pr G1 A`, `pr G2 A`, `pr G1 (\z. A z /\ B z)`,
                           `pr G2 (\z. A z /\ B z)`, `pr G1 (\z. A z /\ ~B z)`,
                           `pr G1 B`] mp_tac) >>
  impl_tac >- (
    rpt conj_tac
    >- metis_tac[pr_split]
    >- metis_tac[pr_split]
    >- (irule pr_mono >> rw[])
    >- (`pr G2 (\z. A z /\ B z) <= pr G2 B` by (irule pr_mono >> rw[]) >>
        metis_tac[])
    >> rw[pr_nonneg]) >>
  rw[]
QED

(* The hybrid argument: a chain of games. *)
Definition rsum_def:
  (rsum f 0 = 0r) /\
  (rsum f (SUC n) = rsum f n + f n)
End

Theorem hybrid:
  !f n. abs (f 0 - f n) <= rsum (\i. abs (f i - f (SUC i))) n
Proof
  gen_tac >> Induct >- rw[rsum_def] >>
  rw[rsum_def] >>
  irule (REAL_ARITH ``!a b c s. abs (a - b) <= s ==>
                                abs (a - c) <= s + abs (b - c)``) >>
  first_assum ACCEPT_TAC
QED

val _ = export_theory();
