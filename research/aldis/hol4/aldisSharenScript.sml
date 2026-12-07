open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisShareTheory;

val _ = new_theory "aldisSharen";

(* n+1 shares of s: a uniform u, then n+1 shares... recursively, of op u s.
   With op exclusive-or, the shares combine to s. *)
Definition share_def:
  (share l op 0 s = ret [s]) /\
  (share l op (SUC n) s =
     bind (unif l) (\u. bind (share l op n (op u s)) (\rest. ret (u :: rest))))
End

(* The shares a coalition holds: sel marks which. *)
Definition pick_def:
  (pick [] xs = []) /\
  (pick (b::bs) [] = []) /\
  (pick (b::bs) (x::xs) = if b then x :: pick bs xs else pick bs xs)
End

(* P13.2, for any number of custodians all of whom are needed: a
   coalition missing even one share sees a distribution independent of the
   secret. *)
Theorem P13_2_all_custodians:
  !n sel l op s0 s1 G.
    ALL_DISTINCT l /\
    (!s u. MEM u l ==> MEM (op u s) l) /\
    (!s u w. MEM u l /\ MEM w l /\ op u s = op w s ==> u = w) /\
    LENGTH sel = SUC n /\ EXISTS (\b. ~b) sel ==>
    ex (share l op n s0) (\xs. G (pick sel xs)) =
    ex (share l op n s1) (\xs. G (pick sel xs))
Proof
  Induct
  >- (rpt strip_tac >> Cases_on `sel` >> fs[] >> Cases_on `t` >> fs[] >>
      rw[share_def, ex_ret, pick_def]) >>
  rpt strip_tac >> Cases_on `sel` >- fs[] >>
  simp[share_def, ex_bind, ex_ret] >> Cases_on `h` >| [
    fs[pick_def] >>
    AP_TERM_TAC >> CONV_TAC FUN_EQ_CONV >> qx_gen_tac `w` >> BETA_TAC >>
    first_x_assum (qspecl_then [`t`, `l`, `op`, `op w s0`, `op w s1`,
                                `\p. G (w :: p)`] mp_tac) >>
    simp[] >> impl_tac >- metis_tac[] >> simp[],
    simp[pick_def] >>
    `!s. ex (unif l)
            (\u. (\t'. ex (share l op n t') (\rest. G (pick t rest)))
                 ((\u. op u s) u)) =
         ex (unif l) (\t'. ex (share l op n t') (\rest. G (pick t rest)))` by
      (gen_tac >> irule ex_unif_bij >> rw[] >> metis_tac[]) >>
    fs[]]
QED

val _ = export_theory();
