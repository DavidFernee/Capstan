open HolKernel boolLib bossLib Parse;
open realTheory realLib real_sigmaTheory pred_setTheory aldisProbTheory
     aldisKEMTheory aldisKDFTheory aldisUseTheory aldisIntegrityTheory;

val _ = new_theory "aldisShare";

Theorem foldr_sigma:
  !l g. ALL_DISTINCT l ==>
    FOLDR (\x s. g x + s) 0 l = REAL_SUM_IMAGE g (set l)
Proof
  Induct >> rw[REAL_SUM_IMAGE_THM] >>
  `set l DELETE h = set l` by (rw[EXTENSION] >> metis_tac[]) >> rw[]
QED

(* Uniform sampling is unchanged by a bijection of the sample space. *)
Theorem ex_unif_bij:
  !l t g.
    ALL_DISTINCT l /\ (!u. MEM u l ==> MEM (t u) l) /\
    (!u w. MEM u l /\ MEM w l /\ t u = t w ==> u = w) ==>
    ex (unif l) (\u. g (t u)) = ex (unif l) g
Proof
  rpt strip_tac >>
  `FOLDR (\x s. g (t x) + s) 0 l = FOLDR (\x s. g x + s) 0 l` by
    (`(\x s. g (t x) + s) = (\x s. (g o t) x + s)` by rw[FUN_EQ_THM] >>
     pop_assum SUBST1_TAC >>
     `FOLDR (\x s. (g o t) x + s) 0 l = REAL_SUM_IMAGE (g o t) (set l)` by
       (irule foldr_sigma >> rw[]) >>
     `FOLDR (\x s. g x + s) 0 l = REAL_SUM_IMAGE g (set l)` by
       (irule foldr_sigma >> rw[]) >>
     ntac 2 (pop_assum SUBST1_TAC) >>
     `INJ t (set l) (IMAGE t (set l))` by rw[INJ_DEF] >>
     `REAL_SUM_IMAGE g (IMAGE t (set l)) = REAL_SUM_IMAGE (g o t) (set l)` by
       (irule REAL_SUM_IMAGE_IMAGE >> rw[]) >>
     `IMAGE t (set l) = set l` by
       (irule SUBSET_EQ_CARD >> rw[SUBSET_DEF] >>
        TRY (irule CARD_IMAGE_INJ >> rw[] >> eq_tac >> rw[] >>
             first_x_assum irule >> rw[] >> NO_TAC) >>
        qpat_x_assum `!u. MEM u l ==> MEM (t u) l` irule >> rw[]) >>
     fs[]) >>
  rw[unif_def, ex_const_list]
QED

(* A secret s is split into two factors: a uniform u, and op u s, where
   op _ s permutes the value space l for every s (as XOR does on bit
   strings).

   P11.1: no single recoverer. With two recovery factors, a party holding
   either factor alone learns nothing about the account secret: its
   view has the same distribution whatever the secret is. *)
Theorem P11_1_no_single_recoverer:
  !l op A s0 s1.
    ALL_DISTINCT l /\
    (!s u. MEM u l ==> MEM (op u s) l) /\
    (!s u w. MEM u l /\ MEM w l /\ op u s = op w s ==> u = w) ==>
    win (bind (unif l) (\u. A (op u s0))) =
    win (bind (unif l) (\u. A (op u s1)))
Proof
  rw[win_def, pr_def, ex_bind] >>
  `!s. ex (unif l)
          (\u. (\x. ex (A x) (\b. if b then 1 else 0)) ((\u. op u s) u)) =
       ex (unif l) (\x. ex (A x) (\b. if b then 1 else 0))` by
    (gen_tac >> irule ex_unif_bij >> rw[] >> metis_tac[]) >>
  fs[]
QED

(* P13.2, in its two-custodian form: either custodian's share alone is
   independent of the archive key. *)
Theorem P13_2_release_threshold_two:
  !l op A s0 s1.
    ALL_DISTINCT l /\
    (!s u. MEM u l ==> MEM (op u s) l) /\
    (!s u w. MEM u l /\ MEM w l /\ op u s = op w s ==> u = w) ==>
    win (bind (unif l) (\u. A (op u s0))) =
    win (bind (unif l) (\u. A (op u s1)))
Proof
  rpt strip_tac >> irule P11_1_no_single_recoverer >> metis_tac[]
QED

(* P7.1: sender anonymity. The sender's identity travels inside the
   sealed message, under a key from a KEM to the recipient; telling sender
   s0 from s1 is telling which of two messages was sealed. *)
Theorem P7_1_sender_anonymity:
  !Su enc keys s0 s1 msg A.
    abs (win (use_game Su enc (s0, msg) A) - win (use_game Su enc (s1, msg) A)) <=
      ind_adv Su keys (use_B enc (s0, msg) A) +
      ind_adv Su keys (use_B enc (s1, msg) A) +
      ot_adv enc keys (s0, msg) (s1, msg) (use_C Su A)
Proof
  rw[use_key]
QED

(* P3.5: label privacy. Key-transparency labels are VRF outputs. If the
   VRF's outputs are pseudorandom, two names' labels are indistinguishable
   to someone who knows neither. *)
Definition vrf_adv_def:
  vrf_adv kg vrf outs nm B =
    abs (win (bind kg (\sk. B (vrf sk nm))) -
         win (bind (unif outs) (\o'. B o')))
End

Theorem P3_5_label_privacy:
  !kg vrf outs n0 n1 B.
    abs (win (bind kg (\sk. B (vrf sk n0))) -
         win (bind kg (\sk. B (vrf sk n1)))) <=
    vrf_adv kg vrf outs n0 B + vrf_adv kg vrf outs n1 B
Proof
  rw[vrf_adv_def] >> REAL_ARITH_TAC
QED

(* P12.1: transport neutrality. A transport wraps each protocol message with
   encode and unwraps with decode. An attacker on the transport, N, is
   exactly the network attacker decode o N o encode on the bare protocol, so
   any bound proved for every network attacker holds over every transport. *)
Definition over_def:
  over encode decode N = \m. decode (N (encode m))
End

Theorem P12_1_transport_neutrality:
  !game bound encode decode.
    (!N. game N <= bound) ==>
    !N. game (over encode decode N) <= bound
Proof
  rw[]
QED

(* C.1, the deterministic part: if each protocol's derivations are labelled
   with its own label, and the encoding of (label, input) is injective,
   then no derivation input of one protocol is ever a derivation input of
   another. With the KDF a PRF, derivations at distinct inputs are those of
   a random function at distinct points. *)
Theorem C_1_domain_separation:
  !enc l1 l2 x y.
    (!a b c d. enc (a, b) = enc (c, d) ==> a = c /\ b = d) /\ l1 <> l2 ==>
    enc (l1, x) <> enc (l2, y)
Proof
  metis_tac[]
QED

val _ = export_theory();
