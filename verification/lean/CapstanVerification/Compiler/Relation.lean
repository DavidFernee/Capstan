import CapstanVerification.Compiler.Exec

/-!
The relation between a CCAM state and a machine state, and the hypotheses of the theorem.
-/

namespace CapstanVerification.Compiler

open X64 (Reg Operand Alu Cond Stop Word Glob Env State Flags upd okAddr slotAddr evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

/-- What the backend asks beyond `Valid`, and the stack it is given.

`frame` is the size of the largest frame with its return address and saved frame pointer
(`max_frame_bytes + 16` in the emitter); the stack holds `maxDepth` of them. -/
structure Fits (P : Program) (lim : Limits) (E : Env) (frame : Nat) : Prop where
  code : E.code = compile P
  codeSmall : (compile P).length < 2 ^ 64
  /-- `CCAM_X64_MAX_ARGUMENTS` -/
  params : ∀ f ∈ P.funcs, f.paramCount ≤ 6
  frames : ∀ f ∈ P.funcs, 16 * f.regTypes.length + 16 ≤ frame
  stack : E.lo + lim.maxDepth * frame ≤ E.hi
  small : E.hi < 2 ^ 64
  align : E.hi % 8 = 0
  steps : lim.maxSteps < 2 ^ 63
  depth : 1 ≤ lim.maxDepth ∧ lim.maxDepth < 2 ^ 63

/-- Every initialised register holds a value of its declared type. -/
def WT (f : Func) (regs : RegFile) : Prop :=
  ∀ r v, regs r = some v → ∃ t, f.regTypes[r]? = some t ∧ ValOk v t

/-- The room left below a frame based at `b` when `depth` frames are live. -/
def Floor (E : Env) (lim : Limits) (frame depth n b : Nat) : Prop :=
  E.lo + (lim.maxDepth - depth) * frame + 16 * n ≤ b

/-- The saved frames above a frame based at `b` that returns `ret` to `dst`. -/
def Stk (P : Program) (lim : Limits) (E : Env) (frame : Nat) (mem : Nat → Word) :
    Option Ty → Option Nat → List Frame → Nat → Prop
  | ret, _, [], b => b + 16 = E.hi ∧ mem (b + 8) = 1#64 ∧ ret ≠ some .bool
  | ret, dst, g :: rest, b => ∃ gf ra b',
      P.funcs[g.fn]? = some gf ∧
      b' = b + 16 + 16 * gf.regTypes.length ∧
      mem b = BitVec.ofNat 64 b' ∧
      mem (b + 8) = BitVec.ofNat 64 ra ∧ ra < 2 ^ 64 ∧
      At E.code ra (storeResult gf.regTypes.length dst) ∧
      ra + (storeResult gf.regTypes.length dst).length = instrPos P g.fn gf g.pc ∧
      DstOk gf dst ret ∧
      WT gf g.regs ∧
      Reach gf g.pc ∧
      FrameRel gf.regTypes.length g.regs mem b' ∧
      Floor E lim frame (rest.length + 1) gf.regTypes.length b' ∧
      Stk P lim E frame mem gf.retType g.dst rest b'

/-- Everything but the program counter: `f` is the active function and `b` its frame. -/
structure Inv (P : Program) (lim : Limits) (E : Env) (frame : Nat) (f : Func) (b : Nat)
    (cs : Ccam.State) (s : State) : Prop where
  func : P.funcs[cs.top.fn]? = some f
  top : Top E s b f.regTypes.length cs.top.regs
  wt : WT f cs.top.regs
  stk : Stk P lim E frame s.mem f.retType cs.top.dst cs.rest b
  live : cs.rest.length + 1 ≤ lim.maxDepth
  floor : Floor E lim frame (cs.rest.length + 1) f.regTypes.length b
  used : cs.steps ≤ lim.maxSteps
  gSteps : s.glob .steps = BitVec.ofNat 64 cs.steps
  gMaxSteps : s.glob .maxSteps = BitVec.ofNat 64 lim.maxSteps
  gDepth : s.glob .depth = BitVec.ofNat 64 (cs.rest.length + 1)
  gMaxDepth : s.glob .maxDepth = BitVec.ofNat 64 lim.maxDepth

/-- The states agree and the machine is about to run the instruction CCAM is about to run. -/
def Rel (P : Program) (lim : Limits) (E : Env) (frame : Nat) (cs : Ccam.State) (s : State) : Prop :=
  ∃ f b, Inv P lim E frame f b cs s ∧ Reach f cs.top.pc ∧
    s.pc = instrPos P cs.top.fn f cs.top.pc

/-- The exit stub for each trap a valid program can raise. -/
def stopOf : TrapCode → Option Stop
  | .integerOverflow => some .overflow
  | .divisionByZero => some .divZero
  | .uninitialisedRegister => some .uninitialised
  | .stepLimitExceeded => some .stepLimit
  | .callDepthExceeded => some .callDepth
  | .explicitTrap _ => some .explicit
  | .invalidRegister | .registerTypeMismatch | .invalidProgramCounter => none

/-- What the machine shows for a CCAM outcome: the stub it stops at, and for a normal end the
result in `rax` (0 for `void`). -/
def Shows : Outcome → Stop → Word → Prop
  | .halt v, k, w => k = .halt ∧ w = enc v
  | .haltVoid, k, w => k = .halt ∧ w = 0
  | .trap t _ _, k, _ => stopOf t = some k

def StopsWith (E : Env) (o : Outcome) (s : State) : Prop :=
  ∃ k w, X64.step E s = .stop k w ∧ Shows o k w

/-- The machine follows one CCAM transition. -/
def Follows (P : Program) (lim : Limits) (E : Env) (frame : Nat) (s : State) : Next → Prop
  | .cont cs' => Reaches E s (Rel P lim E frame cs')
  | .done o => Reaches E s (StopsWith E o)

/-- The same for the result of one instruction. -/
def FollowsE (P : Program) (lim : Limits) (E : Env) (frame : Nat) (s : State) :
    Except TrapCode Next → Prop
  | .ok n => Follows P lim E frame s n
  | .error t => ∀ fn pc, Reaches E s (StopsWith E (.trap t fn pc))

/-! ### Facts about the relation -/

theorem Stk.hi {P lim E frame mem} : ∀ {rest ret dst b},
    Stk P lim E frame mem ret dst rest b → b + 16 ≤ E.hi := by
  intro rest
  induction rest with
  | nil => intro ret dst b h; exact Nat.le_of_eq h.1
  | cons g rest ih =>
      intro ret dst b ⟨gf, ra, b', _, hb, _, _, _, _, _, _, _, _, _, _, h⟩
      have := ih h
      omega

theorem FrameRel.same {n regs mem mem' b c} (h : FrameRel n regs mem b) (hc : c + 16 * n ≤ b)
    (hs : SameAbove c mem mem') : FrameRel n regs mem' b := by
  intro r hr
  have h := h r hr
  rw [hs (b - flagDisp n r) (by unfold flagDisp; omega),
    hs (b - valDisp r) (by unfold valDisp; omega)]
  exact h

theorem Stk.same {P lim E frame mem mem'} : ∀ {rest ret dst b},
    Stk P lim E frame mem ret dst rest b → SameAbove b mem mem' →
    Stk P lim E frame mem' ret dst rest b := by
  intro rest
  induction rest with
  | nil => intro ret dst b h hs; exact ⟨h.1, by rw [hs _ (by omega)]; exact h.2.1, h.2.2⟩
  | cons g rest ih =>
      intro ret dst b ⟨gf, ra, b', h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11, h12, h13⟩ hs
      refine ⟨gf, ra, b', h1, h2, ?_, ?_, h5, h6, h7, h8, h9, h10, ?_, h12, ih h13 ?_⟩
      · rw [hs _ (by omega)]; exact h3
      · rw [hs _ (by omega)]; exact h4
      · exact h11.same (c := b) (by omega) hs
      · intro a ha; exact hs a (by omega)

theorem WT.set {f : Func} {regs : RegFile} (h : WT f regs) {d t v} (hd : f.regTypes[d]? = some t)
    (hv : ValOk v t) : WT f (Ccam.setReg regs d v) := by
  intro r w hr
  unfold Ccam.setReg at hr
  split at hr
  · rename_i hrd; subst hrd; cases hr; exact ⟨t, hd, hv⟩
  · exact h r w hr

theorem lt_of_get {α : Type} {l : List α} {i : Nat} {a : α} (h : l[i]? = some a) : i < l.length :=
  (List.getElem?_eq_some_iff.mp h).1

theorem writeReg_ok {f : Func} {regs : RegFile} {d t v} (hd : f.regTypes[d]? = some t)
    (hv : ValOk v t) : Ccam.writeReg f regs d v = .ok (Ccam.setReg regs d v) := by
  simp [Ccam.writeReg, hd, hv]

theorem readReg_some {f : Func} {regs : RegFile} {r t v} (hr : f.regTypes[r]? = some t)
    (hv : regs r = some v) : Ccam.readReg f regs r = .ok v := by
  simp [Ccam.readReg, lt_of_get hr, hv]

theorem readReg_none {f : Func} {regs : RegFile} {r t} (hr : f.regTypes[r]? = some t)
    (hv : regs r = none) : Ccam.readReg f regs r = .error .uninitialisedRegister := by
  simp [Ccam.readReg, lt_of_get hr, hv]

/-- A declared int register is uninitialised or holds an int in range. -/
theorem int_reg {f : Func} {regs : RegFile} (h : WT f regs) {r} (hr : f.regTypes[r]? = some .int) :
    regs r = none ∨ ∃ x, regs r = some (.int x) ∧ InRange x := by
  cases hv : regs r with
  | none => exact .inl rfl
  | some v =>
      obtain ⟨t, ht, hok⟩ := h r v hv
      rw [hr] at ht; cases ht
      cases v with
      | int x => exact .inr ⟨x, rfl, hok⟩
      | bool b => exact hok.elim

theorem bool_reg {f : Func} {regs : RegFile} (h : WT f regs) {r} (hr : f.regTypes[r]? = some .bool) :
    regs r = none ∨ ∃ b, regs r = some (.bool b) := by
  cases hv : regs r with
  | none => exact .inl rfl
  | some v =>
      obtain ⟨t, ht, hok⟩ := h r v hv
      rw [hr] at ht; cases ht
      cases v with
      | int x => exact hok.elim
      | bool b => exact .inr ⟨b, rfl⟩

/-- A state at an exit stub stops there. -/
theorem stub {P : Program} {E : Env} (hE : E.code = compile P) {s : State} {k : Stop}
    (hk : (startCode (funcPos P P.entry))[s.pc]? = some (.stop k)) {o : Outcome}
    (ho : Shows o k (s.regs .rax)) : StopsWith E o s := by
  refine ⟨k, s.regs .rax, ?_, ho⟩
  have := at_start P s.pc _ hk
  rw [Nat.zero_add] at this
  simp [X64.step, hE, this, X64.exec]

/-! ### Signed arithmetic on encoded values -/

theorem enc_int_toInt {x : Int} (h : InRange x) : (enc (.int x)).toInt = x :=
  X64.toInt_ofInt h.1 h.2

theorem overflow_ofInt (x : Int) :
    X64.overflow x (BitVec.ofInt 64 x) = decide (¬ InRange x) := by
  unfold X64.overflow
  by_cases h : InRange x
  · simp [h, X64.toInt_ofInt h.1 h.2]
  · rw [decide_eq_true h, decide_eq_true (X64.toInt_ofInt_ne h)]

end CapstanVerification.Compiler
