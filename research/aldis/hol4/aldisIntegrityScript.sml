open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisLib;

val _ = new_theory "aldisIntegrity";

(* P13.1: the archive is a hash chain. head h iv l is the head after the
   entries l, newest first. *)
Definition head_def:
  (head hf iv [] = iv) /\
  (head hf iv (x::xs) = hf (x, head hf iv xs))
End

(* Any two different archives with the same head yield a collision of hf,
   or an input that hf maps to the initial value. *)
Theorem head_collision:
  !l1 l2 hf iv.
    head hf iv l1 = head hf iv l2 /\ l1 <> l2 ==>
    (?a b. a <> b /\ hf a = hf b) \/ (?a. hf a = iv)
Proof
  Induct >- (Cases >> rw[head_def] >> metis_tac[]) >>
  gen_tac >> Cases >> rw[head_def] >- metis_tac[] >>
  Cases_on `(h, head hf iv l1) = (h', head hf iv t)`
  >- (fs[] >> first_x_assum (qspecl_then [`t`, `hf`, `iv`] mp_tac) >> rw[]) >>
  disj1_tac >> qexistsl_tac [`(h, head hf iv l1)`, `(h', head hf iv t)`] >>
  fs[]
QED

(* So an adversary that alters, removes or reorders entries without the
   head changing breaks collision resistance (or finds a preimage of the
   initial value). *)
Definition archive_break_def:
  archive_break hf iv A =
    pr A (\ls. head hf iv (FST ls) = head hf iv (SND ls) /\ FST ls <> SND ls)
End

Definition cr_break_def:
  cr_break hf iv A =
    pr A (\ls. (?a b. a <> b /\ hf a = hf b) \/ (?a. hf a = iv))
End

Theorem P13_1_archive_integrity:
  !hf iv A. wf A ==> archive_break hf iv A <= cr_break hf iv A
Proof
  rw[archive_break_def, cr_break_def] >> irule pr_mono >> rw[] >>
  metis_tac[head_collision]
QED

(* P9.1: file integrity. Chunk i of an n-chunk file is sealed with
   associated data (i, i = n - 1): its index and whether it is last. *)
Definition sent_def:
  sent c n = GENLIST (\i. (c i, (i, i = n - 1))) n
End

(* The receiver accepts a list only if it is non-empty and each element's
   associated data is its own position and whether it is last. *)
Definition accepts_def:
  accepts R =
    (R <> [] /\
     !j. j < LENGTH R ==> SND (EL j R) = (j, j = LENGTH R - 1))
End

(* If every accepted chunk is one the sender produced, the receiver has
   exactly the sent file: nothing altered, reordered, dropped, added or
   truncated. *)
Theorem accepts_only_sent:
  !c n R. accepts R /\ (!x. MEM x R ==> MEM x (sent c n)) ==> R = sent c n
Proof
  rw[accepts_def, sent_def] >>
  `MEM (EL (LENGTH R - 1) R) R` by
    (irule rich_listTheory.EL_MEM >> Cases_on `R` >> fs[]) >>
  `SND (EL (LENGTH R - 1) R) = (LENGTH R - 1, T)` by
    (first_x_assum (qspec_then `LENGTH R - 1` mp_tac) >>
     Cases_on `R` >> fs[]) >>
  `LENGTH R = n` by
    (first_x_assum drule >> rw[listTheory.MEM_GENLIST] >>
     Cases_on `EL (LENGTH R - 1) R` >> fs[] >> Cases_on `R` >> fs[] >>
     rfs[] >> decide_tac) >>
  rw[listTheory.LIST_EQ_REWRITE] >>
  `MEM (EL x R) R` by (irule rich_listTheory.EL_MEM >> rw[]) >>
  first_x_assum drule >> rw[listTheory.MEM_GENLIST] >>
  first_x_assum (qspec_then `x` mp_tac) >> rw[] >>
  Cases_on `EL x R` >> fs[] >> rfs[]
QED

(* So the probability of accepting anything but the sent file is at most
   the probability that some accepted chunk was never produced by the
   sender: a forgery against the AEAD scheme's ciphertext integrity. *)
Theorem P9_1_file_integrity:
  !c n A.
    wf A ==>
    pr A (\R. accepts R /\ R <> sent c n) <=
    pr A (\R. ?x. MEM x R /\ ~MEM x (sent c n))
Proof
  rw[] >> irule pr_mono >> rw[] >> metis_tac[accepts_only_sent]
QED

(* P2.3: device linking. The check phrase is fixed by a nonce the attacker
   cannot see before committing to its own key, so it is uniform over the
   phrase list whatever the attacker chose. *)
Theorem ex_const_list:
  !l p g. ex (MAP (\x. (x, p)) l) g = p * FOLDR (\x s. g x + s) 0 l
Proof
  Induct >> rw[ex_def] >> REAL_ARITH_TAC
QED

Theorem count_distinct:
  !l (c:'a). ALL_DISTINCT l ==>
    FOLDR (\x s. (if x = c then 1r else 0) + s) 0 l =
    if MEM c l then 1 else 0
Proof
  Induct >> rw[] >> fs[]
QED

Theorem count_distinct_le1:
  !l (c:'a). ALL_DISTINCT l ==>
    FOLDR (\x s. (if x = c then 1r else 0) + s) 0 l <= 1
Proof
  rw[count_distinct]
QED

Theorem FOLDR_count_nonneg:
  !l (c:'a). 0 <= FOLDR (\x s. (if x = c then 1r else 0) + s) 0 l
Proof
  Induct >> rw[] >>
  first_x_assum (qspec_then `c` mp_tac) >> REAL_ARITH_TAC
QED

Theorem pr_unif_eq:
  !l (c:'a). ALL_DISTINCT l ==> pr (unif l) (\p. p = c) <= 1 / &LENGTH l
Proof
  rw[pr_def, unif_def, ex_const_list] >>
  `0 <= 1 / &LENGTH l` by (irule REAL_LE_DIV >> rw[]) >>
  `FOLDR (\x s. (if x = c then 1r else 0) + s) 0 l <= 1` by
    (irule count_distinct_le1 >> rw[]) >>
  `0 <= FOLDR (\x s. (if x = c then 1r else 0) + s) 0 l` by
    rw[FOLDR_count_nonneg] >>
  `1 / &LENGTH l * FOLDR (\x s. (if x = c then 1r else 0) + s) 0 l <=
   1 / &LENGTH l * 1` by (irule REAL_LE_LMUL_IMP >> rw[]) >>
  fs[] >>
  `(\x. if x = c then 1r else 0) = (\p. if p = c then 1 else 0)` by
    rw[FUN_EQ_THM] >> fs[]
QED

(* A sub-distribution has total weight at most one. *)
Definition sub_def:
  sub d = (wf d /\ ex d (\x. 1) <= 1)
End

Theorem ex_le_const:
  !d g c. wf d /\ (!x. g x <= c) /\ 0 <= c ==> ex d g <= c * ex d (\x. 1)
Proof
  Induct >- rw[ex_def] >> Cases >> rw[ex_def, wf_def] >> fs[wf_def] >>
  `r * g q <= r * c` by (irule REAL_LE_LMUL_IMP >> rw[]) >>
  `ex d g <= c * ex d (\x. 1)` by (first_x_assum irule >> rw[]) >>
  rewrite_tac[REAL_LDISTRIB] >>
  `r * c = c * r` by rw[REAL_MUL_COMM] >>
  qpat_x_assum `r * g q <= r * c` mp_tac >>
  qpat_x_assum `ex d g <= _` mp_tac >>
  qpat_x_assum `r * c = c * r` mp_tac >> REAL_ARITH_TAC
QED

(* Whatever (sub-)distribution D the attacker draws its target phrase from,
   the chance that the real phrase matches is at most one in the number of
   phrases. *)
Theorem P2_3_no_mitm:
  !D P. sub D /\ ALL_DISTINCT P ==>
    pr (bind D (\c. bind (unif P) (\p. ret (p = c)))) (\b. b) <=
    1 / &LENGTH P
Proof
  rw[sub_def, pr_def, ex_bind, ex_ret] >>
  `0 <= 1 / &LENGTH P` by (irule REAL_LE_DIV >> rw[]) >>
  `!c. ex (unif P) (\p. if p = c then 1 else 0) <= 1 / &LENGTH P` by
    (gen_tac >> mp_tac (Q.SPECL [`P`, `c`] pr_unif_eq) >> rw[pr_def]) >>
  `ex D (\c. ex (unif P) (\p. if p = c then 1 else 0)) <=
   1 / &LENGTH P * ex D (\x. 1)` by
    (irule ex_le_const >> rw[]) >>
  `1 / &LENGTH P * ex D (\x. 1) <= 1 / &LENGTH P * 1` by
    (irule REAL_LE_LMUL_IMP >> rw[]) >>
  fs[] >> metis_tac[REAL_LE_TRANS]
QED

val _ = export_theory();
