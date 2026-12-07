open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisKDFTheory
     aldisChainTheory aldisLib;

val _ = new_theory "aldisSteps";

(* Healing steps. In each, the adversary already holds the old secret state
   ost (it compromised it), and sees the public values of the fresh step.
   The new state is KDF ost s for the fresh secret s. *)

(* An elliptic-curve ratchet step with fresh keys on both sides. *)
Definition dh_step_def:
  dh_step sc pub dh ostd =
    dh_setup sc pub dh ostd (\X Y ost. (X, Y, ost)) (\X Y ost. ost)
End

(* A KEM step: one side's fresh (or long-term) KEM key, the other side
   encapsulates to it. The adversary also holds side information leaked by
   sided, for example every elliptic-curve secret. *)
Definition kem_step_def:
  kem_step kg enc ostd sided =
    kem_setup kg enc (bind ostd (\ost. bind sided (\sd. ret (ost, sd))))
      (\pk ct w. (pk, ct, w)) (\pk ct w. FST w)
End

Definition flipk_def:
  flipk KDF = \s ost. KDF ost s
End

(* P5.4: classical post-compromise security. After a full compromise, an
   elliptic-curve step the adversary did not take part in gives a new root
   key indistinguishable from random. *)
Theorem P5_4_classical_pcs:
  !sc pub dh elems ostd KDF outs A.
    kdf_adv (dh_step sc pub dh ostd) (flipk KDF) outs A <=
      ddh_adv sc pub dh elems
        (dred ostd (\X Y ost. (X, Y, ost)) (\X Y ost. ost) (flipk KDF) A) +
      prf_adv (flipk KDF) elems outs (kred_C1 (dh_step sc pub dh ostd)) A
Proof
  rw[dh_step_def] >> irule dh_secret
QED

(* P5.5: post-quantum post-compromise security. The same after one KEM
   epoch, against an adversary who also holds every elliptic-curve secret. *)
Theorem P5_5_pq_pcs:
  !kg enc keys ostd sided KDF outs A.
    kdf_adv (kem_step kg enc ostd sided) (flipk KDF) outs A <=
      kem_adv kg enc keys
        (kred (bind ostd (\ost. bind sided (\sd. ret (ost, sd))))
              (\pk ct w. (pk, ct, w)) (\pk ct w. FST w) (flipk KDF) A) +
      prf_adv (flipk KDF) keys outs (kred_C1 (kem_step kg enc ostd sided)) A
Proof
  rw[kem_step_def] >> irule kem_secret
QED

(* P5.6: post-quantum authentication of Alice. Bob's first reply
   encapsulates to Alice's identity KEM key; the next root key is
   indistinguishable from random to anyone without Alice's identity KEM
   secret, even holding the session key from P4 and every elliptic-curve
   secret. Same form, with kg Alice's identity key generation. *)
Theorem P5_6_pq_auth_alice:
  !kgA enc keys skd sided KDF outs A.
    kdf_adv (kem_step kgA enc skd sided) (flipk KDF) outs A <=
      kem_adv kgA enc keys
        (kred (bind skd (\ost. bind sided (\sd. ret (ost, sd))))
              (\pk ct w. (pk, ct, w)) (\pk ct w. FST w) (flipk KDF) A) +
      prf_adv (flipk KDF) keys outs (kred_C1 (kem_step kgA enc skd sided)) A
Proof
  rw[] >> irule P5_5_pq_pcs
QED

(* P5.3 forward secrecy is chain_forward_secrecy in aldisChain. *)
Theorem P5_3_forward_secrecy:
  !G ck mk n A.
    fs_adv G ck mk n A <= rsum (\i. prg_adv G ck mk (fsred G mk n A i)) n
Proof
  rw[chain_forward_secrecy]
QED

(* Groups (P6) use a hybrid KEM to deliver each epoch's commit secret, and
   derive the epoch secret as KDF init_secret commit_secret. *)

(* P6.1: group secrecy. An outsider holding the previous init secret and
   every elliptic-curve secret cannot tell the epoch secret from random. *)
Theorem P6_1_group_secrecy:
  !kg enc keys ostd sided KDF outs A.
    kdf_adv (kem_step kg enc ostd sided) (flipk KDF) outs A <=
      kem_adv kg enc keys
        (kred (bind ostd (\ost. bind sided (\sd. ret (ost, sd))))
              (\pk ct w. (pk, ct, w)) (\pk ct w. FST w) (flipk KDF) A) +
      prf_adv (flipk KDF) keys outs (kred_C1 (kem_step kg enc ostd sided)) A
Proof
  rw[] >> irule P5_5_pq_pcs
QED

(* P6.5: removal. A removed member holds the old init secret (in ostd) but
   not the KEM keys of the remaining members, to which the new commit
   secret is encapsulated. *)
Theorem P6_5_removal:
  !kg enc keys ostd sided KDF outs A.
    kdf_adv (kem_step kg enc ostd sided) (flipk KDF) outs A <=
      kem_adv kg enc keys
        (kred (bind ostd (\ost. bind sided (\sd. ret (ost, sd))))
              (\pk ct w. (pk, ct, w)) (\pk ct w. FST w) (flipk KDF) A) +
      prf_adv (flipk KDF) keys outs (kred_C1 (kem_step kg enc ostd sided)) A
Proof
  rw[] >> irule P5_5_pq_pcs
QED

(* P6.6: post-compromise security. A compromised member refreshes its leaf
   key: the adversary holds the old group state, and the commit secret is
   encapsulated under the fresh key. *)
Theorem P6_6_group_pcs:
  !kg enc keys ostd sided KDF outs A.
    kdf_adv (kem_step kg enc ostd sided) (flipk KDF) outs A <=
      kem_adv kg enc keys
        (kred (bind ostd (\ost. bind sided (\sd. ret (ost, sd))))
              (\pk ct w. (pk, ct, w)) (\pk ct w. FST w) (flipk KDF) A) +
      prf_adv (flipk KDF) keys outs (kred_C1 (kem_step kg enc ostd sided)) A
Proof
  rw[] >> irule P5_5_pq_pcs
QED

(* P6.9: cross-group healing. The refresh commits in every group the device
   belongs to; groups is the list of each group's old state and side
   information, and every group heals with its own bound. *)
Theorem P6_9_cross_group_healing:
  !kg enc keys KDF outs A groups.
    EVERY (\gs.
      kdf_adv (kem_step kg enc (FST gs) (SND gs)) (flipk KDF) outs A <=
        kem_adv kg enc keys
          (kred (bind (FST gs) (\ost. bind (SND gs) (\sd. ret (ost, sd))))
                (\pk ct w. (pk, ct, w)) (\pk ct w. FST w) (flipk KDF) A) +
        prf_adv (flipk KDF) keys outs
          (kred_C1 (kem_step kg enc (FST gs) (SND gs))) A) groups
Proof
  rw[listTheory.EVERY_MEM] >> irule P5_5_pq_pcs
QED

(* P6.7: forward secrecy of epochs. Epoch secrets form a chain. *)
Theorem P6_7_group_forward_secrecy:
  !G ck mk n A.
    fs_adv G ck mk n A <= rsum (\i. prg_adv G ck mk (fsred G mk n A i)) n
Proof
  rw[chain_forward_secrecy]
QED

(* P8.5: call-key secrecy. The call key comes from the hybrid KEM. *)
Theorem P8_5_call_key_secrecy:
  !kg1 enc1 keys1 kg2 enc2 keys2 H outs A.
    kem_adv (hkg kg1 kg2) (henc enc1 enc2 H) outs A <=
      kem_adv kg1 enc1 keys1 (red_kem1 kg2 enc2 H A) +
      prf1_adv H keys1 outs (red_prf1 kg1 enc1 kg2 enc2) (red_A A) /\
    kem_adv (hkg kg1 kg2) (henc enc1 enc2 H) outs A <=
      kem_adv kg2 enc2 keys2 (red_kem2 kg1 enc1 H A) +
      prf2_adv H keys2 outs (red_prf2 kg1 enc1 kg2 enc2) (red_A A)
Proof
  rw[hybrid_kem_combiner]
QED

(* P8.6: forward secrecy per call. Each call uses fresh ephemeral
   elliptic-curve keys on both phones, erased when it ends; later
   compromise of everything else (ostd) leaves the call key random. *)
Theorem P8_6_call_forward_secrecy:
  !sc pub dh elems ostd KDF outs A.
    kdf_adv (dh_step sc pub dh ostd) (flipk KDF) outs A <=
      ddh_adv sc pub dh elems
        (dred ostd (\X Y ost. (X, Y, ost)) (\X Y ost. ost) (flipk KDF) A) +
      prf_adv (flipk KDF) elems outs (kred_C1 (dh_step sc pub dh ostd)) A
Proof
  rw[P5_4_classical_pcs]
QED

(* P8.7: group call rekeying. A member who leaves holds the old call key
   but not the new one, which is delivered by KEM to remaining members. *)
Theorem P8_7_call_rekeying:
  !kg enc keys ostd sided KDF outs A.
    kdf_adv (kem_step kg enc ostd sided) (flipk KDF) outs A <=
      kem_adv kg enc keys
        (kred (bind ostd (\ost. bind sided (\sd. ret (ost, sd))))
              (\pk ct w. (pk, ct, w)) (\pk ct w. FST w) (flipk KDF) A) +
      prf_adv (flipk KDF) keys outs (kred_C1 (kem_step kg enc ostd sided)) A
Proof
  rw[] >> irule P5_5_pq_pcs
QED

(* P10.2: deletion. Storage keys rotate along a chain and old ones are
   erased; after rotation, deleted entries' keys are indistinguishable
   from random even to someone who seizes the current key. *)
Theorem P10_2_deletion:
  !G ck mk n A.
    fs_adv G ck mk n A <= rsum (\i. prg_adv G ck mk (fsred G mk n A i)) n
Proof
  rw[chain_forward_secrecy]
QED

val _ = export_theory();
