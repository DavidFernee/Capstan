import CapstanVerification.Compiler.Calls

/-!
**The compiler is correct.** For every valid CCAM v0.1 program and every step and depth limit, the
x86-64 code of `compile` stops exactly as CCAM says: at the end with CCAM's result in `rax`, or at
the exit stub of CCAM's trap.

`compile_correct` is the forward direction. `compile_refines` is the one to read for safety: *every*
way the machine code can stop is CCAM's one outcome. The machine never faults, so it never touches
memory outside its stack, never uses an undefined flag, never divides by zero and never jumps
outside its code.

What the theorem is about, and what it is not, is in `docs/architecture/LEAN-COMPILER-PROOF.md`.
-/

namespace CapstanVerification.Compiler

open X64 (Reg Operand Alu Cond Stop Word Glob Env State Flags upd okAddr slotAddr evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

variable {P : Program} {lim : Limits} {E : Env} {frame : Nat} {f : Func} {b : Nat}
  {cs : Ccam.State} {s : State}

/-- `add_i`, `sub_i` and `mul_i`. -/
theorem checked_sim (H : Fits P lim E frame) {op : Ccam.ArithOp} {d l r : Nat}
    (hop : op = .add ∨ op = .sub ∨ op = .mul)
    (h : Inv P lim E frame f b cs s) (hd : f.regTypes[d]? = some .int)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int)
    (hc : At E.code s.pc (check f.regTypes.length l ++ check f.regTypes.length r ++
        ([.mov rax (valSlot l), .alu (aluOf op) rax (valSlot r), .jcc .o pcOverflow] ++
          finish f.regTypes.length d)))
    (hreach : Reach f (cs.top.pc + 1)) (hpc : s.pc + 9 = instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s (Ccam.exec P lim f cs (.arith op d l r)) := by
  refine ints_sim H h hl hr hc fun x y fl hx hy hxr hyr => ?_
  rcases hop with rfl | rfl | rfl
  · obtain ⟨_, h1, h2⟩ := eval_add hxr hyr
    exact alu_sim H (h.regs _ _ rfl rfl) hd hl hr hx hy h1 h2 hc.right hreach hpc
  · obtain ⟨_, h1, h2⟩ := eval_sub hxr hyr
    exact alu_sim H (h.regs _ _ rfl rfl) hd hl hr hx hy h1 h2 hc.right hreach hpc
  · obtain ⟨_, h1, h2⟩ := eval_mul hxr hyr
    exact alu_sim H (h.regs _ _ rfl rfl) hd hl hr hx hy h1 h2 hc.right hreach hpc

/-- Every instruction, after its step charge. -/
theorem exec_sim (H : Fits P lim E frame) (hP : Valid P) {i : CInstr} {here : Nat}
    (h : Inv P lim E frame f b cs s) (hi : f.code[cs.top.pc]? = some i) (hr : Reach f cs.top.pc)
    (hhere : here = instrPos P cs.top.fn f cs.top.pc) (hs : s.pc = here + 5)
    (hc : At E.code s.pc (body f.regTypes.length here (instrPos P cs.top.fn f) (funcPos P) i)) :
    FollowsE P lim E frame s (Ccam.exec P lim f cs i) := by
  have hok := (hP.funcs f (List.mem_of_getElem? h.func)).instrs _ _ hi
  have hsucc := instrPos_succ (P := P) (k := cs.top.fn) hi
  rw [← hhere] at hsucc
  have hnext : ∀ {pc'}, pc' ∈ Ccam.succs cs.top.pc i → Reach f pc' := fun hm => .next hr hi hm
  cases i with
  | constI d x =>
      have hsucc : _ = here + 8 := hsucc
      exact const_sim h hok.1 (v := .int x) hok.2 hc (hnext (by simp [Ccam.succs])) (by omega)
  | constB d x =>
      have hsucc : _ = here + 8 := hsucc
      exact const_sim h hok (v := .bool x) trivial hc (hnext (by simp [Ccam.succs])) (by omega)
  | move d r =>
      have hsucc : _ = here + 10 := hsucc
      obtain ⟨t, h1, h2⟩ := hok
      exact move_sim H h h1 h2 hc (hnext (by simp [Ccam.succs])) (by omega)
  | arith op d l r =>
      obtain ⟨h1, h2, h3⟩ := hok
      have hn := hnext (pc' := cs.top.pc + 1) (by simp [Ccam.succs])
      cases op with
      | add =>
          have hsucc : _ = here + 14 := hsucc
          exact checked_sim H (.inl rfl) h h1 h2 h3 hc hn (by omega)
      | sub =>
          have hsucc : _ = here + 14 := hsucc
          exact checked_sim H (.inr (.inl rfl)) h h1 h2 h3 hc hn (by omega)
      | mul =>
          have hsucc : _ = here + 14 := hsucc
          exact checked_sim H (.inr (.inr rfl)) h h1 h2 h3 hc hn (by omega)
      | div =>
          have hsucc : _ = here + 22 := hsucc
          exact div_sim H h h1 h2 h3 hs hc hn (by omega)
      | rem =>
          have hsucc : _ = here + 26 := hsucc
          exact rem_sim H h h1 h2 h3 hs hc hn (by omega)
  | cmp op d l r =>
      have hsucc : _ = here + 15 := hsucc
      obtain ⟨h1, h2, h3⟩ := hok
      exact cmp_sim H h h1 h2 h3 hc (hnext (by simp [Ccam.succs])) (by omega)
  | notB d r =>
      have hsucc : _ = here + 12 := hsucc
      exact notB_sim H h hok.1 hok.2 hc (hnext (by simp [Ccam.succs])) (by omega)
  | jump t =>
      refine follow (fun Q => x_jmp hc.head) ?_
      exact goto_rel (h.regs _ _ rfl rfl) (hnext (by simp [Ccam.succs])) rfl
  | branch c t e =>
      exact branch_sim H h hok.1 hc (hnext (by simp [Ccam.succs])) (hnext (by simp [Ccam.succs]))
  | call dst callee args =>
      obtain ⟨g, hg, hdst, hargs⟩ := hok
      refine call_sim H hP h hg hdst hargs hc (hnext (by simp [Ccam.succs])) ?_
      rw [hsucc]
      simp only [instrLen, instrCode, body, charge, List.length_append, loadArgs_length,
        List.length_cons, List.length_nil]
      omega
  | ret r =>
      obtain ⟨t, h1, h2⟩ := hok
      refine check_sim H h h2 hc fun v fl hv hvo => ?_
      have hc := hc.right
      refine follow (fun Q => x_load (h.regs _ _ rfl rfl) hv (lt_of_get h2) hc.head) ?_
      exact return_sim H (h.regs _ _ rfl rfl) ⟨t, h1, hvo, rfl⟩ hc.tail
  | retVoid =>
      refine follow (fun Q => x_alu_r (op := .xor) hc.head rfl rfl) ?_
      exact return_sim H (h.regs _ _ rfl rfl) (v := none) (by exact ⟨hok, BitVec.xor_self⟩) hc.tail
  | trap reason =>
      intro fn pc
      exact x_jmp hc.head (trap_at H rfl rfl fn pc)

/-- One CCAM transition, from any related pair of states. -/
theorem step_sim (H : Fits P lim E frame) (hP : Valid P) (h : Rel P lim E frame cs s) :
    Follows P lim E frame s (Ccam.step P lim cs) := by
  obtain ⟨f, b, h, hr, hpc⟩ := h
  have hlt := (hP.funcs f (List.mem_of_getElem? h.func)).flow _ hr
  have hi : f.code[cs.top.pc]? = some f.code[cs.top.pc] := List.getElem?_eq_getElem hlt
  have hc := at_instr h.func hi
  rw [← H.code, ← hpc] at hc
  have hu := h.used
  have hm := H.steps
  have hcmp : evalCond (X64.flagsSub (s.glob .steps) (s.glob .maxSteps)) .ae =
      some (decide (lim.maxSteps ≤ cs.steps)) := by
    rw [h.gSteps, h.gMaxSteps]; exact depth_cmp (by omega) hm
  have charge : ∀ Q, Reaches E { s with
      regs := upd s.regs .rax (s.glob .steps)
      flags := X64.flagsSub (s.glob .steps) (s.glob .maxSteps)
      pc := if decide (lim.maxSteps ≤ cs.steps) then pcStepLimit else s.pc + 1 + 1 + 1 } Q →
      Reaches E s Q := fun Q hq =>
    x_mov_rg (hc 0 _ rfl) (x_alu_f (hc 1 _ rfl) rfl rfl rfl (x_jcc (hc 2 _ rfl) hcmp hq))
  unfold Ccam.step
  by_cases hs : cs.steps < lim.maxSteps
  case neg =>
    have : lim.maxSteps ≤ cs.steps := by omega
    simp only [hs, if_false]
    simp only [this, decide_true, if_true] at charge
    exact charge _ (trap_at H rfl rfl _ _)
  have hn : ¬ lim.maxSteps ≤ cs.steps := by omega
  simp only [hn, decide_false] at charge
  simp only [hs, if_true, h.func, hi]
  have hinv : Inv P lim E frame f b { cs with steps := cs.steps + 1 } { s with
      regs := upd (upd s.regs .rax (s.glob .steps)) .rax (s.glob .steps + 1)
      glob := upd s.glob .steps (s.glob .steps + 1)
      flags := X64.flagsAdd (s.glob .steps) 1, pc := s.pc + 1 + 1 + 1 + 1 + 1 } := by
    refine ⟨h.func, ⟨h.top.room, h.top.bp, h.top.sp, h.top.rel⟩, h.wt, h.stk, h.live, h.floor, hs, ?_,
      h.gMaxSteps, h.gDepth, h.gMaxDepth⟩
    simp only [upd, if_true, h.gSteps]
    exact ofNat_add_ofNat _ 1
  have := exec_sim H hP hinv hi hr rfl (by rw [← hpc]) (by rw [← hpc]; exact hc.right)
  have lift : ∀ Q, Reaches E { s with
      regs := upd (upd s.regs .rax (s.glob .steps)) .rax (s.glob .steps + 1)
      glob := upd s.glob .steps (s.glob .steps + 1)
      flags := X64.flagsAdd (s.glob .steps) 1, pc := s.pc + 1 + 1 + 1 + 1 + 1 } Q →
      Reaches E s Q := fun Q hq =>
    charge Q (x_alu_r (op := .add) (hc 3 _ rfl) rfl rfl (x_mov_gr (hc 4 _ rfl) hq))
  revert this
  cases Ccam.exec P lim f { cs with steps := cs.steps + 1 } f.code[cs.top.pc] with
  | error t => intro this; exact lift _ (this _ _)
  | ok n => intro this; cases n <;> exact lift _ this

theorem run_sim (H : Fits P lim E frame) (hP : Valid P) {o : Outcome} :
    ∀ {n : Nat} {cs : Ccam.State} {s : State}, Rel P lim E frame cs s →
      Ccam.run P lim n cs = some o → Reaches E s (StopsWith E o) := by
  intro n
  induction n with
  | zero => intro cs s _ h; simp [Ccam.run] at h
  | succ n ih =>
      intro cs s hr h
      have hs := step_sim H hP hr
      unfold Ccam.run at h
      cases hstep : Ccam.step P lim cs with
      | done o' =>
          rw [hstep] at h hs
          simp only [Option.some.injEq] at h
          subst h; exact hs
      | cont cs' =>
          rw [hstep] at h hs
          exact Reaches.bind hs fun t ht => ih ht h

/-- What `_start` sets up before its `call`: an empty stack, the counters and the limits. Every
other register and every word of memory may hold anything. -/
structure Start (lim : Limits) (E : Env) (s : State) : Prop where
  pc : s.pc = 0
  sp : s.regs .rsp = BitVec.ofNat 64 E.hi
  steps : s.glob .steps = 0
  maxSteps : s.glob .maxSteps = BitVec.ofNat 64 lim.maxSteps
  depth : s.glob .depth = 1
  maxDepth : s.glob .maxDepth = BitVec.ofNat 64 lim.maxDepth

/-- The entry call reaches the entry function's first instruction, related to CCAM's initial state. -/
theorem start_rel (H : Fits P lim E frame) (hP : Valid P) (hs : Start lim E s) :
    Reaches E s (Rel P lim E frame (Ccam.init P)) := by
  obtain ⟨f, hf, hp0, hret⟩ := hP.entry
  have hfm : f ∈ P.funcs := List.mem_of_getElem? hf
  have hfr := H.frames f hfm
  have hD := H.depth
  have hst := H.stack
  have hsm := H.small
  have hal := H.align
  have hmul : lim.maxDepth * frame = (lim.maxDepth - 1) * frame + frame := by
    rw [← Nat.succ_mul]; congr 1; omega
  have hhi : 16 ≤ E.hi := by omega
  have hfloor : Floor E lim frame 1 f.regTypes.length (E.hi - 16) := by unfold Floor; omega
  have hfl := hfloor
  unfold Floor at hfl
  generalize hb : E.hi - 16 = b at *
  have hroom : Room E b f.regTypes.length := ⟨by omega, by omega, hsm, by omega⟩
  have hsp8 : s.regs .rsp - 8 = BitVec.ofNat 64 (b + 8) := by
    rw [hs.sp, show (8 : Word) = BitVec.ofNat 64 8 from rfl, ofNat_sub_ofNat hsm (by omega)]
    congr 1; omega
  have hc0 : E.code[s.pc]? = some (.call (funcPos P P.entry)) := by
    rw [H.code, hs.pc]; exact at_start P 0 _ rfl
  refine x_call (a := b + 8) hc0 ?_ ?_ ?_
  · rw [hsp8]; exact toNat_small (by omega)
  · simp only [okAddr, decide_eq_true_eq]; omega
  refine Reaches.bind (enter (b := b) (g := f) (vs := []) (bp := (s.regs .rbp).toNat) hroom
    (by omega) (by simp [hp0]) (by rw [H.code]; exact at_prologue hf) hsp8
    (by show s.regs .rbp = _; simp) (by intro j v hj; simp at hj)) fun t ⟨t1, t2, _, t4, t5⟩ => .here ?_
  refine ⟨f, b, ⟨hf, ?_, ?_, ⟨by omega, ?_, hret⟩, hD.1, hfloor, Nat.zero_le _, ?_, ?_, ?_, ?_⟩,
    .entry, ?_⟩
  · exact t5
  · intro r v hv; simp [Ccam.init] at hv
  · rw [t4 _ (Nat.le_refl _)]; simp [upd, hs.pc]
  · rw [t2]; exact hs.steps
  · rw [t2]; exact hs.maxSteps
  · rw [t2]; exact hs.depth
  · rw [t2]; exact hs.maxDepth
  · rw [t1]; exact (instrPos_zero P P.entry f).symm

/-- **Compiler correctness.** If CCAM runs `P` to outcome `o`, the machine code stops, and shows
`o`. -/
theorem compile_correct (H : Fits P lim E frame) (hP : Valid P) (hs : Start lim E s) {o : Outcome}
    (ho : Ccam.Runs P lim o) : ∃ n k w, X64.run E n s = some (.stop k w) ∧ Shows o k w := by
  obtain ⟨m, hm⟩ := ho
  obtain ⟨t, ht, k, w, hstop, hshow⟩ := (start_rel H hP hs).bind fun t ht => run_sim H hP ht hm
  obtain ⟨n, hn⟩ := ht.run (n := 1) (r := .stop k w) (by simp [X64.run, hstop])
  exact ⟨n, k, w, hn, hshow⟩

/-- The machine code always stops. -/
theorem compile_terminates (H : Fits P lim E frame) (hP : Valid P) (hs : Start lim E s) :
    ∃ n k w, X64.run E n s = some (.stop k w) := by
  obtain ⟨o, ho⟩ := Ccam.runs_total P lim
  obtain ⟨n, k, w, h, _⟩ := compile_correct H hP hs ho
  exact ⟨n, k, w, h⟩

/-- **Refinement.** However the machine code ends, it is CCAM's outcome. In particular it never
faults. -/
theorem compile_refines (H : Fits P lim E frame) (hP : Valid P) (hs : Start lim E s) {n : Nat}
    {r : X64.Result} (hr : X64.run E n s = some r) :
    ∃ o k w, r = .stop k w ∧ Ccam.Runs P lim o ∧ Shows o k w := by
  obtain ⟨o, ho⟩ := Ccam.runs_total P lim
  obtain ⟨m, k, w, h, hshow⟩ := compile_correct H hP hs ho
  refine ⟨o, k, w, ?_, ho, hshow⟩
  have a := X64.run_mono h n
  have b := X64.run_mono hr m
  rw [Nat.add_comm] at b
  rw [a] at b
  exact (Option.some.inj b).symm

/-- The machine code of a valid program never faults. -/
theorem compile_never_faults (H : Fits P lim E frame) (hP : Valid P) (hs : Start lim E s) (n : Nat) :
    X64.run E n s ≠ some .fault := by
  intro h
  obtain ⟨o, k, w, h, _⟩ := compile_refines H hP hs h
  cases h

end CapstanVerification.Compiler
