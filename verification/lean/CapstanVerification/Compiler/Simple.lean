import CapstanVerification.Compiler.Relation

/-!
Every instruction except `call` and the returns: its code does what CCAM's transition does.
-/

namespace CapstanVerification.Compiler

open X64 (Reg Operand Alu Cond Stop Word Glob Env State Flags upd okAddr slotAddr evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

variable {P : Program} {lim : Limits} {E : Env} {frame : Nat} {f : Func} {b : Nat}
  {cs : Ccam.State} {s : State}

/-- The relation survives any change to registers other than `rbp` and `rsp`, flags and `pc`. -/
theorem Inv.regs (h : Inv P lim E frame f b cs s) {regs : Reg → Word} (fl : Flags) (pc : Nat)
    (hbp : regs .rbp = s.regs .rbp) (hsp : regs .rsp = s.regs .rsp) :
    Inv P lim E frame f b cs { s with regs := regs, flags := fl, pc := pc } :=
  ⟨h.func, ⟨h.top.room, hbp.trans h.top.bp, hsp.trans h.top.sp, h.top.rel⟩, h.wt, h.stk, h.live,
    h.floor, h.used, h.gSteps, h.gMaxSteps, h.gDepth, h.gMaxDepth⟩

/-- Stopping at the stub of a trap. -/
theorem trap_at (H : Fits P lim E frame) {t : TrapCode} {k : Stop} {s : State}
    (hk : (startCode (funcPos P P.entry))[s.pc]? = some (.stop k)) (ht : stopOf t = some k) :
    ∀ fn pc, Reaches E s (StopsWith E (.trap t fn pc)) :=
  fun _ _ => .here (stub H.code hk ht)

/-- `finish` ends an instruction that writes a register. -/
theorem finish_sim {d : Nat} {t : Ty} {v : Val} (h : Inv P lim E frame f b cs s)
    (hd : f.regTypes[d]? = some t) (hok : ValOk v t) (hv : s.regs .rax = enc v)
    (hc : At E.code s.pc (finish f.regTypes.length d)) (hr : Reach f (cs.top.pc + 1))
    (hpc : s.pc + 2 = instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s (Ccam.writeNext f cs d v) := by
  unfold Ccam.writeNext
  rw [writeReg_ok hd hok]
  refine x_finish h.top (lt_of_get hd) hv hc fun m ht hm => .here ⟨f, b, ?_, hr, hpc⟩
  exact ⟨h.func, ht, h.wt.set hd hok, h.stk.same hm, h.live, h.floor, h.used, h.gSteps, h.gMaxSteps,
    h.gDepth, h.gMaxDepth⟩

/-- An initialised-flag check, either way. -/
theorem check_sim (H : Fits P lim E frame) {r : Nat} {t : Ty} {l : List XInstr}
    {k : Val → Except TrapCode Next}
    (h : Inv P lim E frame f b cs s) (hr : f.regTypes[r]? = some t)
    (hc : At E.code s.pc (check f.regTypes.length r ++ l))
    (hk : ∀ v fl, cs.top.regs r = some v → ValOk v t →
      FollowsE P lim E frame { s with flags := fl, pc := s.pc + 1 + 1 } (k v)) :
    FollowsE P lim E frame s
      (match Ccam.readReg f cs.top.regs r with | .error e => .error e | .ok v => k v) := by
  cases hv : cs.top.regs r with
  | none =>
      rw [readReg_none hr hv]
      intro fn pc
      exact x_check_none h.top (lt_of_get hr) hv hc.left fun fl => trap_at H rfl rfl fn pc
  | some v =>
      rw [readReg_some hr hv]
      obtain ⟨t', ht', hok⟩ := h.wt r v hv
      rw [hr] at ht'; cases ht'
      have := fun fl => hk v fl hv hok
      revert this
      show (∀ fl, FollowsE P lim E frame _ (k v)) → FollowsE P lim E frame s (k v)
      cases k v with
      | error e => intro this fn pc; exact x_check h.top (lt_of_get hr) hv hc.left fun fl => this fl fn pc
      | ok n =>
          cases n with
          | cont _ => intro this; exact x_check h.top (lt_of_get hr) hv hc.left this
          | done _ => intro this; exact x_check h.top (lt_of_get hr) hv hc.left this

theorem readInt_eq {α : Type} (f : Func) (regs : RegFile) (r : Nat) (k : Int → Except TrapCode α) :
    (match Ccam.readInt f regs r with | .error e => Except.error e | .ok x => k x) =
      match Ccam.readReg f regs r with
      | .error e => .error e
      | .ok v => match v with | .int x => k x | .bool _ => Except.error TrapCode.registerTypeMismatch := by
  unfold Ccam.readInt
  cases Ccam.readReg f regs r with
  | error e => rfl
  | ok v => cases v <;> rfl

theorem readBool_eq {α : Type} (f : Func) (regs : RegFile) (r : Nat) (k : Bool → Except TrapCode α) :
    (match Ccam.readBool f regs r with | .error e => Except.error e | .ok x => k x) =
      match Ccam.readReg f regs r with
      | .error e => .error e
      | .ok v => match v with | .bool x => k x | .int _ => Except.error TrapCode.registerTypeMismatch := by
  unfold Ccam.readBool
  cases Ccam.readReg f regs r with
  | error e => rfl
  | ok v => cases v <;> rfl

/-- Load an initialised register. -/
theorem x_load {d : Reg} {r : Nat} {v : Val} {Q : State → Prop}
    (h : Inv P lim E frame f b cs s) (hv : cs.top.regs r = some v) (hr : r < f.regTypes.length)
    (hc : E.code[s.pc]? = some (.mov (.reg d) (valSlot r)))
    (hq : Reaches E { s with regs := upd s.regs d (enc v), pc := s.pc + 1 } Q) : Reaches E s Q := by
  have hf := h.top.rel r hr
  rw [hv] at hf
  refine x_mov_rs hc (h.top.room.valAddr h.top.bp hr) (h.top.room.val hr) ?_
  rw [hf.2]
  exact hq

theorem val_load {r : Nat} {v : Val} (h : Inv P lim E frame f b cs s)
    (hv : cs.top.regs r = some v) (hr : r < f.regTypes.length) :
    X64.load E s (valSlot r) = some (enc v) := by
  have hf := h.top.rel r hr
  rw [hv] at hf
  rw [← hf.2]
  exact load_slot (h.top.room.valAddr h.top.bp hr) (h.top.room.val hr)

/-- `FollowsE` through a rule for `Reaches`. -/
theorem follow {s t : State} {r : Except TrapCode Next}
    (h : ∀ Q, Reaches E t Q → Reaches E s Q) (ht : FollowsE P lim E frame t r) :
    FollowsE P lim E frame s r := by
  cases r with
  | error e => exact fun fn pc => h _ (ht fn pc)
  | ok n => cases n <;> exact h _ ht

/-- `follow` through a rule that leaves some of the state open. -/
theorem follow_all {ι : Type} {s : State} {t : ι → State} {p : ι → Prop} {r : Except TrapCode Next}
    (h : ∀ Q, (∀ i, p i → Reaches E (t i) Q) → Reaches E s Q)
    (ht : ∀ i, p i → FollowsE P lim E frame (t i) r) : FollowsE P lim E frame s r := by
  cases r with
  | error e => exact fun fn pc => h _ fun i hi => ht i hi fn pc
  | ok n => cases n <;> exact h _ ht

theorem const_sim {d : Nat} {t : Ty} {v : Val}
    (h : Inv P lim E frame f b cs s) (hd : f.regTypes[d]? = some t) (hok : ValOk v t)
    (hc : At E.code s.pc (.mov rax (.imm (enc v)) :: finish f.regTypes.length d))
    (hr : Reach f (cs.top.pc + 1)) (hpc : s.pc + 3 = instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s (Ccam.writeNext f cs d v) := by
  refine follow (fun Q => x_mov_ri hc.head) ?_
  exact finish_sim (h.regs _ _ rfl rfl) hd hok rfl hc.tail hr hpc

theorem move_sim (H : Fits P lim E frame) {d r : Nat} {t : Ty}
    (h : Inv P lim E frame f b cs s) (hd : f.regTypes[d]? = some t) (hs : f.regTypes[r]? = some t)
    (hc : At E.code s.pc (body f.regTypes.length 0 id id (.move d r)))
    (hr : Reach f (cs.top.pc + 1)) (hpc : s.pc + 5 = instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s (Ccam.exec P lim f cs (.move d r)) := by
  refine check_sim H h hs hc fun v fl hv hok => ?_
  have hc := hc.right
  refine follow (fun Q => x_load (h.regs _ _ rfl rfl) hv (lt_of_get hs) hc.head) ?_
  exact finish_sim (h.regs _ _ rfl rfl) hd hok rfl hc.tail hr hpc

/-- Two int operands: their checks, then the rest. -/
theorem ints_sim (H : Fits P lim E frame) {l r : Nat} {c : List XInstr}
    {k : Int → Int → Except TrapCode Next}
    (h : Inv P lim E frame f b cs s)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int)
    (hc : At E.code s.pc (check f.regTypes.length l ++ check f.regTypes.length r ++ c))
    (hk : ∀ x y fl, cs.top.regs l = some (.int x) → cs.top.regs r = some (.int y) →
      InRange x → InRange y →
      FollowsE P lim E frame { s with flags := fl, pc := s.pc + 1 + 1 + 1 + 1 } (k x y)) :
    FollowsE P lim E frame s
      (match Ccam.readInt f cs.top.regs l with
        | .error e => .error e
        | .ok a => match Ccam.readInt f cs.top.regs r with
          | .error e => .error e
          | .ok b => k a b) := by
  rw [List.append_assoc] at hc
  rw [readInt_eq f cs.top.regs l
    (fun a => match Ccam.readInt f cs.top.regs r with | .error e => .error e | .ok b => k a b)]
  refine check_sim H h hl hc fun v fl hv hok => ?_
  cases v with
  | bool _ => exact hok.elim
  | int x =>
      show FollowsE P lim E frame _
        (match Ccam.readInt f cs.top.regs r with | .error e => .error e | .ok b => k x b)
      rw [readInt_eq f cs.top.regs r (fun b => k x b)]
      refine check_sim H (h.regs fl (s.pc + 1 + 1) rfl rfl) hr hc.right fun w fl' hw hok' => ?_
      cases w with
      | bool _ => exact hok'.elim
      | int y => exact hk x y fl' hv hw hok hok'

/-- `add`, `sub`, `mul`: the overflow flag decides the trap. -/
theorem alu_sim (H : Fits P lim E frame) {op : Alu} {d l r : Nat} {x y z : Int} {fl : Flags}
    (h : Inv P lim E frame f b cs s) (hd : f.regTypes[d]? = some .int)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int)
    (hx : cs.top.regs l = some (.int x)) (hy : cs.top.regs r = some (.int y))
    (hop : X64.evalAlu op (enc (.int x)) (enc (.int y)) = (some (enc (.int z)), fl))
    (ho : fl.o = some (decide (¬ InRange z)))
    (hc : At E.code s.pc ([.mov rax (valSlot l), .alu op rax (valSlot r), .jcc .o pcOverflow] ++
      finish f.regTypes.length d))
    (hreach : Reach f (cs.top.pc + 1)) (hpc : s.pc + 5 = instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s
      (match Ccam.checked z with
        | .error e => .error e
        | .ok x => Ccam.writeNext f cs d (.int x)) := by
  refine follow (fun Q => x_load h hx (lt_of_get hl) hc.head) ?_
  refine follow (fun Q => x_alu_r hc.tail.head
    (val_load (h.regs _ _ rfl rfl) hy (lt_of_get hr)) hop) ?_
  refine follow (fun Q => x_jcc hc.tail.tail.head ho) ?_
  unfold Ccam.checked
  by_cases hz : InRange z
  · simp only [hz, if_true, not_true_eq_false, decide_false]
    exact finish_sim (h.regs _ _ rfl rfl) hd hz rfl hc.right hreach hpc
  · simp only [hz, if_false, not_false_eq_true, decide_true]
    exact trap_at H rfl rfl

theorem ofInt_sub (x y : Int) : BitVec.ofInt 64 x - BitVec.ofInt 64 y = BitVec.ofInt 64 (x - y) := by
  apply BitVec.eq_of_toInt_eq
  rw [BitVec.toInt_sub, BitVec.toInt_ofInt, BitVec.toInt_ofInt, BitVec.toInt_ofInt]
  simp only [Int.bmod_sub_bmod_congr, Int.sub_bmod_bmod]

theorem eval_add {x y : Int} (hx : InRange x) (hy : InRange y) :
    ∃ fl, X64.evalAlu .add (enc (.int x)) (enc (.int y)) = (some (enc (.int (x + y))), fl) ∧
      fl.o = some (decide (¬ InRange (x + y))) := by
  refine ⟨_, by rw [show enc (.int (x + y)) = enc (.int x) + enc (.int y) from BitVec.ofInt_add ..]; rfl, ?_⟩
  simp only [X64.flagsAdd, enc_int_toInt hx, enc_int_toInt hy]
  rw [show enc (.int x) + enc (.int y) = enc (.int (x + y)) from (BitVec.ofInt_add ..).symm]
  rw [enc, overflow_ofInt]

theorem eval_mul {x y : Int} (hx : InRange x) (hy : InRange y) :
    ∃ fl, X64.evalAlu .imul (enc (.int x)) (enc (.int y)) = (some (enc (.int (x * y))), fl) ∧
      fl.o = some (decide (¬ InRange (x * y))) := by
  refine ⟨_, by rw [show enc (.int (x * y)) = enc (.int x) * enc (.int y) from BitVec.ofInt_mul ..]; rfl, ?_⟩
  simp only [X64.flagsMul, enc_int_toInt hx, enc_int_toInt hy]
  rw [show enc (.int x) * enc (.int y) = enc (.int (x * y)) from (BitVec.ofInt_mul ..).symm]
  rw [enc, overflow_ofInt]

theorem eval_sub {x y : Int} (hx : InRange x) (hy : InRange y) :
    ∃ fl, X64.evalAlu .sub (enc (.int x)) (enc (.int y)) = (some (enc (.int (x - y))), fl) ∧
      fl.o = some (decide (¬ InRange (x - y))) := by
  refine ⟨_, by rw [show enc (.int (x - y)) = enc (.int x) - enc (.int y) from (ofInt_sub ..).symm]; rfl, ?_⟩
  simp only [X64.flagsSub, enc_int_toInt hx, enc_int_toInt hy]
  rw [show enc (.int x) - enc (.int y) = enc (.int (x - y)) from ofInt_sub ..]
  rw [enc, overflow_ofInt]

theorem cmp_sim (H : Fits P lim E frame) {op : Ccam.CmpOp} {d l r : Nat}
    (h : Inv P lim E frame f b cs s) (hd : f.regTypes[d]? = some .bool)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int)
    (hc : At E.code s.pc (body f.regTypes.length 0 id id (.cmp op d l r)))
    (hreach : Reach f (cs.top.pc + 1)) (hpc : s.pc + 10 = instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s (Ccam.exec P lim f cs (.cmp op d l r)) := by
  refine ints_sim H h hl hr hc fun x y fl hx hy hxr hyr => ?_
  have hc := hc.right
  refine follow (fun Q => x_load (h.regs _ _ rfl rfl) hx (lt_of_get hl) hc.head) ?_
  refine follow (fun Q => x_alu_f hc.tail.head rfl
    (val_load (h.regs _ _ rfl rfl) hy (lt_of_get hr)) rfl) ?_
  refine follow (fun Q => x_setcc (b := Ccam.evalCmp op x y) hc.tail.tail.head hc.tail.tail.tail.head ?_) ?_
  · show evalCond (X64.flagsSub (enc (.int x)) (enc (.int y))) (condOf op) = _
    cases op with
    | lt => rw [condOf, X64.cmp_lt, enc_int_toInt hxr, enc_int_toInt hyr]; rfl
    | eq =>
        rw [condOf, X64.cmp_eq]
        congr 1
        rw [Ccam.evalCmp, decide_eq_decide, ← BitVec.toInt_inj, enc_int_toInt hxr, enc_int_toInt hyr]
  · exact finish_sim (h.regs _ _ rfl rfl) hd (v := .bool _) trivial rfl hc.right hreach hpc

theorem boolWord_eq_zero (b : Bool) : (boolWord b - 0 = 0) ↔ b = false := by cases b <;> decide

theorem notB_sim (H : Fits P lim E frame) {d r : Nat}
    (h : Inv P lim E frame f b cs s) (hd : f.regTypes[d]? = some .bool)
    (hr : f.regTypes[r]? = some .bool)
    (hc : At E.code s.pc (body f.regTypes.length 0 id id (.notB d r)))
    (hreach : Reach f (cs.top.pc + 1)) (hpc : s.pc + 7 = instrPos P cs.top.fn f (cs.top.pc + 1)) :
    FollowsE P lim E frame s (Ccam.exec P lim f cs (.notB d r)) := by
  show FollowsE P lim E frame s (match Ccam.readBool f cs.top.regs r with
    | .error e => .error e | .ok b => Ccam.writeNext f cs d (.bool (!b)))
  rw [readBool_eq f cs.top.regs r (fun b => Ccam.writeNext f cs d (.bool (!b)))]
  refine check_sim H h hr hc fun v fl hv hok => ?_
  cases v with
  | int _ => exact hok.elim
  | bool x =>
      have hc := hc.right
      refine follow (fun Q => x_alu_f hc.head
        (val_load (h.regs _ _ rfl rfl) hv (lt_of_get hr)) rfl rfl) ?_
      refine follow (fun Q => x_setcc (b := !x) hc.tail.head hc.tail.tail.head ?_) ?_
      · cases x <;> rfl
      · exact finish_sim (h.regs _ _ rfl rfl) hd (v := .bool _) trivial rfl hc.right hreach hpc

theorem goto_rel {t : Nat} (h : Inv P lim E frame f b cs s) (hr : Reach f t)
    (hpc : s.pc = instrPos P cs.top.fn f t) : Follows P lim E frame s (Ccam.goto cs t) :=
  .here ⟨f, b, ⟨h.func, h.top, h.wt, h.stk, h.live, h.floor, h.used, h.gSteps, h.gMaxSteps, h.gDepth,
    h.gMaxDepth⟩, hr, hpc⟩

theorem branch_sim (H : Fits P lim E frame) {c t e : Nat}
    (h : Inv P lim E frame f b cs s) (hr : f.regTypes[c]? = some .bool)
    (hc : At E.code s.pc
      (body f.regTypes.length 0 (instrPos P cs.top.fn f) id (.branch c t e)))
    (ht : Reach f t) (he : Reach f e) :
    FollowsE P lim E frame s (Ccam.exec P lim f cs (.branch c t e)) := by
  show FollowsE P lim E frame s (match Ccam.readBool f cs.top.regs c with
    | .error e => .error e | .ok b => .ok (Ccam.goto cs (if b then t else e)))
  rw [readBool_eq f cs.top.regs c (fun b => .ok (Ccam.goto cs (if b then t else e)))]
  refine check_sim H h hr hc fun v fl hv hok => ?_
  cases v with
  | int _ => exact hok.elim
  | bool x =>
      have hc := hc.right
      refine follow (fun Q => x_alu_f hc.head
        (val_load (h.regs _ _ rfl rfl) hv (lt_of_get hr)) rfl rfl) ?_
      refine follow (fun Q => x_jcc (b := x) hc.tail.head ?_) ?_
      · cases x <;> rfl
      · cases x with
        | true => exact goto_rel (h.regs _ _ rfl rfl) ht rfl
        | false =>
            refine follow (fun Q => x_jmp hc.tail.tail.head) ?_
            exact goto_rel (h.regs _ _ rfl rfl) he rfl

end CapstanVerification.Compiler
