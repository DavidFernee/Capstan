import CapstanVerification.Compiler.Relation
import CapstanVerification.Compiler.Direct.Layout
import CapstanVerification.Compiler.Direct.Record

/-!
The relation between a CCAM state and a state of the byte machine.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word Flags Cond upd evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

/-- The backend's depth limit is `CCAM_DIRECT_CALL_DEPTH`. -/
def limits (o : Options) : Limits := ⟨o.budget, 16⟩

/-- `frame_slots * 8` -/
def frameBytes (P : Program) : Nat := slots P * 8

/-- Everything that stays the same while the program runs. -/
structure Setup (P : Program) (o : Options) (E : Env) : Prop where
  valid : Valid P
  taken : Taken P o
  base : E.base = 4194304
  image : E.image = elf P o
  small : E.hi < 2 ^ 64
  apart : E.base + E.image.length ≤ E.lo ∨ E.hi ≤ E.base

/-- The initialised registers are in the frame at `b`. -/
def InFrame (P : Program) (n : Nat) (regs : RegFile) (mem : Nat → Byte) (b : Nat) : Prop :=
  ∀ r v, regs r = some v → r < n → rd64 mem (b + (off P + r) * 8) = enc v

/-- An unwritten register is one that no path may read. `dst` is about to be written. -/
def Blank (f : Func) (regs : RegFile) (dst : Option Nat) (pc : Nat) : Prop :=
  ∀ r, r < f.regTypes.length → regs r = none → dst ≠ some r → f.paramCount ≤ r ∧ Unset f r pc

/-- The code after a call. -/
def afterCall (P : Program) (dst : Option Nat) : List Byte :=
  bytes [65, 255, 200] ++ (adjust false (frameBytes P) ++
    match dst with | some d => slot false 0 (off P + d) | none => [])

/-- The frames above the one at `b`, which returns a `ret` to `dst`. -/
def Stk (P : Program) (o : Options) (E : Env) (mem : Nat → Byte) :
    Option Ty → Option Nat → List Frame → Nat → Prop
  | ret, _, [], b => b + frameBytes P + 8 * off P ≤ E.hi ∧ ret ≠ some .bool
  | ret, dst, g :: rest, b => ∃ gf ra r,
      P.funcs[g.fn]? = some gf ∧ rd64 mem b = BitVec.ofNat 64 ra ∧ ra < 2 ^ 29 ∧
      Here E ra (afterCall P dst ++ r) ∧
      ra + (afterCall P dst).length = addr P o (.instr g.fn g.pc) ∧
      DstOk gf dst ret ∧ WT gf g.regs ∧ Reach gf g.pc ∧ Blank gf g.regs dst g.pc ∧
      InFrame P gf.regTypes.length g.regs mem (b + 8 + frameBytes P) ∧
      (g.fn = P.entry ↔ rest = []) ∧
      Stk P o E mem gf.retType g.dst rest (b + 8 + frameBytes P)

/-- The room below a frame with `depth` frames live: for the calls that may follow, and for a
result record. -/
def Floor (P : Program) (E : Env) (depth b : Nat) : Prop :=
  E.lo + 1136 + (if calls P then (16 - depth) * (frameBytes P + 8) else 0) ≤ b

/-- Everything but the program counter: `f` is the active function and `b` its frame. `steps` is
the number of steps charged to the budget so far. -/
structure Inv (P : Program) (o : Options) (E : Env) (f : Func) (b : Nat) (cs : Ccam.State)
    (s : State) : Prop where
  func : P.funcs[cs.top.fn]? = some f
  sp : s.regs .rsp = BitVec.ofNat 64 b
  regs : InFrame P f.regTypes.length cs.top.regs s.mem b
  wt : WT f cs.top.regs
  stk : Stk P o E s.mem f.retType cs.top.dst cs.rest b
  live : cs.rest.length + 1 ≤ 16
  floor : Floor P E (cs.rest.length + 1) b
  entry : cs.top.fn = P.entry ↔ cs.rest = []
  calls : cs.rest ≠ [] → calls P = true
  used : cs.steps ≤ o.budget
  fuel : s.regs .r9 = BitVec.ofNat 64 (o.budget - cs.steps)
  depth : Direct.calls P = true → s.regs .r8 = BitVec.ofNat 64 (cs.rest.length + 1)
  fresh : s.out = []

/-- The states agree and the machine is about to run the instruction CCAM is about to run. -/
def Rel (P : Program) (o : Options) (E : Env) (cs : Ccam.State) (s : State) : Prop :=
  ∃ f b, Inv P o E f b cs s ∧ Reach f cs.top.pc ∧ Blank f cs.top.regs none cs.top.pc ∧
    s.rip = addr P o (.instr cs.top.fn cs.top.pc)

/-- The next step ends the process as `out` after `steps` says. -/
def EndsAs (P : Program) (o : Options) (E : Env) (out : Outcome) (steps : Nat) (s : State) : Prop :=
  ∃ st w, step E s = .exit st w ∧ Shows P o E.answer out steps st w

/-- The machine follows one CCAM transition that has charged `steps` in all. -/
def Follows (P : Program) (o : Options) (E : Env) (steps : Nat) (s : State) : Next → Prop
  | .cont cs' => Reaches E (Rel P o E cs') s
  | .done out => Reaches E (EndsAs P o E out steps) s

/-- The same for the result of one instruction at `pc` of function `fn`. -/
def FollowsE (P : Program) (o : Options) (E : Env) (steps fn pc : Nat) (s : State) :
    Except TrapCode Next → Prop
  | .ok n => Follows P o E steps s n
  | .error t => Reaches E (EndsAs P o E (.trap t fn pc) steps) s

variable {P : Program} {o : Options} {E : Env} {f : Func} {b : Nat} {cs : Ccam.State} {s : State}

/-! ### Facts about the relation -/

theorem slots_ge : ∀ {l : List Func} {n : Nat} {f : Func}, f ∈ l ∨ f.regTypes.length ≤ n →
    f.regTypes.length ≤ l.foldl (fun n f => max n f.regTypes.length) n := by
  intro l
  induction l with
  | nil => intro n f h; exact h.resolve_left (by simp)
  | cons g l ih =>
      intro n f h
      refine ih ?_
      rcases h with h | h
      · rcases List.mem_cons.mp h with rfl | h
        · exact .inr (Nat.le_max_right ..)
        · exact .inl h
      · exact .inr (Nat.le_trans h (Nat.le_max_left ..))

theorem slots_le : ∀ {l : List Func} {n m : Nat}, n ≤ m → (∀ f ∈ l, f.regTypes.length ≤ m) →
    l.foldl (fun n f => max n f.regTypes.length) n ≤ m := by
  intro l
  induction l with
  | nil => intro n m h _; exact h
  | cons g l ih =>
      intro n m h h'
      exact ih (Nat.max_le.mpr ⟨h, h' g (by simp)⟩) fun f hf => h' f (by simp [hf])

theorem le_slots {k : Nat} (h : P.funcs[k]? = some f) : f.regTypes.length ≤ slots P :=
  slots_ge (.inl (List.mem_of_getElem? h))

theorem Setup.slots (H : Setup P o E) : Direct.slots P ≤ if Direct.calls P then 15 else 256 :=
  slots_le (Nat.zero_le _) H.taken.regs

theorem off_le : off P ≤ 1 := by unfold off; split <;> omega

theorem Setup.slots' (H : Setup P o E) : Direct.slots P ≤ 256 := by
  have := H.slots; split at this <;> omega

theorem Stk.hi {mem} : ∀ {rest ret dst b}, Stk P o E mem ret dst rest b →
    (rest ≠ [] → Direct.calls P = true) → b + frameBytes P + 8 * off P ≤ E.hi := by
  intro rest
  induction rest with
  | nil => intro ret dst b h _; exact h.1
  | cons g rest ih =>
      intro ret dst b ⟨gf, ra, r, _, _, _, _, _, _, _, _, _, _, _, h⟩ hc
      have := ih h (fun _ => hc (by simp))
      omega

theorem Inv.hi (h : Inv P o E f b cs s) : b + frameBytes P + 8 * off P ≤ E.hi := h.stk.hi h.calls

/-- What a block may change in memory: nothing at or above `b`. -/
def SameAbove (b : Nat) (m m' : Nat → Byte) : Prop := ∀ a, b ≤ a → m' a = m a

theorem InFrame.same {n regs mem mem' b c} (h : InFrame P n regs mem b) (hc : c ≤ b)
    (hs : SameAbove c mem mem') : InFrame P n regs mem' b := by
  intro r v hv hr
  rw [rd64_congr fun x hx _ => hs x (by omega)]
  exact h r v hv hr

theorem Stk.same {mem mem'} : ∀ {rest ret dst b}, Stk P o E mem ret dst rest b →
    SameAbove b mem mem' → Stk P o E mem' ret dst rest b := by
  intro rest
  induction rest with
  | nil => intro ret dst b h _; exact h
  | cons g rest ih =>
      intro ret dst b ⟨gf, ra, r, h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11, h12⟩ hs
      refine ⟨gf, ra, r, h1, ?_, h3, h4, h5, h6, h7, h8, h9, h10.same (c := b) (by omega) hs, h11,
        ih h12 fun a ha => hs a (by omega)⟩
      rw [rd64_congr fun x hx _ => hs x hx]
      exact h2

/-- The slots of a frame are above its return address, and the frames above it start past its slots. -/
theorem Stk.slot {mem} {rest : List Frame} {ret dst b} {r : Nat} {w : Word}
    (h : Stk P o E mem ret dst rest b) (hc : rest ≠ [] → Direct.calls P = true) (hr : r < Direct.slots P) :
    Stk P o E (wr mem (b + (off P + r) * 8) 8 w) ret dst rest b := by
  cases rest with
  | nil => exact h
  | cons g rest =>
      have ho : off P = 1 := by simp [off, hc (by simp)]
      obtain ⟨gf, ra, t, h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11, h12⟩ := h
      have hs : SameAbove (b + 8 + frameBytes P) mem (wr mem (b + (off P + r) * 8) 8 w) := by
        intro a ha
        exact wr_out (by unfold frameBytes at ha; omega)
      refine ⟨gf, ra, t, h1, ?_, h3, h4, h5, h6, h7, h8, h9, h10.same (Nat.le_refl _) hs, h11,
        h12.same hs⟩
      rw [rd64_other (by omega)]
      exact h2

theorem InFrame.set {n regs mem b} (h : InFrame P n regs mem b) {d : Nat} (v : Val) :
    InFrame P n (Ccam.setReg regs d v) (wr mem (b + (off P + d) * 8) 8 (enc v)) b := by
  intro r w hw hr
  unfold Ccam.setReg at hw
  split at hw
  · rename_i hrd; subst hrd; cases hw; exact rd64_same
  · rw [rd64_other (by omega)]
    exact h r w hw hr

/-- The relation survives any change to registers other than `rsp`, `r8` and `r9`. -/
theorem Inv.keep (h : Inv P o E f b cs s) {t : State} (h1 : t.regs .rsp = s.regs .rsp)
    (h2 : t.regs .r8 = s.regs .r8) (h3 : t.regs .r9 = s.regs .r9) (h4 : t.mem = s.mem)
    (h5 : t.out = s.out) : Inv P o E f b cs t :=
  ⟨h.func, h1.trans h.sp, h4 ▸ h.regs, h.wt, h4 ▸ h.stk, h.live, h.floor, h.entry, h.calls, h.used,
    h3.trans h.fuel, fun e => h2.trans (h.depth e), h5.trans h.fresh⟩

/-! ### Traps -/

theorem Follows.of {steps : Nat} {s t : State} {n : Next}
    (h : ∀ Q, Reaches E Q t → Reaches E Q s) (ht : Follows P o E steps t n) :
    Follows P o E steps s n := by
  cases n <;> exact h _ ht

/-- Ending with a record. -/
theorem record_sim {k : Kind} {v : Word} {n pc : Nat} {out : Outcome} {r : List Byte}
    (H : Setup P o E)
    (hsp : s.regs .rsp = BitVec.ofNat 64 b) (hlo : E.lo + 1136 ≤ b) (hhi : b ≤ E.hi)
    (h9 : s.regs .r9 = BitVec.ofNat 64 (o.budget - n)) (hn : n ≤ o.budget)
    (hk : (template k).length ≤ 1136) (hv : k = .value → s.regs .rax = v)
    (hp : (∃ c f n d, k = .trap c f n d) → s.regs .r10 = BitVec.ofNat 64 pc)
    (hs : s.rip < 2 ^ 29) (ho : s.out = []) (hr : o.record = true)
    (hw : shown P o out n = some (filled v n pc k, 0))
    (h : Here E s.rip (writeRecord o.budget k ++ r)) : Reaches E (EndsAs P o E out n) s := by
  refine (x_record (v := v) (pc := pc) hsp h9 H.taken.budget hn hk hv hp hlo hhi H.small H.apart hs ho h).bind
    fun t ⟨st, w, h1, h2⟩ => .here ⟨st, w, h1, _, _, hw, ?_⟩
  have hl := filled_length v n pc k
  have hne : filled v n pc k ≠ [] := by
    intro e
    rw [e] at hl
    cases k <;> simp only [template, record_length, List.length_nil] at hl <;> omega
  rw [hl]
  rcases h2 with ⟨h2, h3, h4⟩ | ⟨h2, h3⟩
  · exact .inl ⟨.inr h2, h3, h4⟩
  · exact .inr ⟨⟨hne, h2⟩, by rw [h3, failure, hr]; rfl⟩

/-- The code of a trap. -/
theorem trap_sim {t : TrapCode} {n k pc c st : Nat} {g : Func} {r : List Byte} (H : Setup P o E)
    (hf : P.funcs[k]? = some g)
    (hsp : s.regs .rsp = BitVec.ofNat 64 b) (hlo : E.lo + 1136 ≤ b) (hhi : b ≤ E.hi)
    (h9 : s.regs .r9 = BitVec.ofNat 64 (o.budget - n)) (hn : n ≤ o.budget)
    (h10 : o.record = true → s.regs .r10 = BitVec.ofNat 64 pc)
    (hs : s.rip < 2 ^ 29) (ho : s.out = [])
    (ht : trapCode t = some (c, st)) (hst : st < 256) (hd : (detail t).length ≤ 64)
    (h : Here E s.rip (trapEnd o c k st g.name (detail t) ++ r)) :
    Reaches E (EndsAs P o E (.trap t k pc) n) s := by
  have hname := H.taken.names g (List.mem_of_getElem? hf)
  unfold trapEnd at h
  cases hr : o.record with
  | true =>
      rw [hr, if_pos rfl] at h
      refine record_sim (v := 0) (pc := pc) H hsp hlo hhi h9 hn ?_ (fun e => by cases e)
        (fun _ => h10 hr) hs ho hr ?_ h
      · simp only [template, record_length]; omega
      · simp only [shown, hr, ht, Option.map_some', filled, nameOf, hf, Option.getD_some]
  | false =>
      rw [hr, if_neg (by simp)] at h
      refine (x_exit_status (by omega) ho h).bind fun t' h' => .here ⟨_, _, h', [], _, ?_, .inl ⟨.inl rfl, rfl, rfl⟩⟩
      simp only [shown, hr, ht, Option.map_some']

/-- A jump to one of the four trap exits. -/
theorem exit_sim {t : TrapCode} {n k pc : Nat} {g : Func} (H : Setup P o E) (w : Fin 4)
    (hf : P.funcs[k]? = some g)
    (hsp : s.regs .rsp = BitVec.ofNat 64 b) (hlo : E.lo + 1136 ≤ b) (hhi : b ≤ E.hi)
    (h9 : s.regs .r9 = BitVec.ofNat 64 (o.budget - n)) (hn : n ≤ o.budget)
    (h10 : o.record = true → s.regs .r10 = BitVec.ofNat 64 pc) (ho : s.out = [])
    (ht : (w = 0 ∧ t = .integerOverflow) ∨ (w = 1 ∧ t = .divisionByZero) ∨
      (w = 2 ∧ t = .stepLimitExceeded) ∨ (w = 3 ∧ t = .callDepthExceeded))
    (hs : s.rip = addr P o (.trap k w)) : Reaches E (EndsAs P o E (.trap t k pc) n) s := by
  have h := at_exit H.base H.image hf w
  have hlt := trap_lt H.base H.image H.taken.code hf w
  rw [← hs] at h hlt
  rcases ht with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;>
    exact trap_sim H hf hsp hlo hhi h9 hn h10 hlt ho rfl (by decide) (by decide) h

theorem Inv.lo (h : Inv P o E f b cs s) : E.lo + 1136 ≤ b := by
  have := h.floor; unfold Floor at this; omega

/-- The same from the relation. -/
theorem Inv.trap (H : Setup P o E) (h : Inv P o E f b cs s) {t : TrapCode} {pc : Nat} (w : Fin 4)
    (h10 : o.record = true → s.regs .r10 = BitVec.ofNat 64 pc)
    (ht : (w = 0 ∧ t = .integerOverflow) ∨ (w = 1 ∧ t = .divisionByZero) ∨
      (w = 2 ∧ t = .stepLimitExceeded) ∨ (w = 3 ∧ t = .callDepthExceeded))
    (hs : s.rip = addr P o (.trap cs.top.fn w)) :
    Reaches E (EndsAs P o E (.trap t cs.top.fn pc) cs.steps) s := by
  have := h.hi
  exact exit_sim H w h.func h.sp h.lo (by omega) h.fuel h.used h10 h.fresh ht hs

end CapstanVerification.Compiler.Direct
