import CapstanVerification.Compiler.Compile
import CapstanVerification.Compiler.Flags

/-!
Running the compiled code, one instruction at a time.

`Reaches E s Q`: from `s` the machine gets to a state where `Q` holds. Each rule below runs one
instruction, so a proof about a block reads down the block.
-/

namespace CapstanVerification.Compiler

open X64 (Reg Operand Alu Cond Stop Word Glob Env State Flags upd okAddr slotAddr evalCond)

def Reaches (E : Env) (s : State) (Q : State → Prop) : Prop := ∃ t, X64.Steps E s t ∧ Q t

variable {E : Env} {s : State} {Q : State → Prop}

theorem Reaches.here (h : Q s) : Reaches E s Q := ⟨s, .refl s, h⟩

theorem Reaches.step {t : State} (hs : X64.step E s = .next t) (h : Reaches E t Q) :
    Reaches E s Q := by
  obtain ⟨u, hu, hq⟩ := h
  exact ⟨u, .head hs hu, hq⟩

theorem Reaches.bind {R : State → Prop} (h : Reaches E s Q) (h' : ∀ t, Q t → Reaches E t R) :
    Reaches E s R := by
  obtain ⟨t, ht, hq⟩ := h
  obtain ⟨u, hu, hr⟩ := h' t hq
  exact ⟨u, ht.trans hu, hr⟩

theorem x_mov_rr {d r : Reg} (hc : E.code[s.pc]? = some (.mov (.reg d) (.reg r)))
    (h : Reaches E { s with regs := upd s.regs d (s.regs r), pc := s.pc + 1 } Q) : Reaches E s Q :=
  .step (by simp [X64.step, hc, X64.exec, X64.load, X64.store, X64.ofOption, X64.next]) h

theorem x_mov_ri {d : Reg} {w : Word} (hc : E.code[s.pc]? = some (.mov (.reg d) (.imm w)))
    (h : Reaches E { s with regs := upd s.regs d w, pc := s.pc + 1 } Q) : Reaches E s Q :=
  .step (by simp [X64.step, hc, X64.exec, X64.load, X64.store, X64.ofOption, X64.next]) h

theorem x_mov_rg {d : Reg} {g : Glob} (hc : E.code[s.pc]? = some (.mov (.reg d) (.glob g)))
    (h : Reaches E { s with regs := upd s.regs d (s.glob g), pc := s.pc + 1 } Q) : Reaches E s Q :=
  .step (by simp [X64.step, hc, X64.exec, X64.load, X64.store, X64.ofOption, X64.next]) h

theorem x_mov_gr {r : Reg} {g : Glob} (hc : E.code[s.pc]? = some (.mov (.glob g) (.reg r)))
    (h : Reaches E { s with glob := upd s.glob g (s.regs r), pc := s.pc + 1 } Q) : Reaches E s Q :=
  .step (by simp [X64.step, hc, X64.exec, X64.load, X64.store, X64.ofOption, X64.next]) h

theorem x_mov_rs {d : Reg} {k a : Nat} (hc : E.code[s.pc]? = some (.mov (.reg d) (.slot k)))
    (ha : slotAddr s k = a) (ho : okAddr E a = true)
    (h : Reaches E { s with regs := upd s.regs d (s.mem a), pc := s.pc + 1 } Q) : Reaches E s Q := by
  subst ha
  exact .step (by simp [X64.step, hc, X64.exec, X64.load, X64.store, X64.ofOption, X64.next, ho]) h

theorem x_mov_sr {r : Reg} {k a : Nat} (hc : E.code[s.pc]? = some (.mov (.slot k) (.reg r)))
    (ha : slotAddr s k = a) (ho : okAddr E a = true)
    (h : Reaches E { s with mem := upd s.mem a (s.regs r), pc := s.pc + 1 } Q) : Reaches E s Q := by
  subst ha
  exact .step (by simp [X64.step, hc, X64.exec, X64.load, X64.store, X64.ofOption, X64.next, ho]) h

theorem x_mov_si {w : Word} {k a : Nat} (hc : E.code[s.pc]? = some (.mov (.slot k) (.imm w)))
    (ha : slotAddr s k = a) (ho : okAddr E a = true)
    (h : Reaches E { s with mem := upd s.mem a w, pc := s.pc + 1 } Q) : Reaches E s Q := by
  subst ha
  exact .step (by simp [X64.step, hc, X64.exec, X64.load, X64.store, X64.ofOption, X64.next, ho]) h

/-- An operation on a register that keeps its result. -/
theorem x_alu_r {op : Alu} {d : Reg} {src : Operand} {b r : Word} {f : Flags}
    (hc : E.code[s.pc]? = some (.alu op (.reg d) src)) (hb : X64.load E s src = some b)
    (hr : X64.evalAlu op (s.regs d) b = (some r, f))
    (h : Reaches E { s with regs := upd s.regs d r, flags := f, pc := s.pc + 1 } Q) :
    Reaches E s Q :=
  .step (by simp [X64.step, hc, X64.exec, hb, hr, X64.store, X64.ofOption, X64.next,
    show X64.load E s (.reg d) = some (s.regs d) from rfl]) h

theorem x_alu_g {op : Alu} {g : Glob} {src : Operand} {b r : Word} {f : Flags}
    (hc : E.code[s.pc]? = some (.alu op (.glob g) src)) (hb : X64.load E s src = some b)
    (hr : X64.evalAlu op (s.glob g) b = (some r, f))
    (h : Reaches E { s with glob := upd s.glob g r, flags := f, pc := s.pc + 1 } Q) :
    Reaches E s Q :=
  .step (by simp [X64.step, hc, X64.exec, hb, hr, X64.store, X64.ofOption, X64.next,
    show X64.load E s (.glob g) = some (s.glob g) from rfl]) h

/-- An operation that only sets flags. -/
theorem x_alu_f {op : Alu} {dst src : Operand} {a b : Word} {f : Flags}
    (hc : E.code[s.pc]? = some (.alu op dst src)) (ha : X64.load E s dst = some a)
    (hb : X64.load E s src = some b) (hr : X64.evalAlu op a b = (none, f))
    (h : Reaches E { s with flags := f, pc := s.pc + 1 } Q) : Reaches E s Q :=
  .step (by simp [X64.step, hc, X64.exec, ha, hb, hr, X64.next]) h

theorem x_jcc {c : Cond} {t : Nat} {b : Bool} (hc : E.code[s.pc]? = some (.jcc c t))
    (hb : evalCond s.flags c = some b)
    (h : Reaches E { s with pc := if b then t else s.pc + 1 } Q) : Reaches E s Q := by
  refine .step ?_ h
  cases b <;> simp [X64.step, hc, X64.exec, hb, X64.next, X64.goto]

theorem x_jmp {t : Nat} (hc : E.code[s.pc]? = some (.jmp t))
    (h : Reaches E { s with pc := t } Q) : Reaches E s Q :=
  .step (by simp [X64.step, hc, X64.exec, X64.goto]) h

/-- `setcc %al; movzbq %al, %rax` -/
theorem x_setcc {c : Cond} {b : Bool} (hc : E.code[s.pc]? = some (.setcc c))
    (hc' : E.code[s.pc + 1]? = some .movzx) (hb : evalCond s.flags c = some b)
    (h : Reaches E { s with regs := upd s.regs .rax (boolWord b), pc := s.pc + 1 + 1 } Q) :
    Reaches E s Q := by
  refine .step (t := { s with regs := upd s.regs .rax (X64.setAl (s.regs .rax) b), pc := s.pc + 1 })
    (by simp [X64.step, hc, X64.exec, hb, X64.next]) (.step ?_ h)
  have hu : upd (upd s.regs .rax (X64.setAl (s.regs .rax) b)) Reg.rax (boolWord b) =
      upd s.regs .rax (boolWord b) := by
    funext x; simp only [upd]; split <;> rfl
  simp only [X64.step, hc', X64.exec, X64.next]
  rw [← hu]
  simp only [upd, if_true, X64.movzx_setAl]
  rfl

theorem x_cqo (hc : E.code[s.pc]? = some .cqo)
    (h : Reaches E { s with
      regs := upd s.regs .rdx (if (s.regs .rax).toInt < 0 then BitVec.allOnes 64 else 0)
      pc := s.pc + 1 } Q) : Reaches E s Q :=
  .step (by simp [X64.step, hc, X64.exec, X64.next]) h

theorem x_push {r : Reg} {a : Nat} (hc : E.code[s.pc]? = some (.push r))
    (ha : (s.regs .rsp - 8).toNat = a) (ho : okAddr E a = true)
    (h : Reaches E { s with
      regs := upd s.regs .rsp (s.regs .rsp - 8), mem := upd s.mem a (s.regs r), pc := s.pc + 1 } Q) :
    Reaches E s Q := by
  subst ha
  exact .step (by simp only [X64.step, hc, X64.exec, X64.pushTo, ho, if_true]) h

theorem x_call {t a : Nat} (hc : E.code[s.pc]? = some (.call t))
    (ha : (s.regs .rsp - 8).toNat = a) (ho : okAddr E a = true)
    (h : Reaches E { s with
      regs := upd s.regs .rsp (s.regs .rsp - 8)
      mem := upd s.mem a (BitVec.ofNat 64 (s.pc + 1)), pc := t } Q) :
    Reaches E s Q := by
  subst ha
  exact .step (by simp only [X64.step, hc, X64.exec, X64.pushTo, ho, if_true]) h

theorem x_leave {a : Nat} (hc : E.code[s.pc]? = some .leave)
    (ha : (s.regs .rbp).toNat = a) (ho : okAddr E a = true)
    (h : Reaches E { s with
      regs := upd (upd s.regs .rsp (s.regs .rbp + 8)) .rbp (s.mem a), pc := s.pc + 1 } Q) :
    Reaches E s Q := by
  subst ha
  exact .step (by simp [X64.step, hc, X64.exec, ho, X64.next]) h

theorem x_ret {a : Nat} (hc : E.code[s.pc]? = some .ret)
    (ha : (s.regs .rsp).toNat = a) (ho : okAddr E a = true)
    (h : Reaches E { s with
      regs := upd s.regs .rsp (s.regs .rsp + 8), pc := (s.mem a).toNat } Q) :
    Reaches E s Q := by
  subst ha
  exact .step (by simp [X64.step, hc, X64.exec, ho]) h

/-! ### The frame of the active function -/

/-- A CCAM value as a machine word. -/
def enc : Val → Word
  | .int x => BitVec.ofInt 64 x
  | .bool b => boolWord b

/-- The slots of a frame based at `b` hold the register file. -/
def FrameRel (n : Nat) (regs : Ccam.RegFile) (mem : Nat → Word) (b : Nat) : Prop :=
  ∀ r, r < n →
    match regs r with
    | none => mem (b - flagDisp n r) = 0#64
    | some v => mem (b - flagDisp n r) = 1#64 ∧ mem (b - valDisp r) = enc v

/-- A frame of `n` registers based at `b` lies inside the stack. -/
structure Room (E : Env) (b n : Nat) : Prop where
  lo : E.lo + 16 * n ≤ b
  hi : b + 16 ≤ E.hi
  small : E.hi < 2 ^ 64
  align : b % 8 = 0

/-- The machine is in a frame of `n` registers based at `b` that holds `regs`. -/
structure Top (E : Env) (s : State) (b n : Nat) (regs : Ccam.RegFile) : Prop where
  room : Room E b n
  bp : s.regs .rbp = BitVec.ofNat 64 b
  sp : s.regs .rsp = BitVec.ofNat 64 (b - 16 * n)
  rel : FrameRel n regs s.mem b

theorem toNat_small {x : Nat} (h : x < 2 ^ 64) : (BitVec.ofNat 64 x).toNat = x := by
  rw [BitVec.toNat_ofNat]; exact Nat.mod_eq_of_lt h

theorem toNat_sub_ofNat {b d : Nat} (hb : b < 2 ^ 64) (hd : d ≤ b) :
    (BitVec.ofNat 64 b - BitVec.ofNat 64 d).toNat = b - d := by
  rw [BitVec.toNat_sub, toNat_small hb, toNat_small (by omega)]
  omega

theorem ofNat_sub_ofNat {b d : Nat} (hb : b < 2 ^ 64) (hd : d ≤ b) :
    BitVec.ofNat 64 b - BitVec.ofNat 64 d = BitVec.ofNat 64 (b - d) := by
  apply BitVec.eq_of_toNat_eq
  rw [toNat_sub_ofNat hb hd, toNat_small (by omega)]

theorem ofNat_add_ofNat (a b : Nat) :
    BitVec.ofNat 64 a + BitVec.ofNat 64 b = BitVec.ofNat 64 (a + b) := (BitVec.ofNat_add ..).symm

theorem Room.slot {b n k : Nat} (h : Room E b n) (hk : k < 2 * n) :
    okAddr E (b - 8 * (k + 1)) = true := by
  have := h.lo; have := h.hi; have := h.align
  simp only [okAddr, decide_eq_true_eq]
  omega

theorem Room.addr {b n k : Nat} (h : Room E b n) (hb : s.regs .rbp = BitVec.ofNat 64 b)
    (hk : k < 2 * n) : slotAddr s (8 * (k + 1)) = b - 8 * (k + 1) := by
  have := h.lo; have := h.hi; have := h.small
  unfold slotAddr
  rw [hb]
  exact toNat_sub_ofNat (by omega) (by omega)

section
variable {b n : Nat}

theorem Room.val (h : Room E b n) {r : Nat} (hr : r < n) : okAddr E (b - valDisp r) = true :=
  h.slot (by omega)
theorem Room.flag (h : Room E b n) {r : Nat} (hr : r < n) : okAddr E (b - flagDisp n r) = true :=
  h.slot (by omega)
theorem Room.valAddr (h : Room E b n) (hb : s.regs .rbp = BitVec.ofNat 64 b) {r : Nat}
    (hr : r < n) : slotAddr s (valDisp r) = b - valDisp r := h.addr hb (by omega)
theorem Room.flagAddr (h : Room E b n) (hb : s.regs .rbp = BitVec.ofNat 64 b) {r : Nat}
    (hr : r < n) : slotAddr s (flagDisp n r) = b - flagDisp n r := h.addr hb (by omega)

theorem load_slot {k a : Nat} (ha : slotAddr s k = a) (ho : okAddr E a = true) :
    X64.load E s (.slot k) = some (s.mem a) := by
  subst ha; simp [X64.load, ho]

theorem FrameRel.set {regs : Ccam.RegFile} {mem : Nat → Word} (h : FrameRel n regs mem b)
    (hb : 16 * n ≤ b) {d : Nat} (hd : d < n) (v : Val) :
    FrameRel n (Ccam.setReg regs d v)
      (upd (upd mem (b - valDisp d) (enc v)) (b - flagDisp n d) 1#64) b := by
  intro r hr
  have h := h r hr
  unfold Ccam.setReg
  by_cases hrd : r = d
  · subst hrd
    have : b - valDisp r ≠ b - flagDisp n r := by unfold valDisp flagDisp; omega
    simp [upd, this]
  · have h1 : b - flagDisp n r ≠ b - flagDisp n d := by unfold flagDisp; omega
    have h2 : b - flagDisp n r ≠ b - valDisp d := by unfold valDisp flagDisp; omega
    have h3 : b - valDisp r ≠ b - flagDisp n d := by unfold valDisp flagDisp; omega
    have h4 : b - valDisp r ≠ b - valDisp d := by unfold valDisp; omega
    simpa [upd, hrd, h1, h2, h3, h4] using h

/-- What a block may change besides `rax`, `rcx`, `rdx` and flags: nothing at or above `b`. -/
def SameAbove (b : Nat) (m m' : Nat → Word) : Prop := ∀ a, b ≤ a → m' a = m a

/-! ### Blocks -/

/-- `check` passes over an initialised register. -/
theorem x_check {regs : Ccam.RegFile} {r : Nat} {v : Val} (ht : Top E s b n regs) (hr : r < n)
    (hv : regs r = some v) (hc : At E.code s.pc (check n r))
    (h : ∀ f, Reaches E { s with flags := f, pc := s.pc + 1 + 1 } Q) : Reaches E s Q := by
  have hf := ht.rel r hr
  rw [hv] at hf
  refine x_alu_f (hc 0 _ rfl) (load_slot (ht.room.flagAddr ht.bp hr) (ht.room.flag hr)) rfl rfl ?_
  refine x_jcc (b := false) (hc 1 _ rfl) ?_ (h _)
  rw [hf.1]; rfl

/-- `check` stops at an uninitialised one. -/
theorem x_check_none {regs : Ccam.RegFile} {r : Nat} (ht : Top E s b n regs) (hr : r < n)
    (hv : regs r = none) (hc : At E.code s.pc (check n r))
    (h : ∀ f, Reaches E { s with flags := f, pc := pcUninitialised } Q) : Reaches E s Q := by
  have hf := ht.rel r hr
  rw [hv] at hf
  refine x_alu_f (hc 0 _ rfl) (load_slot (ht.room.flagAddr ht.bp hr) (ht.room.flag hr)) rfl rfl ?_
  refine x_jcc (b := true) (hc 1 _ rfl) ?_ (h _)
  rw [hf]; rfl

theorem Top.flags {regs : Ccam.RegFile} (h : Top E s b n regs) (f : Flags) (pc : Nat) :
    Top E { s with flags := f, pc := pc } b n regs := ⟨h.room, h.bp, h.sp, h.rel⟩

/-- `finish` stores `rax` in register `d`. -/
theorem x_finish {regs : Ccam.RegFile} {d : Nat} {v : Val} (ht : Top E s b n regs) (hd : d < n)
    (hv : s.regs .rax = enc v) (hc : At E.code s.pc (finish n d))
    (h : ∀ m, Top E { s with mem := m, pc := s.pc + 1 + 1 } b n (Ccam.setReg regs d v) →
      SameAbove b s.mem m → Reaches E { s with mem := m, pc := s.pc + 1 + 1 } Q) :
    Reaches E s Q := by
  have hlo := ht.room.lo
  refine x_mov_sr (hc 0 _ rfl) (ht.room.valAddr ht.bp hd) (ht.room.val hd) ?_
  refine x_mov_si (hc 1 _ rfl) (ht.room.flagAddr (s := { s with
    mem := _, pc := _ }) ht.bp hd) (ht.room.flag hd) ?_
  refine h _ ⟨ht.room, ht.bp, ht.sp, ?_⟩ ?_
  · have := ht.rel.set (by omega) hd v
    rw [← hv] at this
    exact this
  · intro a ha
    have h1 : a ≠ b - flagDisp n d := by unfold flagDisp; omega
    have h2 : a ≠ b - valDisp d := by unfold valDisp; omega
    simp [upd, h1, h2]

end

end CapstanVerification.Compiler
