open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisLib;

val _ = new_theory "aldisChain";

(* A symmetric ratchet: G takes a chain key to the next chain key and a
   message key. chain n c gives the n message keys and the chain key after
   them. *)
Definition chain_def:
  (chain G 0 c = ([], c)) /\
  (chain G (SUC n) c =
     (SND (G c) :: FST (chain G n (FST (G c))), SND (chain G n (FST (G c)))))
End

(* n independent uniform message keys. *)
Definition unifs_def:
  (unifs mk 0 = ret []) /\
  (unifs mk (SUC i) = bind (unifs mk i) (\ms. bind (unif mk) (\m. ret (ms ++ [m]))))
End

(* PRG security of G. *)
Definition prg_real_def:
  prg_real G ck B = bind (unif ck) (\c. B (G c))
End
Definition prg_rand_def:
  prg_rand ck mk B = bind (unif ck) (\c. bind (unif mk) (\m. B (c, m)))
End
Definition prg_adv_def:
  prg_adv G ck mk B = abs (win (prg_real G ck B) - win (prg_rand ck mk B))
End

(* Forward secrecy: an adversary who compromises the state after n steps,
   and so holds the chain key, against all n earlier message keys. *)
Definition fs_real_def:
  fs_real G ck n A = bind (unif ck) (\c. A (chain G n c))
End
Definition fs_rand_def:
  fs_rand ck mk n A =
    bind (unifs mk n) (\ms. bind (unif ck) (\c. A (ms, c)))
End
Definition fs_adv_def:
  fs_adv G ck mk n A = abs (win (fs_real G ck n A) - win (fs_rand ck mk n A))
End

(* Hybrid i: the first i message keys are random, the rest are derived from
   a random chain key. *)
Definition hyb_def:
  hyb G ck mk n A i =
    bind (unifs mk i) (\ms. bind (unif ck) (\c.
      A (ms ++ FST (chain G (n - i) c), SND (chain G (n - i) c))))
End

(* The adversary against G in step i. *)
Definition fsred_def:
  fsred G mk n A i = \cm.
    bind (unifs mk i) (\ms.
      A (ms ++ SND cm :: FST (chain G (n - SUC i) (FST cm)),
         SND (chain G (n - SUC i) (FST cm))))
End

val defs = [hyb_def, fsred_def, prg_real_def, prg_rand_def, win_def, pr_def,
            ex_bind, ex_ret, unifs_def];

Theorem hyb_step_real:
  !G ck mk n A i. i < n ==>
    win (hyb G ck mk n A i) = win (prg_real G ck (fsred G mk n A i))
Proof
  rpt strip_tac >>
  `n - i = SUC (n - SUC i)` by decide_tac >>
  simp (chain_def :: defs) >> EXEQ_TAC
QED

Theorem hyb_step_rand:
  !G ck mk n A i. i < n ==>
    win (hyb G ck mk n A (SUC i)) = win (prg_rand ck mk (fsred G mk n A i))
Proof
  rpt strip_tac >>
  simp defs >>
  rewrite_tac[GSYM listTheory.APPEND_ASSOC, listTheory.APPEND] >> EXEQ_TAC
QED

Theorem hyb_0:
  !G ck mk n A. win (hyb G ck mk n A 0) = win (fs_real G ck n A)
Proof
  simp (fs_real_def :: defs)
QED

Theorem hyb_n:
  !G ck mk n A. win (hyb G ck mk n A n) = win (fs_rand ck mk n A)
Proof
  simp (fs_rand_def :: chain_def :: defs)
QED

(* Forward secrecy of the symmetric ratchet: n PRG steps lose at most n
   times the PRG advantage, each against an explicit adversary. *)
Theorem chain_forward_secrecy:
  !G ck mk n A.
    fs_adv G ck mk n A <=
      rsum (\i. prg_adv G ck mk (fsred G mk n A i)) n
Proof
  rpt gen_tac >> rewrite_tac[fs_adv_def, GSYM hyb_0, GSYM hyb_n] >>
  qspecl_then [`\i. win (hyb G ck mk n A i)`, `n`] mp_tac hybrid >>
  simp[] >> strip_tac >>
  irule REAL_LE_TRANS >> first_assum (irule_at Any) >>
  `!m. m <= n ==>
       rsum (\i. abs (win (hyb G ck mk n A i) - win (hyb G ck mk n A (SUC i)))) m =
       rsum (\i. prg_adv G ck mk (fsred G mk n A i)) m` by
    (Induct >> rw[rsum_def] >>
     simp[prg_adv_def, hyb_step_real, hyb_step_rand]) >>
  simp[]
QED

val _ = export_theory();
