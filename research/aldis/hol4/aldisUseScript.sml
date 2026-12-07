open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisKDFTheory aldisLib;

val _ = new_theory "aldisUse";

(* One-time security of a deterministic authenticated encryption scheme:
   with a uniform key used once, encryptions of m0 and m1 are
   indistinguishable. *)
Definition ot_adv_def:
  ot_adv enc keys m0 m1 B =
    abs (win (bind (unif keys) (\kk. B (enc kk m0))) -
         win (bind (unif keys) (\kk. B (enc kk m1))))
End

(* A key from setup Su encrypts message m. *)
Definition use_game_def:
  use_game Su enc m A = bind Su (\z. A (v z) (enc (k z) m))
End

Definition use_B_def:
  use_B enc m A = \vv (rr:'r) kk. A vv (enc kk m)
End
Definition use_C_def:
  use_C Su A = \ct. bind Su (\z. A (v z) ct)
End

(* Using an indistinguishable key: the adversary's advantage in telling
   which message was encrypted is at most twice the key's
   indistinguishability plus the encryption scheme's one-time advantage. *)
Theorem use_key:
  !Su enc keys m0 m1 A.
    abs (win (use_game Su enc m0 A) - win (use_game Su enc m1 A)) <=
      ind_adv Su keys (use_B enc m0 A) + ind_adv Su keys (use_B enc m1 A) +
      ot_adv enc keys m0 m1 (use_C Su A)
Proof
  rpt gen_tac >> rewrite_tac[ind_adv_def, ot_adv_def] >>
  `!m. win (use_game Su enc m A) = win (ind_real Su (use_B enc m A))` by
    simp[use_game_def, ind_real_def, use_B_def, win_def, pr_def, ex_bind] >>
  `!m. win (ind_rand Su keys (use_B enc m A)) =
       win (bind (unif keys) (\kk. use_C Su A (enc kk m)))` by
    (simp[ind_rand_def, use_B_def, use_C_def, win_def, pr_def, ex_bind,
          ex_ret] >> rpt gen_tac >> EXEQ_TAC) >>
  simp[] >> REAL_ARITH_TAC
QED

(* Size hiding (P7.2): messages are padded to their size bucket before
   encryption. Two messages in the same bucket pad to the same length, and
   the one-time security of the encryption, stated for messages of equal
   length, applies to the padded messages. *)
Definition sized_def:
  sized pad enc = \kk m. enc kk (pad m)
End

Theorem P7_2_size_hiding:
  !Su pad enc keys m0 m1 A.
    abs (win (use_game Su (sized pad enc) m0 A) -
         win (use_game Su (sized pad enc) m1 A)) <=
      ind_adv Su keys (use_B (sized pad enc) m0 A) +
      ind_adv Su keys (use_B (sized pad enc) m1 A) +
      ot_adv enc keys (pad m0) (pad m1) (use_C Su A)
Proof
  rpt gen_tac >>
  `ot_adv (sized pad enc) keys m0 m1 (use_C Su A) =
   ot_adv enc keys (pad m0) (pad m1) (use_C Su A)` by
    simp[ot_adv_def, sized_def] >>
  metis_tac[use_key]
QED

(* P5.1: message secrecy. A message key that is indistinguishable from
   random given the adversary's view (by the ratchet theorems) keeps its
   message secret. *)
Theorem P5_1_message_secrecy:
  !Su enc keys m0 m1 A.
    abs (win (use_game Su enc m0 A) - win (use_game Su enc m1 A)) <=
      ind_adv Su keys (use_B enc m0 A) + ind_adv Su keys (use_B enc m1 A) +
      ot_adv enc keys m0 m1 (use_C Su A)
Proof
  rw[use_key]
QED

(* P9.2: file secrecy. A file key from the hybrid KEM, padded file. *)
Theorem P9_2_file_secrecy:
  !Su pad enc keys m0 m1 A.
    abs (win (use_game Su (sized pad enc) m0 A) -
         win (use_game Su (sized pad enc) m1 A)) <=
      ind_adv Su keys (use_B (sized pad enc) m0 A) +
      ind_adv Su keys (use_B (sized pad enc) m1 A) +
      ot_adv enc keys (pad m0) (pad m1) (use_C Su A)
Proof
  rw[P7_2_size_hiding]
QED

(* P10.3: emergency wipe. Data is encrypted under a key that only the
   wrapping key protects; once the wrapping key is destroyed, the wrapped
   data key is a uniform key the adversary has never seen used (Su gives
   the adversary everything left on the phone), so the data is as secret as
   one-time AES-256-GCM allows. *)
Theorem P10_3_emergency_wipe:
  !Su enc keys m0 m1 A.
    abs (win (use_game Su enc m0 A) - win (use_game Su enc m1 A)) <=
      ind_adv Su keys (use_B enc m0 A) + ind_adv Su keys (use_B enc m1 A) +
      ot_adv enc keys m0 m1 (use_C Su A)
Proof
  rw[use_key]
QED

(* P13.3: destruction of an archive entry's key, the same argument. *)
Theorem P13_3_destruction:
  !Su enc keys m0 m1 A.
    abs (win (use_game Su enc m0 A) - win (use_game Su enc m1 A)) <=
      ind_adv Su keys (use_B enc m0 A) + ind_adv Su keys (use_B enc m1 A) +
      ot_adv enc keys m0 m1 (use_C Su A)
Proof
  rw[use_key]
QED

(* P10.1: locked seizure. The storage key is KDF (chip_secret, passcode
   key); the chip secret never leaves the chip, so for a seized, locked
   phone it is a uniform secret input the adversary does not hold. *)
Theorem P10_1_locked_seizure:
  !Su H keys outs A.
    kdf_adv Su H outs A <=
      ind_adv Su keys (kred_B H A) + prf_adv H keys outs (kred_C1 Su) A
Proof
  rw[kdf_one_secret]
QED

val _ = export_theory();
