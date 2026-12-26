import CapstanVerification.Source.Return

/-!
The instructions that stay in their function: `ccam_call_machine_step` hands the active frame to
`ccam_machine_step` and copies the result back.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

theorem trapText_ne (t : TrapCode) : trapText t ≠ "" := by cases t <;> simp [trapText]

/-- An instruction that stays in its function changes only the program counter and the registers. -/
theorem local_keeps {P lim f c i c'} (hl : Local i) (h : Compiler.Ccam.exec P lim f c i = .ok (.cont c')) :
    c' = { c with top := { c.top with pc := c'.top.pc, regs := c'.top.regs } } := by
  cases i <;> simp only [Local] at hl <;>
    simp only [Compiler.Ccam.exec, writeNext, goto] at h <;> repeat' split at h
  all_goals first
    | (simp at h; done)
    | (simp only [Except.ok.injEq, Next.cont.injEq] at h; subst h; rfl)

theorem local_not_done {P lim f c i o} (hl : Local i) :
    Compiler.Ccam.exec P lim f c i ≠ .ok (.done o) := by
  cases i <;> simp only [Local] at hl <;>
    simp only [Compiler.Ccam.exec, writeNext, goto] <;> repeat' split
  all_goals simp

/-- The operation codes `ccam_call_machine_step` keeps for itself. -/
theorem local_op {fs i} (hl : Local i) (hf : InstrFields fs i) : ∃ k, get fs "op" = some (.int k) ∧
    k ≠ 17 ∧ k ≠ 13 ∧ k ≠ 14 := by
  cases i <;> simp only [Local] at hl <;> simp only [InstrFields] at hf
  case arith op d l r => cases op <;> exact ⟨_, hf.1, by decide, by decide, by decide⟩
  case cmp op d l r => cases op <;> exact ⟨_, hf.1, by decide, by decide, by decide⟩
  all_goals exact ⟨_, hf.1, by decide, by decide, by decide⟩

theorem setIndex_same {h : Heap} {l : Nat} {xs : List Val} {k : Nat} {v : Val}
    (hl : h[l]? = some (.list xs)) (hk : xs[k]? = some v) :
    setIndex h (.ref l) (.int k) v = .ok h := by
  have hi := (List.getElem?_eq_some_iff.1 hk).1
  simp only [setIndex, getList_ref, setList_ref, hl, listOf_list, ok_bind, position]
  rw [if_pos ⟨by omega, by omega⟩]
  have : xs.set k v = xs := by
    apply List.ext_getElem? fun i => ?_
    by_cases h : k = i
    · subst h; simp [hi, ← hk]
    · rw [List.getElem?_set_ne h]
  simp only [ok_bind, Int.toNat_ofNat, this, set_same hl]

theorem Linked.retop {P : Compiler.Ccam.Program} {L : List Frame} {x y : Frame} (H : Linked P (L ++ [x]))
    (h1 : y.fn = x.fn) (h2 : y.dst = x.dst) : Linked P (L ++ [y]) := by
  have key : ∀ (j : Nat) (z : Frame), (L ++ [y])[j]? = some z →
      ∃ w, (L ++ [x])[j]? = some w ∧ w.fn = z.fn ∧ w.dst = z.dst := by
    intro j z hz
    by_cases hj : j < L.length
    · rw [List.getElem?_append_left hj] at hz ⊢; exact ⟨z, hz, rfl, rfl⟩
    · have : j = L.length := by
        have := (List.getElem?_eq_some_iff.1 hz).1; simp at this; omega
      subst this
      simp at hz ⊢; subst hz; exact ⟨h1.symm, h2.symm⟩
  intro k c fr hc hf
  obtain ⟨c', a1, a2, -⟩ := key k c hc
  obtain ⟨fr', a3, a4, a5⟩ := key (k + 1) fr hf
  have := H k c' fr' a1 a3
  rwa [a2, a4, a5] at this

theorem FrameIds.touch {h h' : Heap} {m fl t d : Nat} {ts : List Nat} {M : MachineRec} {id fr r dd fr'}
    (H : FrameIds h fl d) (hm : h[m]? = some M.obj) (ht : h[t]? = some (frameObj id fr r dd))
    (hts : ∀ x ∈ ts, ∃ fs, h[x]? = some (.struct "CCAMRegister" fs)) (hfl : h'[fl]? = h[fl]?)
    (hpos : 0 < id) (ht' : h'[t]? = some (frameObj id fr' r dd))
    (L : Later h h' (Touched m fl t ts)) : FrameIds h' fl d := by
  obtain ⟨xs, h1, h2, h3⟩ := H
  refine ⟨xs, hfl.trans h1, h2, fun k hk => ?_⟩
  obtain ⟨a, fs, id', e1, e2, e3⟩ := h3 k hk
  by_cases ha : a = t
  · subst ha; exact ⟨a, _, id, e1, ht', by simp [get], hpos⟩
  · refine ⟨a, fs, id', e1, ?_, e3⟩
    rw [L.2 a (lt_of_holds e2), e2]
    rintro (rfl | rfl | rfl | hx)
    · simp [hm, MachineRec.obj] at e2
    · simp [h1] at e2
    · exact ha rfl
    · obtain ⟨fs, e⟩ := hts a hx; simp [e] at e2

theorem local_run {h m M P lim s A as rl next maxR maxC} (R : Rep h m M P lim s A as rl next maxR maxC)
    {aa id r dd fa lk rt ci cs pcn lks ss f}
    (T : Active h M P s A as aa id r dd fa lk rt ci cs pcn lks ss f) {ia fs i}
    (hia : h[ia]? = some (.struct "CCAMInstruction" fs)) (hf : InstrFields fs i) (hl : Local i)
    (hi : f.code[s.top.pc]? = some i) (ok : InstrOk P f i) (hst : s.steps < lim.maxSteps) (F : Nat)
    (hF : s.rest.length + 5 ≤ F) :
    ∃ h', Runs' F m aa fa ia s.top.pc h h' ∧ Leaves h' m P lim (step P lim s) := by
  obtain ⟨op, f1, n1, n2, n3⟩ := local_op hl hf
  have b := R.bounds
  have sl := stackOf_length s
  have hdep := R.depth
  have hstp := R.steps
  have hms := R.maxSteps
  have hM := R.machine
  have hfr := T.frame.obj
  have hfo := T.func.obj
  let S : StateRec := ⟨r, ci, s.top.pc, M.steps, M.maxSteps, false, false, 0, false, "", "", M.out, M.maxOut⟩
  have L1 : Later h (h ++ [S.obj]) (fun _ => False) := later_append _ _ _
  have hS := holds_new h S.obj []
  have hcode : CodeAt (h ++ [S.obj]) ci f.code := T.func.code.keep (fl := M.frames) (keeps_append _ _ _) T.func.others.2.1
  have hregs := T.frame.regs.append [S.obj]
  have hM1 := holds_append hM [S.obj]
  have hfr1 := holds_append hfr [S.obj]
  have hfo1 := holds_append hfo [S.obj]
  have hl1 := holds_append R.list [S.obj]
  obtain ⟨h1, hh1⟩ := name_heap (h ++ [S.obj])
  rw [hh1] at L1 hS hcode hregs hM1 hfr1 hfo1 hl1
  have RD : Ready h1 h.length S (as s.rest.length) f s.top.regs s.top.pc i :=
    ⟨hS, hcode, hregs, rfl, ⟨by simp only [S]; omega, by simp only [S]; omega, by simp only [S]; omega⟩,
      rfl, hi, T.func.small.1⟩
  obtain ⟨n, rfl⟩ : ∃ n, F = n + 4 := ⟨F - 4, by omega⟩
  obtain ⟨h2, hrun, L2, H2⟩ := machine_step_refines (P := P) (lim := lim)
    (c := { s with steps := s.steps + 1 }) RD rfl rfl ok hl n
  -- what the inner step left alone
  have old : ∀ {b : Nat} {o : Obj}, h[b]? = some o → b ∉ as s.rest.length → h1[b]? = some o → h2[b]? = some o := by
    intro b o hb hn hb1
    rw [L2.2 b (lt_of_holds hb1) (by
      rintro (e | e)
      · have := lt_of_holds hb; omega
      · exact hn e), hb1]
  have nr : ∀ {b : Nat} {o : Obj}, h[b]? = some o → (∀ fs, o ≠ .struct "CCAMRegister" fs) → b ∉ as s.rest.length := by
    intro b o hb hn hm
    obtain ⟨fs, e⟩ := T.frame.regs.kind hm; rw [e] at hb; exact hn _ (Option.some.inj hb).symm
  have hM2 := old hM (nr hM (by simp [MachineRec.obj])) hM1
  have hfr2 := old hfr (nr hfr (by simp [frameObj])) hfr1
  have hfo2 := old hfo (nr hfo (by simp)) hfo1
  have hl2 := old R.list (nr R.list (by simp)) hl1
  have hne : m ≠ aa := by rintro rfl; simp [hM, MachineRec.obj, frameObj] at hfr
  have hnl : m ≠ M.frames := by intro e; have := R.list; rw [← e, hM] at this; simp [MachineRec.obj] at this
  have hal : aa ≠ M.frames := by intro e; have := R.list; rw [← e, hfr] at this; simp [frameObj] at this
  have hst1 : h.length ≠ m := by have := lt_of_holds hM; omega
  have hst2 : h.length ≠ aa := by have := lt_of_holds hfr; omega
  have hafa : aa ≠ fa := by rintro rfl; simp [hfo, frameObj] at hfr
  have hmfa : m ≠ fa := by rintro rfl; simp [hfo, MachineRec.obj] at hM
  have e4 : fit (M.depth - 1) = .ok (.int ((s.rest.length : Nat) : Int)) := by
    rw [fit_ok (by unfold intMin; omega) (by omega)]; congr 2; omega
  have hidx : (A.map Val.ref)[s.rest.length]? = some (.ref aa) := by simp [T.addr]
  have Lh2 : Later h h2 (· ∈ as s.rest.length) := by
    refine ⟨by have := L1.1; have := L2.1; omega, fun a ha hn => ?_⟩
    rw [L2.2 a (by have := L1.1; omega) (by
      rintro (e | e)
      · omega
      · exact hn e), L1.2 a ha (fun x => x)]
  -- the machine counts the step
  have e1 := holds_set hM2 M.count.obj
  have e2 := holds_set_ne (o' := M.count.obj) hfr2 hne
  have e3 := holds_set_ne (o' := M.count.obj) hfo2 hmfa
  have e5 := holds_set_ne (o' := M.count.obj) hl2 hnl
  have L3 : Later h (h2.set m M.count.obj) (Touched m M.frames aa (as s.rest.length)) :=
    (Lh2.mono fun _ e => .inr (.inr (.inr e))).trans (later_set _ _ (.inl rfl))
  have hst3 : ∀ {o : Obj}, h2[h.length]? = some o → (h2.set m M.count.obj)[h.length]? = some o :=
    fun e => holds_set_ne e hst1.symm
  have hr3 : ∀ {regs}, RegsAt h2 r (as s.rest.length) f.regTypes regs →
      RegsAt (h2.set m M.count.obj) r (as s.rest.length) f.regTypes regs := fun H =>
    let N := H.ne_of_struct hM2 (by decide); H.set _ N.1 N.2
  obtain ⟨h3, hh3⟩ := name_heap (h2.set m M.count.obj)
  rw [hh3] at e1 e2 e3 e5 L3 hst3 hr3
  have hstk := R.stack
  cases hx : Compiler.Ccam.exec P lim f { s with steps := s.steps + 1 } i with
  | ok nx =>
    cases nx with
    | done o => exact absurd hx (local_not_done hl)
    | cont c' =>
      rw [hx] at H2
      have hc' := local_keeps hl hx
      obtain ⟨H2, G2⟩ := H2
      have hsx := hst3 H2
      have G3 := hr3 G2
      have tne := G3.ne_of_struct e2 (by decide)
      have q1 := holds_set_ne (o' := frameObj id c'.top r dd) e1 hne.symm
      have q2 := holds_set e2 (frameObj id c'.top r dd)
      have q3 := holds_set_ne (o' := frameObj id c'.top r dd) e5 hal
      have q4 := holds_set_ne (o' := frameObj id c'.top r dd) hsx hst2.symm
      have G4 := G3.set (frameObj id c'.top r dd) tne.1 tne.2
      have L4 : Later h (h3.set aa (frameObj id c'.top r dd)) (Touched m M.frames aa (as s.rest.length)) :=
        L3.trans (later_set _ _ (.inr (.inr (.inl rfl))))
      obtain ⟨h4, hh4⟩ := name_heap (h3.set aa (frameObj id c'.top r dd))
      rw [hh4] at q1 q2 q3 q4 G4 L4
      have g2 := setIndex_same q3 hidx
      have t1 : c'.top.fn = s.top.fn := by rw [hc']
      have t2 : c'.top.dst = s.top.dst := by rw [hc']
      have t3 : c'.rest = s.rest := by rw [hc']
      have t4 : c'.steps = s.steps + 1 := by rw [hc']
      refine ⟨h4, ?_, ?_⟩
      · simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
          MachineRec.obj, frameObj, MachineRec.count, StateRec.obj, S, t1, t2] at *
        run_source [op_call, op_ret, op_ret_void, hM, hfr, hfo, hia, f1, Val.int.injEq, n1, n2, n3, hh1, hrun,
          hM1, hfr1, hfo1, hM2, hfr2, hfo2, H2, hh3, e1, e2, e3, e5, hsx, hh4, q1, q3, q4, g2, e4, set_same e1]
      · have : step P lim s = .cont c' := by
          simp only [step, if_pos hst, T.frame.func, hi, hx]
        rw [this]
        have hs1 : stackOf s = s.rest.reverse ++ [s.top] := rfl
        have hs2 : stackOf c' = s.rest.reverse ++ [c'.top] := by rw [stackOf, t3]
        have hlen : (stackOf c').length = (stackOf s).length := by rw [hs1, hs2]; simp
        have hsk := R.stack
        have hlk := R.linked
        have hln := R.len
        have hid := R.ids
        refine ⟨{ M with depth := M.depth, nextId := M.nextId, steps := M.steps + 1 }, A, as, _, _, _, _,
          R.next (keeps_touched hM hfr (fun x hx => T.frame.regs.kind hx) ⟨_, R.list⟩ L4) q1 q3 (by omega)
            ?_ ?_ (by omega) (by omega) (by omega) (by omega)⟩
        · rw [hs2]
          rw [hs1] at hsk
          exact hsk.replace hM ⟨_, R.list⟩ (by simpa using T.addr) (by simpa using L4)
            (f' := f) (id' := id) (r' := r) (dd' := dd)
            (by simpa using ⟨by rw [t1]; exact T.frame.func, q2, G4, by rw [t2]; exact T.frame.dest,
              T.frame.other, T.frame.pos⟩)
        · rw [hs2]
          rw [hs1] at hlk
          exact hlk.retop t1 t2
  | error t =>
    rw [hx] at H2
    have hsx := hst3 H2
    have g1 := set_same e2
    have g2 := setIndex_same e5 hidx
    have hpos := T.frame.pos
    obtain ⟨h', hr, H⟩ := trap_ends (P := P) e1 (by exact hdep) (by omega)
      ((R.stack.ids R.list R.len).touch hM hfr (fun x hx => T.frame.regs.kind hx) (by rw [e5, R.list]) hpos e2 L3)
      (R.mem.keep (keeps_touched hM hfr (fun x hx => T.frame.regs.kind hx) ⟨_, R.list⟩ L3) R.apart) T.frame.func t
      (n + 4) hF
    refine ⟨h', ?_, ?_⟩
    · have tn := trapText_ne t
      simp only [Runs', callDispatch, ccam_call_machine_step, List.drop_succ_cons, List.drop_zero,
        MachineRec.obj, frameObj, MachineRec.count, trapped, StateRec.obj, S] at *
      run_source [op_call, op_ret, op_ret_void, hM, hfr, hfo, hia, f1, Val.int.injEq, n1, n2, n3, hh1, hrun, hM1,
        hfr1, hfo1, hM2, hfr2, hfo2, H2, hh3, e1, e2, e3, e5, hsx, g1, g2, e4, set_same e1, decide_false, tn, hr]
    · have : step P lim s = .done (.trap t s.top.fn s.top.pc) := by
        simp only [step, if_pos hst, T.frame.func, hi, hx]
      rw [this]; exact H

end CapstanVerification.Source
