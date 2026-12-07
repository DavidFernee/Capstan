open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisLib;

val _ = new_theory "aldisKDF";

(* A setup Su produces the adversary's view v, one secret input k, and the
   other inputs r of a key derivation. *)
Definition v_def: v (z : 'v # 'k # 'r) = FST z
End
Definition k_def: k (z : 'v # 'k # 'r) = FST (SND z)
End
Definition r_def: r (z : 'v # 'k # 'r) = SND (SND z)
End

(* The secret input is indistinguishable from a uniform key, given the view
   and the other inputs. *)
Definition ind_real_def:
  ind_real Su B = bind Su (\z. B (v z) (r z) (k z))
End
Definition ind_rand_def:
  ind_rand Su keys B = bind Su (\z. bind (unif keys) (\k'. B (v z) (r z) k'))
End
Definition ind_adv_def:
  ind_adv Su keys B = abs (win (ind_real Su B) - win (ind_rand Su keys B))
End

(* PRF security of H in its first argument, one query, other input chosen by
   the adversary's first stage C1. *)
Definition prf_real_def:
  prf_real H keys C1 C2 =
    bind C1 (\sx. bind (unif keys) (\kk. C2 (FST sx) (H kk (SND sx))))
End
Definition prf_adv_def:
  prf_adv H keys outs C1 C2 =
    abs (win (prf_real H keys C1 C2) - win (prf_rand outs C1 C2))
End

(* The derived key against a random key. *)
Definition kdf_real_def:
  kdf_real Su H A = bind Su (\z. A (v z) (H (k z) (r z)))
End
Definition kdf_rand_def:
  kdf_rand Su outs A = bind Su (\z. bind (unif outs) (\o'. A (v z) o'))
End
Definition kdf_adv_def:
  kdf_adv Su H outs A = abs (win (kdf_real Su H A) - win (kdf_rand Su outs A))
End

Definition kred_B_def:
  kred_B H A = \vv rr kk. A vv (H kk rr)
End
Definition kred_C1_def:
  kred_C1 Su = bind Su (\z. ret (v z, r z))
End

val kdf_defs = [win_def, pr_def, ind_real_def, ind_rand_def, prf_real_def,
                prf_rand_def, kdf_real_def, kdf_rand_def, kred_B_def,
                kred_C1_def, ex_bind, ex_ret];

(* The key-derivation lemma: if one input of the derivation is
   indistinguishable from random, and H is a PRF keyed by that input, the
   derived key is indistinguishable from random. *)
Theorem kdf_one_secret:
  !Su H keys outs A.
    kdf_adv Su H outs A <=
      ind_adv Su keys (kred_B H A) +
      prf_adv H keys outs (kred_C1 Su) A
Proof
  rpt gen_tac >> rewrite_tac[kdf_adv_def, ind_adv_def, prf_adv_def] >>
  `win (kdf_real Su H A) = win (ind_real Su (kred_B H A))` by
    (simp kdf_defs) >>
  `win (ind_rand Su keys (kred_B H A)) =
   win (prf_real H keys (kred_C1 Su) A)` by
    (simp kdf_defs) >>
  `win (prf_rand outs (kred_C1 Su) A) = win (kdf_rand Su outs A)` by
    (simp kdf_defs) >>
  ntac 3 (pop_assum SUBST1_TAC) >> REAL_ARITH_TAC
QED

(* Decisional Diffie-Hellman over a group with scalars sc, public-key map
   pub, shared-secret map dh and elements elems. *)
Definition ddh_real_def:
  ddh_real sc pub dh B =
    bind (unif sc) (\x. bind (unif sc) (\y. B (pub x) (pub y) (dh x (pub y))))
End
Definition ddh_rand_def:
  ddh_rand sc pub elems B =
    bind (unif sc) (\x. bind (unif sc) (\y.
      bind (unif elems) (\g. B (pub x) (pub y) g)))
End
Definition ddh_adv_def:
  ddh_adv sc pub dh elems B =
    abs (win (ddh_real sc pub dh B) - win (ddh_rand sc pub elems B))
End

(* ECDH as a KEM (DHKEM): the key pair is a scalar and its public key; to
   encapsulate, pick an ephemeral scalar y and send pub y; the key is the
   shared secret. *)
Definition dhkg_def:
  dhkg sc pub = bind (unif sc) (\x. ret (pub x, x))
End
Definition dhenc_def:
  dhenc sc pub dh pk = bind (unif sc) (\y. ret (pub y, dh y pk))
End

(* DH is symmetric: dh x (pub y) = dh y (pub x). *)
Theorem dhkem_ind_cpa:
  !sc pub dh elems A.
    (!x y. dh y (pub x) = dh x (pub y)) ==>
    kem_adv (dhkg sc pub) (dhenc sc pub dh) elems A =
    ddh_adv sc pub dh elems A
Proof
  rw[kem_adv_def, ddh_adv_def, kem_real_def, kem_rand_def, dhkg_def,
     dhenc_def, ddh_real_def, ddh_rand_def, win_def, pr_def, ex_bind, ex_ret]
QED


(* A setup in which the secret input is a Diffie-Hellman value dh x (pub y)
   of two fresh scalars, and everything else the adversary sees, and every
   other input, is computed from pub x, pub y and independent samples w. *)
Definition dh_setup_def:
  dh_setup sc pub dh Rest V R =
    bind (unif sc) (\x. bind (unif sc) (\y. bind Rest (\w.
      ret (V (pub x) (pub y) w, dh x (pub y), R (pub x) (pub y) w))))
End

Definition dred_def:
  dred Rest V R H A =
    \X Y g. bind Rest (\w. A (V X Y w) (H g (R X Y w)))
End

Theorem dh_secret:
  !sc pub dh elems Rest V R H outs A.
    kdf_adv (dh_setup sc pub dh Rest V R) H outs A <=
      ddh_adv sc pub dh elems (dred Rest V R H A) +
      prf_adv H elems outs (kred_C1 (dh_setup sc pub dh Rest V R)) A
Proof
  rpt gen_tac >>
  `ind_adv (dh_setup sc pub dh Rest V R) elems (kred_B H A) =
   ddh_adv sc pub dh elems (dred Rest V R H A)` by
    (rw[ind_adv_def, ddh_adv_def] >> AP_TERM_TAC >>
     `!a b c d. a = c /\ b = d ==> a - b = c - d` by rw[] >>
     pop_assum irule >>
     simp ([dh_setup_def, ddh_real_def, ddh_rand_def, dred_def, v_def, k_def,
            r_def] @ kdf_defs) >> EXEQ_TAC) >>
  metis_tac[kdf_one_secret]
QED

(* The same with a KEM shared secret as the secret input. *)
Definition kem_setup_def:
  kem_setup kg enc Rest V R =
    bind kg (\ks. bind (enc (FST ks)) (\ck. bind Rest (\w.
      ret (V (FST ks) (FST ck) w, SND ck, R (FST ks) (FST ck) w))))
End

Definition kred_def:
  kred Rest V R H A =
    \pk ct kk. bind Rest (\w. A (V pk ct w) (H kk (R pk ct w)))
End

Theorem kem_secret:
  !kg enc keys Rest V R H outs A.
    kdf_adv (kem_setup kg enc Rest V R) H outs A <=
      kem_adv kg enc keys (kred Rest V R H A) +
      prf_adv H keys outs (kred_C1 (kem_setup kg enc Rest V R)) A
Proof
  rpt gen_tac >>
  `ind_adv (kem_setup kg enc Rest V R) keys (kred_B H A) =
   kem_adv kg enc keys (kred Rest V R H A)` by
    (rw[ind_adv_def, kem_adv_def] >> AP_TERM_TAC >>
     `!a b c d. a = c /\ b = d ==> a - b = c - d` by rw[] >>
     pop_assum irule >>
     simp ([kem_setup_def, kem_real_def, kem_rand_def, kred_def, v_def,
            k_def, r_def] @ kdf_defs) >> EXEQ_TAC) >>
  metis_tac[kdf_one_secret]
QED

val _ = export_theory();
