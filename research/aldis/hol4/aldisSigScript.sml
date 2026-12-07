open HolKernel boolLib bossLib Parse;
open realTheory realLib aldisProbTheory aldisKEMTheory aldisLib;

val _ = new_theory "aldisSig";

(* Layer 3: an adaptive adversary making n queries to a deterministic
   oracle orc. nx chooses the next query from the transcript so far. *)
Definition runq_def:
  (runq 0 nx orc = []) /\
  (runq (SUC n) nx orc =
     let t = runq n nx orc in t ++ [(nx t, orc (nx t))])
End

Definition tmap_def:
  tmap g t = MAP (\qa. (FST qa, g (FST qa) (SND qa))) t
End

Theorem tmap_FST:
  !g t. MAP FST (tmap g t) = MAP FST t
Proof
  rw[tmap_def, listTheory.MAP_MAP_o, combinTheory.o_DEF] >> AP_THM_TAC >> AP_TERM_TAC >> rw[FUN_EQ_THM]
QED

(* Simulation: if a reduction answers each query by transforming its own
   oracle's answer, the adversary sees the transformed transcript. *)
Theorem runq_sim:
  !n nxA nxB g orc.
    (!t. nxB t = nxA (tmap g t)) ==>
    runq n nxA (\q. g q (orc q)) = tmap g (runq n nxB orc)
Proof
  Induct >- rw[runq_def, tmap_def] >>
  rpt strip_tac >> first_x_assum drule >>
  disch_then (qspec_then `orc` assume_tac) >>
  simp[runq_def] >> asm_rewrite_tac[] >> simp[tmap_def]
QED

(* Existential unforgeability under adaptive chosen-message attack, for
   deterministic signing. *)
Definition euf_def:
  euf kg sign verify cd n nx fin =
    bind kg (\ks. bind cd (\c.
      ret (let t = runq n (nx (FST ks) c) (sign (SND ks)) in
           let ms = fin (FST ks) c t in
           verify (FST ks) (FST ms) (SND ms) /\ ~MEM (FST ms) (MAP FST t))))
End

(* The hybrid signature: both halves, over the same message. *)
Definition hsign_def:
  hsign sign1 sign2 sk = \m. (sign1 (FST sk) m, sign2 (SND sk) m)
End

Definition hverify_def:
  hverify v1 v2 pk m s = (v1 (FST pk) m (FST s) /\ v2 (SND pk) m (SND s))
End

(* Reduction to the first half: the reduction makes the second key pair
   itself and signs with it. *)
Definition sred1_cd_def:
  sred1_cd cd kg2 = bind cd (\c. bind kg2 (\k2. ret (c, k2)))
End

Definition sred1_nx_def:
  sred1_nx sign2 nx p1 cc =
    \t. nx (p1, FST (SND cc)) (FST cc)
           (tmap (\m a. (a, sign2 (SND (SND cc)) m)) t)
End

Definition sred1_fin_def:
  sred1_fin sign2 fin p1 cc t =
    let ms = fin (p1, FST (SND cc)) (FST cc)
                 (tmap (\m a. (a, sign2 (SND (SND cc)) m)) t)
    in (FST ms, FST (SND ms))
End

Definition sred2_cd_def:
  sred2_cd cd kg1 = bind cd (\c. bind kg1 (\k1. ret (c, k1)))
End

Definition sred2_nx_def:
  sred2_nx sign1 nx p2 cc =
    \t. nx (FST (SND cc), p2) (FST cc)
           (tmap (\m a. (sign1 (SND (SND cc)) m, a)) t)
End

Definition sred2_fin_def:
  sred2_fin sign1 fin p2 cc t =
    let ms = fin (FST (SND cc), p2) (FST cc)
                 (tmap (\m a. (sign1 (SND (SND cc)) m, a)) t)
    in (FST ms, SND (SND ms))
End

Theorem sred1_transcript:
  !n nx c p1 s1 k2 sign1 sign2.
    runq n (nx (p1, FST k2) c) (hsign sign1 sign2 (s1, SND k2)) =
    tmap (\m a. (a, sign2 (SND k2) m))
         (runq n (sred1_nx sign2 nx p1 (c, k2)) (sign1 s1))
Proof
  Induct >- rw[runq_def, tmap_def] >>
  rpt gen_tac >> simp_tac std_ss [runq_def, LET_THM] >>
  pop_assum (fn th => rewrite_tac[th]) >>
  simp[sred1_nx_def, hsign_def, tmap_def]
QED

Theorem sred2_transcript:
  !n nx c p2 s2 k1 sign1 sign2.
    runq n (nx (FST k1, p2) c) (hsign sign1 sign2 (SND k1, s2)) =
    tmap (\m a. (sign1 (SND k1) m, a))
         (runq n (sred2_nx sign1 nx p2 (c, k1)) (sign2 s2))
Proof
  Induct >- rw[runq_def, tmap_def] >>
  rpt gen_tac >> simp_tac std_ss [runq_def, LET_THM] >>
  pop_assum (fn th => rewrite_tac[th]) >>
  simp[sred2_nx_def, hsign_def, tmap_def]
QED

val sig_defs = [euf_def, hkg_def, sred1_cd_def, sred2_cd_def, win_def,
                pr_def, ex_bind, ex_ret];

(* A hybrid signature is unforgeable if either half is: any forger of the
   hybrid is, with at least the same success probability, a forger of each
   half, using the explicit reductions above. *)
Theorem hybrid_signature_unforgeable:
  !kg1 kg2 sign1 sign2 v1 v2 cd n nx fin.
    wf kg1 /\ wf kg2 /\ wf cd ==>
    win (euf (hkg kg1 kg2) (hsign sign1 sign2) (hverify v1 v2) cd n nx fin) <=
      win (euf kg1 sign1 v1 (sred1_cd cd kg2) n (sred1_nx sign2 nx)
               (sred1_fin sign2 fin)) /\
    win (euf (hkg kg1 kg2) (hsign sign1 sign2) (hverify v1 v2) cd n nx fin) <=
      win (euf kg2 sign2 v2 (sred2_cd cd kg1) n (sred2_nx sign1 nx)
               (sred2_fin sign1 fin))
Proof
  rpt strip_tac >> simp sig_defs >> EXLE_TAC []
  >- (simp[sred1_transcript, sred1_fin_def, hverify_def, tmap_FST] >>
      rw[] >> fs[]) >>
  simp[sred2_transcript, sred2_fin_def, hverify_def, tmap_FST] >> rw[] >> fs[]
QED

val _ = export_theory();
