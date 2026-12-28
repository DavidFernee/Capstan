import CapstanVerification.Compiler.Division
import CapstanVerification.Compiler.Direct.Relation

/-!
Every instruction except `call` and the returns: its bytes do what CCAM's transition does.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word Flags Cond upd evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

variable {P : Program} {o : Options} {E : Env} {f : Func} {b : Nat} {cs : Ccam.State} {s : State}
  {Q : State → Prop}

/-- What an instruction's proof starts from: the step is charged and `rip` is after the charge. -/
structure Ready (P : Program) (o : Options) (E : Env) (f : Func) (b : Nat) (cs : Ccam.State)
    (s : State) (i : CInstr) : Prop where
  inv : Inv P o E f b cs s
  code : f.code[cs.top.pc]? = some i
  reach : Reach f cs.top.pc
  blank : Blank f cs.top.regs none cs.top.pc
  noted : o.record = true → s.regs .r10 = BitVec.ofNat 64 cs.top.pc
  low : s.rip < 2 ^ 29
  next : s.rip + size (body P o cs.top.fn f i) = addr P o (.instr cs.top.fn (cs.top.pc + 1))

/-- A register that an instruction reads has a value of its type. -/
theorem Ready.read {i : CInstr} (H : Setup P o E) (h : Ready P o E f b cs s i) {r : Nat} {t : Ty}
    (hr : r ∈ reads i) (ht : f.regTypes[r]? = some t) :
    ∃ v, cs.top.regs r = some v ∧ ValOk v t := by
  cases hv : cs.top.regs r with
  | none =>
      obtain ⟨h1, h2⟩ := h.blank r (lt_of_get ht) hv (by simp)
      exact absurd hr (H.taken.init f (List.mem_of_getElem? h.inv.func) r h1 (lt_of_get ht) _ _ h2 h.code)
  | some v =>
      obtain ⟨t', h1, h2⟩ := h.inv.wt r v hv
      rw [ht] at h1; cases h1
      exact ⟨v, rfl, h2⟩

theorem slot_in (H : Setup P o E) {r : Nat} (hr : r < slots P) (hlo : E.lo ≤ b)
    (hhi : b + frameBytes P + 8 * off P ≤ E.hi) (hsp : s.regs .rsp = BitVec.ofNat 64 b) :
    (off P + r) * 8 < 2 ^ 31 ∧ spAddr s (BitVec.ofNat 64 ((off P + r) * 8)) = b + (off P + r) * 8 ∧
      inStack E (b + (off P + r) * 8) 8 := by
  have h1 := H.slots'
  have h2 := off_le (P := P)
  have h3 := H.small
  unfold frameBytes at hhi
  exact ⟨by omega, spAddr_ofNat hsp (by omega), by omega, by omega⟩

/-- Load an initialised register into `rax` or `rcx`. -/
theorem x_get {n r : Nat} {v : Val} {l : List Byte} (H : Setup P o E) (h : Inv P o E f b cs s)
    (hv : cs.top.regs r = some v) (hr : r < f.regTypes.length) (hn : n = 0 ∨ n = 1)
    (hc : Here E s.rip (slot true n (off P + r) ++ l))
    (hq : Here E (s.rip + 8) l →
      Reaches E Q { s with regs := upd s.regs (reg n) (enc v), rip := s.rip + 8 }) : Reaches E Q s := by
  have hr' := Nat.lt_of_lt_of_le hr (le_slots h.func)
  obtain ⟨h1, h2, h3⟩ := slot_in H hr' (by have := h.lo; omega) h.hi h.sp
  refine x_load hn h1 hc h2 h3 fun hc => ?_
  rw [h.regs r v hv hr]
  exact hq hc

/-- Writing `rax` to register `d` ends an instruction. -/
theorem finish_sim {n fn pc : Nat} {i : CInstr} {d : Nat} {t : Ty} {v : Val} {l : List Byte} {s' : State}
    (H : Setup P o E) (h : Ready P o E f b cs s i) (hw : writes i = some d)
    (hs : cs.top.pc + 1 ∈ Ccam.succs cs.top.pc i)
    (h1 : Inv P o E f b cs s') (hd : f.regTypes[d]? = some t) (hok : ValOk v t)
    (hv : s'.regs .rax = enc v) (hc : Here E s'.rip (slot false 0 (off P + d) ++ l))
    (hn : s'.rip + 8 = addr P o (.instr cs.top.fn (cs.top.pc + 1))) :
    FollowsE P o E n fn pc s' (Ccam.writeNext f cs d v) := by
  unfold Ccam.writeNext
  rw [writeReg_ok hd hok]
  have hd' := Nat.lt_of_lt_of_le (lt_of_get hd) (le_slots h1.func)
  obtain ⟨q1, q2, q3⟩ := slot_in H hd' (by have := h1.lo; omega) h1.hi h1.sp
  refine x_store q1 hc q2 q3 fun _ => .here ⟨f, b, ?_, .next h.reach h.code hs, ?_, hn⟩
  · rw [hv]
    exact ⟨h1.func, h1.sp, h1.regs.set v, h1.wt.set hd hok, h1.stk.slot h1.calls hd', h1.live, h1.floor,
      h1.entry, h1.calls, h1.used, h1.fuel, h1.depth, h1.fresh⟩
  · intro r hr hnone _
    simp only [Ccam.setReg] at hnone
    split at hnone
    · cases hnone
    · rename_i hne
      obtain ⟨p1, p2⟩ := h.blank r hr hnone (by simp)
      exact ⟨p1, .next p2 h.code (by rw [hw]; simpa using fun e => hne e.symm) hs⟩

theorem goto_sim {i : CInstr} {t n fn pc : Nat} {s' : State} (h : Ready P o E f b cs s i)
    (hw : writes i = none) (hs : t ∈ Ccam.succs cs.top.pc i) (h1 : Inv P o E f b cs s')
    (hn : s'.rip = addr P o (.instr cs.top.fn t)) :
    FollowsE P o E n fn pc s' (.ok (Ccam.goto cs t)) := by
  refine .here ⟨f, b, ?_, .next h.reach h.code hs, ?_, hn⟩
  · exact ⟨h1.func, h1.sp, h1.regs, h1.wt, h1.stk, h1.live, h1.floor, h1.entry, h1.calls, h1.used,
      h1.fuel, h1.depth, h1.fresh⟩
  · intro r hr hnone _
    obtain ⟨p1, p2⟩ := h.blank r hr hnone (by simp)
    exact ⟨p1, .next p2 h.code (by rw [hw]; simp) hs⟩

/-- `FollowsE` through a rule for `Reaches`. -/
theorem follow {s t : State} {n fn pc : Nat} {r : Except TrapCode Next}
    (h : ∀ Q, Reaches E Q t → Reaches E Q s) (ht : FollowsE P o E n fn pc t r) :
    FollowsE P o E n fn pc s r := by
  cases r with
  | error e => exact h _ ht
  | ok n => cases n <;> exact h _ ht

/-- The same with the rest of the code, which the rules give for the new `rip`. -/
theorem follow1 {s t : State} {p : Prop} {n fn pc : Nat} {r : Except TrapCode Next}
    (h : ∀ Q, (p → Reaches E Q t) → Reaches E Q s) (ht : p → FollowsE P o E n fn pc t r) :
    FollowsE P o E n fn pc s r := by
  cases r with
  | error e => exact h _ ht
  | ok n => cases n <;> exact h _ ht

/-- The same for rules that leave something about the new state open. -/
theorem follow' {ι : Type} {s : State} {t : ι → State} {p : ι → Prop} {n fn pc : Nat}
    {r : Except TrapCode Next} (h : ∀ Q, (∀ i, p i → Reaches E Q (t i)) → Reaches E Q s)
    (ht : ∀ i, p i → FollowsE P o E n fn pc (t i) r) : FollowsE P o E n fn pc s r := by
  cases r with
  | error e => exact h _ ht
  | ok n => cases n <;> exact h _ ht

/-! ### The instructions -/

/-- The bytes of a body that is one piece of code. -/
theorem raw_code {a : Nat} {bs : List Byte} (h : At P o E a [.raw bs]) : Here E a (bs ++ []) := h

theorem const_sim {i : CInstr} {d : Nat} {t : Ty} {v : Val} (H : Setup P o E)
    (h : Ready P o E f b cs s i) (hw : writes i = some d)
    (hs : cs.top.pc + 1 ∈ Ccam.succs cs.top.pc i)
    (hb : body P o cs.top.fn f i = [.raw (movabs 0 (enc v) ++ slot false 0 (off P + d))])
    (hd : f.regTypes[d]? = some t) (hok : ValOk v t)
    (hc : At P o E s.rip (body P o cs.top.fn f i)) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.writeNext f cs d v) := by
  have hn := h.next
  rw [hb] at hc hn
  have hc := raw_code hc
  rw [List.append_assoc] at hc
  refine follow1
    (fun Q hq => x_movabs (.inl rfl) hc hq) fun hc => ?_
  exact finish_sim H h hw hs (h.inv.keep rfl rfl rfl rfl rfl) hd hok rfl hc hn

theorem move_sim {d r : Nat} {t : Ty} (H : Setup P o E) (h : Ready P o E f b cs s (.move d r))
    (hd : f.regTypes[d]? = some t) (hr : f.regTypes[r]? = some t)
    (hc : At P o E s.rip (body P o cs.top.fn f (.move d r))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.exec P (limits o) f cs (.move d r)) := by
  obtain ⟨v, hv, hok⟩ := h.read H (r := r) (by simp [reads]) hr
  have hc := raw_code hc
  rw [List.append_assoc] at hc
  simp only [Ccam.exec, readReg_some hr hv]
  refine follow1
    (fun Q hq => x_get H h.inv hv (lt_of_get hr) (.inl rfl) hc hq) fun hc => ?_
  exact finish_sim H h rfl (by simp [Ccam.succs]) (h.inv.keep rfl rfl rfl rfl rfl) hd hok rfl hc h.next

/-- Load two int operands. -/
theorem ints_sim {i : CInstr} {l r : Nat} {c : List Byte} {k : Int → Int → Except TrapCode Next}
    (H : Setup P o E) (h : Ready P o E f b cs s i) (hl' : l ∈ reads i) (hr' : r ∈ reads i)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int)
    (hc : Here E s.rip (slot true 0 (off P + l) ++ (slot true 1 (off P + r) ++ c)))
    (hk : ∀ x y, InRange x → InRange y → Here E (s.rip + 8 + 8) c →
      FollowsE P o E cs.steps cs.top.fn cs.top.pc { s with
        regs := upd (upd s.regs .rax (enc (.int x))) .rcx (enc (.int y)), rip := s.rip + 8 + 8 }
        (k x y)) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s
      (match Ccam.readInt f cs.top.regs l with
        | .error e => .error e
        | .ok a => match Ccam.readInt f cs.top.regs r with
          | .error e => .error e
          | .ok b => k a b) := by
  obtain ⟨v, hv, hok⟩ := h.read H hl' hl
  obtain ⟨w, hw, hok'⟩ := h.read H hr' hr
  cases v with
  | bool _ => exact hok.elim
  | int x =>
  cases w with
  | bool _ => exact hok'.elim
  | int y =>
  simp only [Ccam.readInt, readReg_some hl hv, readReg_some hr hw]
  refine follow1
    (fun Q hq => x_get H h.inv hv (lt_of_get hl) (.inl rfl) hc hq) fun hc => ?_
  refine follow1
    (fun Q hq => x_get H (h.inv.keep (t := { s with regs := _, rip := _ }) rfl rfl rfl rfl rfl) hw
      (lt_of_get hr) (.inr rfl) hc hq) fun hc => ?_
  exact hk x y hok hok' hc

theorem cmp_sim {op : Ccam.CmpOp} {d l r : Nat} (H : Setup P o E)
    (h : Ready P o E f b cs s (.cmp op d l r)) (hd : f.regTypes[d]? = some .bool)
    (hl : f.regTypes[l]? = some .int) (hr : f.regTypes[r]? = some .int)
    (hc : At P o E s.rip (body P o cs.top.fn f (.cmp op d l r))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.exec P (limits o) f cs (.cmp op d l r)) := by
  have hc := raw_code hc
  simp only [Direct.compare, List.append_assoc] at hc
  refine ints_sim H h (by simp [reads]) (by simp [reads]) hl hr hc fun x y hx hy hc => ?_
  refine follow1
    (fun Q hq => x_cmp (.inr ⟨rfl, rfl⟩) hc hq) fun hc => ?_
  refine follow1
    (fun Q hq => x_setcc (c := Compiler.condOf op) (b := Ccam.evalCmp op x y) ?_ ?_ hc hq)
    fun hc => ?_
  · cases op
    · exact .inl ⟨rfl, rfl⟩
    · exact .inr ⟨rfl, rfl⟩
  · show evalCond (X64.flagsSub (enc (.int x)) (enc (.int y))) (Compiler.condOf op) = _
    cases op with
    | lt => rw [Compiler.condOf, X64.cmp_lt, enc_int_toInt hx, enc_int_toInt hy]; rfl
    | eq =>
        rw [Compiler.condOf, X64.cmp_eq]
        congr 1
        rw [Ccam.evalCmp, decide_eq_decide, ← BitVec.toInt_inj, enc_int_toInt hx, enc_int_toInt hy]
  · exact finish_sim H h rfl (by simp [Ccam.succs]) (h.inv.keep rfl rfl rfl rfl rfl) hd
      (v := .bool _) trivial rfl hc h.next

theorem notB_sim {d r : Nat} (H : Setup P o E) (h : Ready P o E f b cs s (.notB d r))
    (hd : f.regTypes[d]? = some .bool) (hr : f.regTypes[r]? = some .bool)
    (hc : At P o E s.rip (body P o cs.top.fn f (.notB d r))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.exec P (limits o) f cs (.notB d r)) := by
  obtain ⟨v, hv, hok⟩ := h.read H (r := r) (by simp [reads]) hr
  cases v with
  | int _ => exact hok.elim
  | bool x =>
  have hc := raw_code hc
  simp only [List.append_assoc] at hc
  simp only [Ccam.exec, Ccam.readBool, readReg_some hr hv]
  refine follow1
    (fun Q hq => x_get H h.inv hv (lt_of_get hr) (.inl rfl) hc hq) fun hc => ?_
  refine follow'
    (fun Q hq => x_not (b := x) rfl hc hq) fun _ hc => ?_
  exact finish_sim H h rfl (by simp [Ccam.succs]) (h.inv.keep rfl rfl rfl rfl rfl) hd
    (v := .bool _) trivial rfl hc h.next

theorem jump_sim {t : Nat} (H : Setup P o E) (h : Ready P o E f b cs s (.jump t))
    (ht : t < f.code.length) (hc : At P o E s.rip (body P o cs.top.fn f (.jump t))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.exec P (limits o) f cs (.jump t)) := by
  have hlt := addr_lt H.base H.image H.taken.code h.inv.func ht
  have hlow := h.low
  refine follow (fun Q => x_jmp hc rfl (by omega) (by omega)) ?_
  exact goto_sim h rfl (by simp [Ccam.succs]) (h.inv.keep rfl rfl rfl rfl rfl) rfl

theorem test_bool (x : Bool) :
    evalCond (X64.flagsLogic (boolWord x &&& boolWord x)) .ne = some x := by cases x <;> decide

theorem branch_sim {c t e : Nat} (H : Setup P o E) (h : Ready P o E f b cs s (.branch c t e))
    (hr : f.regTypes[c]? = some .bool) (ht : t < f.code.length) (he : e < f.code.length)
    (hc : At P o E s.rip (body P o cs.top.fn f (.branch c t e))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.exec P (limits o) f cs (.branch c t e)) := by
  have hlt := addr_lt H.base H.image H.taken.code h.inv.func ht
  have hle := addr_lt H.base H.image H.taken.code h.inv.func he
  have hlow := h.low
  obtain ⟨v, hv, hok⟩ := h.read H (r := c) (by simp [reads]) hr
  cases v with
  | int _ => exact hok.elim
  | bool x =>
  simp only [At, body, jcc, jmp, place, List.cons_append, List.nil_append, List.append_assoc] at hc
  simp only [Ccam.exec, Ccam.readBool, readReg_some hr hv]
  refine follow1
    (fun Q hq => x_get H h.inv hv (lt_of_get hr) (.inl rfl) hc hq) fun hc => ?_
  refine follow1
    (fun Q hq => x_test (.inr ⟨rfl, rfl⟩) hc hq) fun hc => ?_
  refine follow1
    (fun Q hq => x_jcc (v := x) (.inr (.inr (.inr ⟨rfl, rfl⟩))) hc rfl (by show s.rip + 8 + 3 < _; omega)
      (by omega) (test_bool x) hq) fun hc => ?_
  cases x with
  | true => exact goto_sim h rfl (by simp [Ccam.succs]) (h.inv.keep rfl rfl rfl rfl rfl) rfl
  | false =>
      refine follow (fun Q => x_jmp hc rfl (by show s.rip + 8 + 3 + 6 < _; omega) (by omega)) ?_
      exact goto_sim h rfl (by simp [Ccam.succs]) (h.inv.keep rfl rfl rfl rfl rfl) rfl

/-- An explicit trap. -/
theorem explicit_sim {reason : String} (H : Setup P o E) (h : Ready P o E f b cs s (.trap reason))
    (hr : Ccam.reasonOk reason = true)
    (hc : At P o E s.rip (body P o cs.top.fn f (.trap reason))) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.exec P (limits o) f cs (.trap reason)) := by
  have := h.inv.hi
  refine trap_sim (t := .explicitTrap reason) H h.inv.func h.inv.sp h.inv.lo (by omega) h.inv.fuel
    h.inv.used h.noted h.low h.inv.fresh rfl (by decide) ?_ (raw_code hc)
  unfold Ccam.reasonOk at hr
  show reason.toList.length ≤ 64
  split at hr
  · cases hr
  · rename_i c cs' hl
    rw [hl]
    simp only [Bool.and_eq_true, decide_eq_true_eq] at hr
    simp only [List.length_cons]
    omega

end CapstanVerification.Compiler.Direct
