import CapstanVerification.Compiler.Simple

/-!
`div_i` and `rem_i`: the emitter's guards keep `idiv` away from a zero divisor and from
`MIN / -1`, where the processor would raise `#DE`.
-/

namespace CapstanVerification.Compiler

open X64 (Reg Operand Alu Cond Stop Word Glob Env State Flags upd okAddr slotAddr evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

variable {P : Program} {lim : Limits} {E : Env} {frame : Nat} {f : Func} {b : Nat}
  {cs : Ccam.State} {s : State}

theorem tdiv_range {x y : Int} (hx : InRange x) (hy : y ≠ 0)
    (h : ¬ (x = -9223372036854775808 ∧ y = -1)) : InRange (x.tdiv y) := by
  have hq : (x.tdiv y).natAbs = x.natAbs / y.natAbs := Int.natAbs_tdiv ..
  unfold InRange at *
  by_cases h1 : y = 1
  · subst h1; rw [Int.tdiv_one]; exact hx
  · by_cases h2 : y = -1
    · subst h2
      have : x.tdiv (-1) = -x := by rw [Int.tdiv_neg, Int.tdiv_one]
      omega
    · have : x.natAbs / y.natAbs ≤ x.natAbs / 2 := Nat.div_le_div_left (by omega) (by omega)
      omega

theorem tmod_range {x y : Int} (hy : InRange y) (h0 : y ≠ 0) : InRange (x.tmod y) := by
  have hr : (x.tmod y).natAbs = x.natAbs % y.natAbs := Int.natAbs_tmod ..
  have : x.natAbs % y.natAbs < y.natAbs := Nat.mod_lt _ (by omega)
  unfold InRange at *
  omega

theorem enc_eq_iff {x y : Int} (hx : InRange x) (hy : InRange y) :
    enc (.int x) = BitVec.ofInt 64 y ↔ x = y := by
  show BitVec.ofInt 64 x = BitVec.ofInt 64 y ↔ x = y
  rw [← BitVec.toInt_inj, X64.toInt_ofInt hx.1 hx.2, X64.toInt_ofInt hy.1 hy.2]

/-- `cqo; idivq %rcx` -/
theorem x_div {x y : Int} {Q : State → Prop} (hx : InRange x) (hyr : InRange y) (hy : y ≠ 0)
    (hq : InRange (x.tdiv y)) (hrax : s.regs .rax = enc (.int x)) (hrcx : s.regs .rcx = enc (.int y))
    (hc : E.code[s.pc]? = some .cqo) (hc' : E.code[s.pc + 1]? = some (.idiv .rcx))
    (h : ∀ regs : Reg → Word, (regs .rax = enc (.int (x.tdiv y)) ∧ regs .rdx = enc (.int (x.tmod y)) ∧
      regs .rbp = s.regs .rbp ∧ regs .rsp = s.regs .rsp) →
      Reaches E { s with regs := regs, flags := X64.undef, pc := s.pc + 1 + 1 } Q) :
    Reaches E s Q := by
  refine x_cqo hc ?_
  refine .step ?_ (h (upd (upd (upd s.regs .rdx
    (if (s.regs .rax).toInt < 0 then BitVec.allOnes 64 else 0)) .rax (enc (.int (x.tdiv y)))) .rdx
    (enc (.int (x.tmod y)))) ⟨rfl, rfl, rfl, rfl⟩)
  have hd := X64.cqo_dividend (s.regs .rax)
  have h1 : (s.regs .rax).toInt = x := by rw [hrax]; exact enc_int_toInt hx
  have h2 : (s.regs .rcx).toInt = y := by rw [hrcx]; exact enc_int_toInt hyr
  rw [h1] at hd
  have hrange : y ≠ 0 ∧ -(2 ^ 63) ≤ x.tdiv y ∧ x.tdiv y < 2 ^ 63 := by
    unfold InRange at hq; omega
  simp only [X64.step, hc', X64.exec, X64.next]
  simp only [show ∀ w, upd s.regs .rdx w .rdx = w from fun _ => rfl,
    show ∀ w, upd s.regs .rdx w .rax = s.regs .rax from fun _ => rfl,
    show ∀ w, upd s.regs .rdx w .rcx = s.regs .rcx from fun _ => rfl, h1, h2, hd]
  rw [if_pos hrange]
  rfl

/-- Both writes of a result, in any code order that ends at `pc'`. -/
theorem Inv.set (h : Inv P lim E frame f b cs s) {d : Nat} {t : Ty} {v : Val}
    (hd : f.regTypes[d]? = some t) (hok : ValOk v t) {regs : Reg → Word} (fl : Flags) (pc pc' : Nat)
    (hbp : regs .rbp = s.regs .rbp) (hsp : regs .rsp = s.regs .rsp) :
    Inv P lim E frame f b
      { cs with top := { cs.top with pc := pc, regs := Ccam.setReg cs.top.regs d v } }
      { s with
        regs := regs
        mem := upd (upd s.mem (b - valDisp d) (enc v)) (b - flagDisp f.regTypes.length d) 1#64
        flags := fl, pc := pc' } := by
  have hlo := h.top.room.lo
  have hdn := lt_of_get hd
  refine ⟨h.func, ⟨h.top.room, hbp.trans h.top.bp, hsp.trans h.top.sp, h.top.rel.set (by omega) hdn v⟩,
    h.wt.set hd hok, h.stk.same ?_, h.live, h.floor, h.used, h.gSteps, h.gMaxSteps, h.gDepth, h.gMaxDepth⟩
  intro a ha
  have h1 : a ≠ b - flagDisp f.regTypes.length d := by unfold flagDisp; omega
  have h2 : a ≠ b - valDisp d := by unfold valDisp; omega
  simp [upd, h1, h2]

/-- The guards: a zero divisor stops, `MIN` and `-1` go to `special`, everything else to `safe`. -/
theorem guard_sim (H : Fits P lim E frame) {special safe : Nat} {x y : Int}
    {k : Except TrapCode Next}
    (hx : InRange x) (hy : InRange y)
    (hrax : s.regs .rax = enc (.int x)) (hrcx : s.regs .rcx = enc (.int y))
    (hc : At E.code s.pc (divGuard special safe)) (hsafe : safe = s.pc + 7)
    (hspecial : x = -9223372036854775808 → y = -1 → ∀ regs fl, regs .rbp = s.regs .rbp →
      regs .rsp = s.regs .rsp →
      FollowsE P lim E frame { s with regs := regs, flags := fl, pc := special } k)
    (hk : y ≠ 0 → ¬ (x = -9223372036854775808 ∧ y = -1) → ∀ regs fl, regs .rbp = s.regs .rbp →
      regs .rsp = s.regs .rsp → regs .rax = enc (.int x) → regs .rcx = enc (.int y) →
      FollowsE P lim E frame { s with regs := regs, flags := fl, pc := safe } k) :
    FollowsE P lim E frame s (if y = 0 then .error .divisionByZero else k) := by
  refine follow (fun Q => x_alu_f (hc 0 _ rfl) rfl rfl rfl) ?_
  have hz : evalCond (X64.flagsLogic (s.regs .rcx &&& s.regs .rcx)) .e = some (decide (y = 0)) := by
    simp only [evalCond, X64.flagsLogic, BitVec.and_self, hrcx, Option.some.injEq, decide_eq_decide]
    exact enc_eq_iff (y := 0) hy (by unfold InRange; omega)
  refine follow (fun Q => x_jcc (hc 1 _ rfl) hz) ?_
  by_cases h0 : y = 0
  · simp only [h0, if_true, decide_true]
    exact trap_at H rfl rfl
  simp only [h0, if_false, decide_false]
  refine follow (fun Q => x_alu_f (hc 2 _ rfl) rfl rfl rfl) ?_
  have hm : evalCond (X64.flagsSub (s.regs .rcx) (BitVec.ofInt 64 (-1))) .ne =
      some (decide (y ≠ -1)) := by
    have := X64.cmp_eq (s.regs .rcx) (BitVec.ofInt 64 (-1))
    simp only [evalCond] at this ⊢
    have he : decide (enc (.int y) = BitVec.ofInt 64 (-1)) = decide (y = -1) :=
      decide_eq_decide.mpr (enc_eq_iff (y := -1) hy (by unfold InRange; omega))
    rw [this, hrcx, he]
    by_cases h : y = -1 <;> simp [h]
  refine follow (fun Q => x_jcc (hc 3 _ rfl) hm) ?_
  by_cases h1 : y = -1
  · simp only [h1, ne_eq, not_true_eq_false, decide_false]
    refine follow (fun Q => x_mov_ri (hc 4 _ rfl)) ?_
    refine follow (fun Q => x_alu_f (hc 5 _ rfl) rfl rfl rfl) ?_
    have hm : evalCond (X64.flagsSub (s.regs .rax) (BitVec.ofInt 64 (-9223372036854775808))) .e =
        some (decide (x = -9223372036854775808)) := by
      rw [X64.cmp_eq, hrax, decide_eq_decide.mpr
        (enc_eq_iff (y := -9223372036854775808) hx (by unfold InRange; omega))]
    refine follow (fun Q => x_jcc (hc 6 _ rfl) hm) ?_
    by_cases h2 : x = -9223372036854775808
    · simp only [h2, decide_true, if_true]
      exact hspecial h2 h1 _ _ rfl rfl
    · simp only [h2, decide_false]
      have := hk h0 (fun h => h2 h.1) (upd s.regs .rdx (BitVec.ofInt 64 (-9223372036854775808)))
        (X64.flagsSub (s.regs .rax) (BitVec.ofInt 64 (-9223372036854775808))) rfl rfl hrax hrcx
      rw [hsafe] at this
      exact this
  · simp only [ne_eq, h1, not_false_eq_true, decide_true, if_true]
    exact hk h0 (fun h => h1 h.2) _ _ rfl rfl hrax hrcx

theorem div_sim (H : Fits P lim E frame) {here d l r : Nat}
    (h : Inv P lim E frame f b cs s) (hd : f.regTypes[d]? = some .int)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int) (hs : s.pc = here + 5)
    (hc : At E.code s.pc (body f.regTypes.length here id id (.arith .div d l r)))
    (hreach : Reach f (cs.top.pc + 1)) (hpc : s.pc + 17 = instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s (Ccam.exec P lim f cs (.arith .div d l r)) := by
  have hc' : At E.code s.pc (check f.regTypes.length l ++ check f.regTypes.length r ++
      ([.mov rax (valSlot l), .mov (.reg .rcx) (valSlot r)] ++
        (divGuard pcOverflow (here + 18) ++ ([.cqo, .idiv .rcx] ++ finish f.regTypes.length d)))) := hc
  refine ints_sim H h hl hr hc' fun x y fl hx hy hxr hyr => ?_
  have hc := hc'.right
  refine follow (fun Q => x_load (h.regs _ _ rfl rfl) hx (lt_of_get hl) hc.head) ?_
  refine follow (fun Q => x_load (h.regs _ _ rfl rfl) hy (lt_of_get hr) hc.tail.head) ?_
  have hp : here + 18 = s.pc + 1 + 1 + 1 + 1 + 1 + 1 + 7 := by omega
  have := guard_sim (special := pcOverflow) (safe := here + 18)
    (k := match Ccam.checked (x.tdiv y) with
      | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z)) (s := { s with
      regs := upd (upd s.regs .rax (enc (.int x))) .rcx (enc (.int y)), flags := fl
      pc := s.pc + 1 + 1 + 1 + 1 + 1 + 1 }) H hxr hyr rfl rfl hc.right.left hp ?_ ?_
  · have e : (match Ccam.evalArith .div x y with
        | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z)) =
        (if y = 0 then .error .divisionByZero else match Ccam.checked (x.tdiv y) with
          | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z)) := by
      by_cases h0 : y = 0 <;> simp [Ccam.evalArith, h0]
    show FollowsE P lim E frame _ (match Ccam.evalArith .div x y with
        | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z))
    rw [e]
    exact this
  · intro hxm hym regs fl' _ _
    subst hxm hym
    exact trap_at H rfl rfl
  · intro h0 hnot regs fl' hbp hsp hrax hrcx
    have hq := tdiv_range hxr h0 hnot
    have hcs := hc.right.right
    rw [hp]
    simp only [Ccam.checked, hq, if_true]
    refine follow_all (fun Q => x_div hxr hyr h0 hq hrax hrcx (hcs 0 _ rfl) (hcs 1 _ rfl))
      fun regs ⟨hra, _, hbp', hsp'⟩ => ?_
    exact finish_sim (h.regs _ _ (hbp'.trans hbp) (hsp'.trans hsp)) hd hq hra hcs.right hreach hpc

theorem rem_sim (H : Fits P lim E frame) {here d l r : Nat}
    (h : Inv P lim E frame f b cs s) (hd : f.regTypes[d]? = some .int)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int) (hs : s.pc = here + 5)
    (hc : At E.code s.pc (body f.regTypes.length here id id (.arith .rem d l r)))
    (hreach : Reach f (cs.top.pc + 1)) (hpc : s.pc + 21 = instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s (Ccam.exec P lim f cs (.arith .rem d l r)) := by
  have hc' : At E.code s.pc (check f.regTypes.length l ++ check f.regTypes.length r ++
      ([.mov rax (valSlot l), .mov (.reg .rcx) (valSlot r)] ++
        (divGuard (here + 23) (here + 18) ++
          [.cqo, .idiv .rcx, .mov rax (.reg .rdx), .mov (valSlot d) rax, .jmp (here + 25),
           .alu .xor rax rax, .mov (valSlot d) rax, .mov (flagSlot f.regTypes.length d) (.imm 1)]))) :=
    hc
  refine ints_sim H h hl hr hc' fun x y fl hx hy hxr hyr => ?_
  have hc := hc'.right
  have hcs := hc.right.right
  have hdn := lt_of_get hd
  have hroom := h.top.room
  refine follow (fun Q => x_load (h.regs _ _ rfl rfl) hx (lt_of_get hl) hc.head) ?_
  refine follow (fun Q => x_load (h.regs _ _ rfl rfl) hy (lt_of_get hr) hc.tail.head) ?_
  have hp : here + 18 = s.pc + 1 + 1 + 1 + 1 + 1 + 1 + 7 := by omega
  have hp' : here + 23 = s.pc + 1 + 1 + 1 + 1 + 1 + 1 + 7 + 5 := by omega
  have hp'' : here + 25 = s.pc + 1 + 1 + 1 + 1 + 1 + 1 + 7 + 7 := by omega
  have := guard_sim (special := here + 23) (safe := here + 18)
    (k := Ccam.writeNext f cs d (.int (x.tmod y))) (s := { s with
      regs := upd (upd s.regs .rax (enc (.int x))) .rcx (enc (.int y)), flags := fl
      pc := s.pc + 1 + 1 + 1 + 1 + 1 + 1 }) H hxr hyr rfl rfl hc.right.left hp ?_ ?_
  · have e : (match Ccam.evalArith .rem x y with
        | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z)) =
        (if y = 0 then .error .divisionByZero else Ccam.writeNext f cs d (.int (x.tmod y))) := by
      by_cases h0 : y = 0 <;> simp [Ccam.evalArith, h0]
    show FollowsE P lim E frame _ (match Ccam.evalArith .rem x y with
        | .error e => Except.error e | .ok z => Ccam.writeNext f cs d (.int z))
    rw [e]
    exact this
  · intro hxm hym regs fl' hbp hsp
    rw [hp']
    refine follow (fun Q => x_alu_r (hcs 5 _ rfl) rfl rfl) ?_
    refine finish_sim (h.regs _ _ hbp hsp) hd (tmod_range hyr (by omega)) ?_ (hcs.tail.tail.tail.tail.tail.tail)
      hreach hpc
    subst hxm hym
    exact BitVec.xor_self
  · intro h0 hnot regs fl' hbp hsp hrax hrcx
    have hq := tdiv_range hxr h0 hnot
    have hm : InRange (x.tmod y) := tmod_range hyr h0
    rw [hp]
    refine follow_all (fun Q => x_div hxr hyr h0 hq hrax hrcx (hcs 0 _ rfl) (hcs 1 _ rfl))
      fun regs' ⟨_, hrd, hbp', hsp'⟩ => ?_
    have hbp'' : regs' .rbp = BitVec.ofNat 64 b := (hbp'.trans hbp).trans h.top.bp
    refine follow (fun Q => x_mov_rr (hcs 2 _ rfl)) ?_
    refine follow (fun Q => x_mov_sr (hcs 3 _ rfl) (hroom.valAddr hbp'' hdn) (hroom.val hdn)) ?_
    refine follow (fun Q => x_jmp (hcs 4 _ rfl)) ?_
    rw [hp'']
    refine follow (fun Q => x_mov_si (hcs 7 _ rfl) (hroom.flagAddr hbp'' hdn) (hroom.flag hdn)) ?_
    unfold Ccam.writeNext
    rw [writeReg_ok (v := .int (x.tmod y)) hd hm]
    refine .here ⟨f, b, ?_, hreach, hpc⟩
    have := h.set hd (v := .int (x.tmod y)) hm (regs := upd regs' .rax (regs' .rdx)) X64.undef
      (cs.top.pc + 1) (s.pc + 1 + 1 + 1 + 1 + 1 + 1 + 7 + 7 + 1) (hbp'.trans hbp) (hsp'.trans hsp)
    rw [← hrd] at this
    exact this

end CapstanVerification.Compiler
