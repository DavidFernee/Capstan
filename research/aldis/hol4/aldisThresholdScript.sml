open HolKernel boolLib bossLib Parse;
open pred_setTheory aldisProbTheory aldisSharenTheory;

val _ = new_theory "aldisThreshold";

(* Replicated k-of-n sharing. Custodians are 0 .. n-1. The secret is split
   into one additive share per set T of k-1 custodians (the list Ts), and
   share T goes to every custodian outside T. *)
Definition holds_def:
  holds C Ts = MAP (\T. ?i. i IN C /\ i NOTIN T) Ts
End

(* Any set of custodians can be enlarged, inside count n, to any size up
   to n. *)
Theorem extend_subset:
  !d n C. C SUBSET count n /\ CARD C + d <= n ==>
    ?T. C SUBSET T /\ T SUBSET count n /\ CARD T = CARD C + d
Proof
  Induct >- (rw[] >> qexists_tac `C` >> rw[]) >>
  rpt strip_tac >>
  `FINITE C` by metis_tac[SUBSET_FINITE, FINITE_COUNT] >>
  `?x. x < n /\ x NOTIN C` by
    (spose_not_then strip_assume_tac >>
     `count n SUBSET C` by (rw[SUBSET_DEF] >> metis_tac[]) >>
     `CARD (count n) <= CARD C` by metis_tac[CARD_SUBSET] >>
     fs[CARD_COUNT]) >>
  first_x_assum (qspecl_then [`n`, `x INSERT C`] mp_tac) >>
  impl_tac >- (fs[SUBSET_DEF, CARD_INSERT]) >>
  rw[CARD_INSERT] >> qexists_tac `T'` >> fs[SUBSET_DEF, arithmeticTheory.ADD1]
QED

(* Secrecy: fewer than k custodians miss at least one share, so together
   they see a distribution independent of the secret. *)
Theorem P13_2_threshold:
  !n kt C Ts m l op s0 s1 G.
    ALL_DISTINCT l /\
    (!s u. MEM u l ==> MEM (op u s) l) /\
    (!s u w. MEM u l /\ MEM w l /\ op u s = op w s ==> u = w) /\
    (!T. T SUBSET count n /\ CARD T = kt - 1 ==> MEM T Ts) /\
    LENGTH Ts = SUC m /\ kt - 1 <= n /\
    C SUBSET count n /\ CARD C < kt ==>
    ex (share l op m s0) (\xs. G (pick (holds C Ts) xs)) =
    ex (share l op m s1) (\xs. G (pick (holds C Ts) xs))
Proof
  rpt strip_tac >> irule P13_2_all_custodians >> rw[holds_def] >>
  TRY (first_x_assum irule >> metis_tac[] >> NO_TAC) >>
  rw[listTheory.EXISTS_MAP, listTheory.EXISTS_MEM] >>
  qspecl_then [`kt - 1 - CARD C`, `n`, `C`] mp_tac extend_subset >>
  impl_tac >- simp[] >> strip_tac >>
  qexists_tac `T'` >> conj_tac
  >- (first_x_assum irule >> simp[]) >>
  fs[SUBSET_DEF] >> metis_tac[]
QED

(* Release: any kt custodians hold every share. *)
Theorem P13_2_release:
  !n kt D Ts.
    (!T. MEM T Ts ==> T SUBSET count n /\ CARD T = kt - 1) /\
    D SUBSET count n /\ kt <= CARD D /\ 0 < kt ==>
    EVERY (\b. b) (holds D Ts)
Proof
  rw[holds_def, listTheory.EVERY_MAP] >> rw[listTheory.EVERY_MEM] >>
  spose_not_then strip_assume_tac >> first_x_assum drule >> strip_tac >>
  `D SUBSET T'` by rw[SUBSET_DEF] >>
  `FINITE T'` by metis_tac[SUBSET_FINITE, FINITE_COUNT] >>
  `CARD D <= CARD T'` by metis_tac[CARD_SUBSET] >>
  decide_tac
QED

val _ = export_theory();
