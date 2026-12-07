structure aldisLib :> aldisLib =
struct

open HolKernel boolLib bossLib aldisProbTheory;

val ex_tm = prim_mk_const {Thy = "aldisProb", Name = "ex"};

fun dest_ex t =
  let val (f, args) = strip_comb t
  in if same_const f ex_tm andalso length args = 2
     then (hd args, hd (tl args))
     else raise mk_HOL_ERR "aldisLib" "dest_ex" "not ex"
  end;

(* Bring the sample d to the front of an expectation, by swapping it past
   samples it does not depend on. *)
fun bring d tm =
  let val (d0, _) = dest_ex tm
  in if aconv d0 d then REFL tm
     else (RAND_CONV (ABS_CONV (bring d)) THENC
           Ho_Rewrite.ONCE_REWRITE_CONV [ex_swap] THENC DEPTH_CONV BETA_CONV) tm
  end;

(* Prove ex ... = ex ... when the two sides sample the same things in a
   different order. *)
fun EXEQ_TAC (asl, w) =
  let val (l, r) = dest_eq w
  in if aconv l r then ACCEPT_TAC (ALPHA l r) (asl, w)
     else
       let val (dr, _) = dest_ex r
       in (CONV_TAC (LHS_CONV (bring dr)) >> AP_TERM_TAC >>
           CONV_TAC FUN_EQ_CONV >> GEN_TAC >> BETA_TAC >> EXEQ_TAC) (asl, w)
       end
  end;

(* As EXEQ_TAC, but leaves are returned as goals instead of failing. *)
fun EXEQL_TAC (asl, w) =
  let val (l, r) = dest_eq w
  in if aconv l r then ACCEPT_TAC (ALPHA l r) (asl, w)
     else
       ((fn g =>
          let val (dr, _) = dest_ex r
          in (CONV_TAC (LHS_CONV (bring dr)) >> AP_TERM_TAC >>
              CONV_TAC FUN_EQ_CONV >> GEN_TAC >> BETA_TAC >> EXEQL_TAC) g
          end) ORELSE ALL_TAC) (asl, w)
  end;

(* Reduce ex ... <= ex ... to the leaves, reordering the left side to match
   the right. Leaves (and wf side conditions not solved by simp) remain. *)
fun EXLE_TAC wfths (asl, w) =
  let val (l, r) = realSyntax.dest_leq w
      val (dr, _) = dest_ex r
      val (dl, _) = dest_ex l
  in (CONV_TAC (LAND_CONV (bring dr)) >>
      match_mp_tac ex_mono >> conj_tac
      >- TRY (simp wfths >> NO_TAC)
      >> GEN_TAC >> BETA_TAC >> TRY (EXLE_TAC wfths)) (asl, w)
  end;

(* With several samples from the same distribution, which one on the left
   matches a given one on the right is a choice: search over the choices,
   requiring the leaf tactic to close every leaf. *)
fun chain_heads tm =
  (let val (d0, f) = dest_ex tm
       val (_, body) = dest_abs f
   in d0 :: chain_heads body end) handle HOL_ERR _ => [];

fun bring_i d i tm =
  let val (d0, _) = dest_ex tm
  in if aconv d0 d andalso i = 0 then REFL tm
     else
       let val i' = if aconv d0 d then i - 1 else i
       in (RAND_CONV (ABS_CONV (bring_i d i')) THENC
           Ho_Rewrite.ONCE_REWRITE_CONV [ex_swap] THENC DEPTH_CONV BETA_CONV) tm
       end
  end;

fun EXS_TAC leaf (asl, w) =
  let val (l, r) = dest_eq w
  in if aconv l r then ACCEPT_TAC (ALPHA l r) (asl, w)
     else
       case total dest_ex r of
         NONE => leaf (asl, w)
       | SOME (dr, _) =>
         let val n = length (List.filter (aconv dr) (chain_heads l))
             fun attempt i =
               CONV_TAC (LHS_CONV (bring_i dr i)) >> AP_TERM_TAC >>
               CONV_TAC FUN_EQ_CONV >> GEN_TAC >> BETA_TAC >> EXS_TAC leaf
         in if n = 0 then leaf (asl, w)
            else FIRST (List.tabulate (n, attempt)) (asl, w)
         end
  end;

end
