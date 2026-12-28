import CapstanVerification.Compiler.Direct.Simple

/-!
Arithmetic: the overflow flag, and the guards that keep `idiv` away from a zero divisor and from
`MIN / -1`.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word Flags Cond upd evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

variable {P : Program} {o : Options} {E : Env} {f : Func} {b : Nat} {cs : Ccam.State} {s : State}

/-- `add`, `sub` and `mul`, after the operands are loaded. -/
theorem checked_sim {i : CInstr} {d : Nat} {c l : List Byte} {op : X64.Alu} {x y z : Int} {fl : Flags}
    {n : Nat} {s' : State} (H : Setup P o E) (h : Ready P o E f b cs s i) (hw : writes i = some d)
    (hs : cs.top.pc + 1 ∈ Ccam.succs cs.top.pc i) (h1 : Inv P o E f b cs s')
    (h10 : s'.regs .r10 = s.regs .r10)
    (hd : f.regTypes[d]? = some .int) (hx : s'.regs .rax = enc (.int x)) (hy : s'.regs .rcx = enc (.int y))
    (hb : (c = bytes [72, 1, 200] ∧ op = .add) ∨ (c = bytes [72, 41, 200] ∧ op = .sub) ∨
      (c = bytes [72, 15, 175, 193] ∧ op = .imul))
    (hop : X64.evalAlu op (enc (.int x)) (enc (.int y)) = (some (enc (.int z)), fl))
    (ho : fl.o = some (decide (¬ InRange z))) (hlow : s'.rip < 2 ^ 29 + 20)
    (hc : Here E s'.rip (c ++ (bytes [15, 128] ++
      (rel32 n (addr P o (.trap cs.top.fn codeOverflow)) ++ (slot false 0 (off P + d) ++ l)))))
    (hr : n = s'.rip + c.length + 6)
    (hn : s'.rip + c.length + 6 + 8 = addr P o (.instr cs.top.fn (cs.top.pc + 1))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s'
      (match Ccam.checked z with
        | .error e => .error e
        | .ok x => Ccam.writeNext f cs d (.int x)) := by
  have hlt := trap_lt H.base H.image H.taken.code h1.func codeOverflow
  have hcl : c.length ≤ 4 := by rcases hb with ⟨rfl, _⟩ | ⟨rfl, _⟩ | ⟨rfl, _⟩ <;> decide
  refine follow1 (fun Q hq => x_arith hb (by rw [hx, hy]; exact hop) hc hq) fun hc => ?_
  refine follow1 (fun Q hq => x_jcc (v := decide (¬ InRange z)) (.inl ⟨rfl, rfl⟩) hc hr
    (by show s'.rip + c.length < _; omega) (by omega) ho hq) fun hc => ?_
  unfold Ccam.checked
  by_cases hz : InRange z
  · simp only [hz, if_true, not_true_eq_false, decide_false]
    exact finish_sim H h hw hs (h1.keep rfl rfl rfl rfl rfl) hd (v := .int z) hz rfl hc hn
  · simp only [hz, if_false, not_false_eq_true, decide_true]
    refine Inv.trap (f := f) (b := b) H ?_ 0
      (fun e => h10.trans (h.noted e)) (.inl ⟨rfl, rfl⟩) rfl <;>
      exact h1.keep rfl rfl rfl rfl rfl

theorem addsub_sim {op : Ccam.ArithOp} {d l r : Nat} (H : Setup P o E)
    (h : Ready P o E f b cs s (.arith op d l r)) (hop : op = .add ∨ op = .sub ∨ op = .mul)
    (hd : f.regTypes[d]? = some .int)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int)
    (hc : At P o E s.rip (body P o cs.top.fn f (.arith op d l r))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s
      (Ccam.exec P (limits o) f cs (.arith op d l r)) := by
  have hn := h.next
  have hlow := h.low
  rcases hop with rfl | rfl | rfl <;>
    simp only [At, body, arith, jcc, place, List.cons_append, List.nil_append, List.append_assoc] at hc <;>
    refine ints_sim H h (by simp [reads]) (by simp [reads]) hl hr hc fun x y hx hy hc => ?_
  · obtain ⟨_, h1, h2⟩ := eval_add hx hy
    exact checked_sim H h rfl (by simp [Ccam.succs]) (h.inv.keep rfl rfl rfl rfl rfl) rfl hd rfl rfl
      (.inl ⟨rfl, rfl⟩) h1 h2 (by show s.rip + 8 + 8 < _; omega) hc rfl hn
  · obtain ⟨_, h1, h2⟩ := eval_sub hx hy
    exact checked_sim H h rfl (by simp [Ccam.succs]) (h.inv.keep rfl rfl rfl rfl rfl) rfl hd rfl rfl
      (.inr (.inl ⟨rfl, rfl⟩)) h1 h2 (by show s.rip + 8 + 8 < _; omega) hc rfl hn
  · obtain ⟨_, h1, h2⟩ := eval_mul hx hy
    exact checked_sim H h rfl (by simp [Ccam.succs]) (h.inv.keep rfl rfl rfl rfl rfl) rfl hd rfl rfl
      (.inr (.inr ⟨rfl, rfl⟩)) h1 h2 (by show s.rip + 8 + 8 < _; omega) hc rfl hn

theorem test_zero {y : Int} (hy : InRange y) :
    evalCond (X64.flagsLogic (enc (.int y) &&& enc (.int y))) .e = some (decide (y = 0)) := by
  simp only [evalCond, X64.flagsLogic, BitVec.and_self, Option.some.injEq, decide_eq_decide]
  exact enc_eq_iff (y := 0) hy (by unfold InRange; omega)

theorem cmp_minus {y : Int} (hy : InRange y) :
    evalCond (X64.flagsSub (enc (.int y)) (BitVec.ofInt 64 (-1))) .ne = some (decide (y ≠ -1)) := by
  have := X64.cmp_eq (enc (.int y)) (BitVec.ofInt 64 (-1))
  simp only [evalCond] at this ⊢
  have he : decide (enc (.int y) = BitVec.ofInt 64 (-1)) = decide (y = -1) :=
    decide_eq_decide.mpr (enc_eq_iff (y := -1) hy (by unfold InRange; omega))
  rw [this, he]
  by_cases h : y = -1 <;> simp [h]

/-- The test for a zero divisor and the comparison with -1 that both operations start with. -/
theorem guard_sim {i : CInstr} {x y : Int} {k : Except TrapCode Next} {n : Nat} {s' : State}
    {l : List Byte} (H : Setup P o E) (h : Ready P o E f b cs s i) (h1 : Inv P o E f b cs s')
    (h10 : s'.regs .r10 = s.regs .r10) (hy : InRange y)
    (hrax : s'.regs .rax = enc (.int x)) (hrcx : s'.regs .rcx = enc (.int y))
    (hlow : s'.rip < 2 ^ 29 + 20)
    (hc : Here E s'.rip (bytes [72, 133, 201] ++ (bytes [15, 132] ++
      (rel32 n (addr P o (.trap cs.top.fn codeDivZero)) ++ (bytes [72, 131, 249, 255] ++ l)))))
    (hr : n = s'.rip + 9)
    (hk : y ≠ 0 → ∀ t : State, Inv P o E f b cs t → t.regs .r10 = s.regs .r10 →
      t.regs .rax = enc (.int x) → t.regs .rcx = enc (.int y) → t.rip = s'.rip + 13 →
      evalCond t.flags .ne = some (decide (y ≠ -1)) → Here E t.rip l →
      FollowsE P o E cs.steps cs.top.fn cs.top.pc t k) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s' (if y = 0 then .error .divisionByZero else k) := by
  have hlt := trap_lt H.base H.image H.taken.code h1.func codeDivZero
  refine follow1 (fun Q hq => x_test (.inl ⟨rfl, rfl⟩) hc hq) fun hc => ?_
  refine follow1 (fun Q hq => x_jcc (v := decide (y = 0)) (.inr (.inr (.inl ⟨rfl, rfl⟩))) hc hr
    (by show s'.rip + 3 < _; omega) (by omega)
    (by show evalCond (X64.flagsLogic (s'.regs .rcx &&& s'.regs .rcx)) .e = _
        rw [hrcx]; exact test_zero hy) hq) fun hc => ?_
  by_cases h0 : y = 0
  · simp only [h0, decide_true, if_true]
    refine Inv.trap (f := f) (b := b) H ?_ 1
      (fun e => h10.trans (h.noted e)) (.inr (.inl ⟨rfl, rfl⟩)) rfl <;>
      exact h1.keep rfl rfl rfl rfl rfl
  · simp only [h0, decide_false, if_false]
    refine follow1 (fun Q hq => x_cmp_rcx hc hq) fun hc => ?_
    refine hk h0 _ (h1.keep rfl rfl rfl rfl rfl) h10 hrax hrcx rfl ?_ hc
    show evalCond (X64.flagsSub (s'.regs .rcx) _) .ne = _
    rw [hrcx]; exact cmp_minus hy

theorem div_sim {d l r : Nat} (H : Setup P o E) (h : Ready P o E f b cs s (.arith .div d l r))
    (hd : f.regTypes[d]? = some .int)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int)
    (hc : At P o E s.rip (body P o cs.top.fn f (.arith .div d l r))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s
      (Ccam.exec P (limits o) f cs (.arith .div d l r)) := by
  have hn := h.next
  have hlow := h.low
  have hlt := trap_lt H.base H.image H.taken.code h.inv.func codeOverflow
  simp only [At, body, arith, division, jcc, place, List.cons_append, List.nil_append,
    List.append_assoc, if_neg Bool.false_ne_true] at hc
  refine ints_sim H h (by simp [reads]) (by simp [reads]) hl hr hc fun x y hx hy hc => ?_
  have e : (match Ccam.evalArith .div x y with
      | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z)) =
      (if y = 0 then .error .divisionByZero else match Ccam.checked (x.tdiv y) with
        | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z)) := by
    by_cases h0 : y = 0 <;> simp [Ccam.evalArith, h0]
  show FollowsE P o E _ _ _ _ (match Ccam.evalArith .div x y with
      | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z))
  rw [e]
  refine guard_sim H h (h.inv.keep rfl rfl rfl rfl rfl) rfl hy rfl rfl (by show s.rip + 8 + 8 < _; omega)
    hc rfl fun h0 t h1 h10 hrax hrcx ht hm hc => ?_
  have ht : t.rip = s.rip + 29 := ht
  -- after the guards
  have done : ∀ (u : State) (l : List Byte), Inv P o E f b cs u → u.regs .rax = enc (.int x) →
      u.regs .rcx = enc (.int y) → u.rip = s.rip + 50 → ¬ (x = -9223372036854775808 ∧ y = -1) →
      Here E u.rip (bytes [72, 153] ++ (bytes [72, 247, 249] ++ (slot false 0 (off P + d) ++ l))) →
      FollowsE P o E cs.steps cs.top.fn cs.top.pc u (match Ccam.checked (x.tdiv y) with
        | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z)) := by
    intro u l h1 hrax hrcx hu hnot hc
    have hq := tdiv_range hx h0 hnot
    simp only [Ccam.checked, hq, if_true]
    refine follow1 (fun Q hq' => x_div hx hy h0 hq hrax hrcx hc hq') fun hc => ?_
    refine finish_sim H h rfl (by simp [Ccam.succs]) (h1.keep rfl rfl rfl rfl rfl) hd (v := .int _) hq
      rfl hc ?_
    rw [← hn]
    show u.rip + 2 + 3 + 8 = s.rip + 63
    omega
  refine follow1 (fun Q hq => x_jne (.inr rfl) hc (by omega) hm hq) fun hc => ?_
  by_cases hy1 : y = -1
  · simp only [hy1, ne_eq, not_true_eq_false, decide_false, Bool.false_eq_true, if_false] at hc ⊢
    refine follow1 (fun Q hq => x_movabs (.inr rfl) hc hq) fun hc => ?_
    refine follow1 (fun Q hq => x_cmp (.inl ⟨rfl, rfl⟩) hc hq) fun hc => ?_
    refine follow1 (fun Q hq => x_jcc (v := decide (x = -9223372036854775808))
      (.inr (.inr (.inl ⟨rfl, rfl⟩))) hc (by show _ = t.rip + 2 + 10 + 3 + 6; rw [ht]; rfl)
      (by show t.rip + 2 + 10 + 3 < _; omega) (by omega)
      (by show evalCond (X64.flagsSub (t.regs .rax) (BitVec.ofInt 64 (-9223372036854775808))) .e = _
          rw [X64.cmp_eq, hrax, decide_eq_decide.mpr
            (enc_eq_iff (y := -9223372036854775808) hx (by unfold InRange; omega))]) hq) fun hc => ?_
    by_cases hx1 : x = -9223372036854775808
    · subst hx1 hy1
      simp only [decide_true, if_true]
      refine Inv.trap (f := f) (b := b) H ?_ 0
        (fun e => h10.trans (h.noted e)) (.inl ⟨rfl, rfl⟩) rfl <;>
      exact h1.keep rfl rfl rfl rfl rfl
    · simp only [hx1, decide_false, Bool.false_eq_true, if_false]
      subst hy1
      exact done _ _ (h1.keep rfl rfl rfl rfl rfl) hrax hrcx
        (by show t.rip + 2 + 10 + 3 + 6 = _; omega) (fun h => hx1 h.1) hc
  · simp only [ne_eq, hy1, not_false_eq_true, decide_true, if_true]
    refine done _ [] (h1.keep rfl rfl rfl rfl rfl) hrax hrcx (by show t.rip + 2 + 19 = _; omega)
      (fun h => hy1 h.2) ?_
    have := hc.drop.drop.drop.drop
    exact this

theorem rem_sim {d l r : Nat} (H : Setup P o E) (h : Ready P o E f b cs s (.arith .rem d l r))
    (hd : f.regTypes[d]? = some .int)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int)
    (hc : At P o E s.rip (body P o cs.top.fn f (.arith .rem d l r))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s
      (Ccam.exec P (limits o) f cs (.arith .rem d l r)) := by
  have hn := h.next
  have hlow := h.low
  simp only [At, body, arith, division, jcc, place, List.cons_append, List.nil_append,
    List.append_assoc, if_true] at hc
  refine ints_sim H h (by simp [reads]) (by simp [reads]) hl hr hc fun x y hx hy hc => ?_
  have e : (match Ccam.evalArith .rem x y with
      | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z)) =
      (if y = 0 then .error .divisionByZero else Ccam.writeNext f cs d (.int (x.tmod y))) := by
    by_cases h0 : y = 0 <;> simp [Ccam.evalArith, h0]
  show FollowsE P o E _ _ _ _ (match Ccam.evalArith .rem x y with
      | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z))
  rw [e]
  refine guard_sim H h (h.inv.keep rfl rfl rfl rfl rfl) rfl hy rfl rfl (by show s.rip + 8 + 8 < _; omega)
    hc rfl fun h0 t h1 h10 hrax hrcx ht hm hc => ?_
  have ht : t.rip = s.rip + 29 := ht
  have hr := tmod_range (x := x) hy h0
  refine follow1 (fun Q hq => x_jne (.inl rfl) hc (by omega) hm hq) fun hc => ?_
  by_cases hy1 : y = -1
  · simp only [hy1, ne_eq, not_true_eq_false, decide_false, Bool.false_eq_true, if_false] at hc ⊢
    refine follow' (fun Q hq => x_zero hc hq) fun _ hc => ?_
    have hc' := hc.drop.drop.drop.drop
    refine follow (fun Q => x_jmp8 hc (by show t.rip + 2 + 2 < _; omega)) ?_
    have h0' : x.tmod (-1) = 0 := by rw [Int.tmod_neg, Int.tmod_one]
    rw [h0']
    refine finish_sim H h rfl (by simp [Ccam.succs]) (h1.keep rfl rfl rfl rfl rfl) hd (v := .int 0)
      (by show InRange 0; unfold InRange; omega) rfl hc' ?_
    rw [← hn]
    show t.rip + 2 + 2 + 10 + 8 = s.rip + 51
    omega
  · simp only [ne_eq, hy1, not_false_eq_true, decide_true, if_true]
    have hc := hc.drop.drop
    refine follow1 (fun Q hq' => x_div hx hy h0 (tdiv_range hx h0 fun h => hy1 h.2) hrax hrcx hc hq')
      fun hc => ?_
    refine follow1 (fun Q hq => x_mov_rdx hc hq) fun hc => ?_
    refine finish_sim H h rfl (by simp [Ccam.succs]) (h1.keep rfl rfl rfl rfl rfl) hd (v := .int _) hr
      rfl hc ?_
    rw [← hn]
    show t.rip + 2 + 4 + 2 + 3 + 3 + 8 = s.rip + 51
    omega

end CapstanVerification.Compiler.Direct
