import CapstanVerification.Source.Trap

/-!
How the evaluator's heap holds a program and a call stack, and which changes leave them as they are.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-! ### Objects a step never changes -/

/-- `o` at `a` stays as it is: every list but the list of frames at `fl`, and the objects that make
up the program and the memory manager. -/
def Fixed (fl a : Nat) : Obj → Prop
  | .list _ => a ≠ fl
  | .struct n _ => n = "CCAMFunction" ∨ n = "CCAMInstruction" ∨ n = "CCAMCallSite" ∨
      n = "CCAMMemManager"
  | .map _ => False

def Keeps (fl : Nat) (h h' : Heap) : Prop :=
  ∀ a o, h[a]? = some o → Fixed fl a o → h'[a]? = some o

theorem Later.keeps {fl : Nat} {h h' : Heap} {M : Nat → Prop} (L : Later h h' M)
    (H : ∀ a o, M a → h[a]? = some o → ¬Fixed fl a o) : Keeps fl h h' := fun a o ha hf => by
  rw [L.2 a (lt_of_holds ha) fun hm => H a o hm ha hf, ha]

theorem Keeps.trans {fl h h' h''} (H : Keeps fl h h') (H' : Keeps fl h' h'') : Keeps fl h h'' :=
  fun a o ha hf => H' a o (H a o ha hf) hf

theorem keeps_append (fl : Nat) (h l : Heap) : Keeps fl h (h ++ l) := fun _ _ ha _ => holds_append ha l

/-! ### The program -/

def retCode : Option Ty → Int
  | some .int => 1
  | some .bool => 2
  | none => 3

/-- The call site at `a` for a call instruction. -/
def SiteAt (h : Heap) (fl a : Nat) (dst : Option Nat) (callee : Nat) (args : List Nat) : Prop :=
  ∃ (ii dd : Int) (ar : Nat), h[a]? = some (.struct "CCAMCallSite"
      [("instruction_index", .int ii), ("callee_index", .int callee), ("argument_registers", .ref ar),
       ("destination_register", .int dd), ("has_destination", .bool dst.isSome)]) ∧
    (∀ d, dst = some d → dd = d) ∧ ar ≠ fl ∧ h[ar]? = some (.list (args.map fun r : Nat => .int r))

/-- The function at `a`, with its row `lk` of the table that finds call sites. -/
structure FuncAt (h : Heap) (fl a lk rt ci cs : Nat) (pc : Int) (lks ss : List Val)
    (f : Compiler.Ccam.Func) : Prop where
  obj : h[a]? = some (.struct "CCAMFunction"
    [("name", .str f.name), ("register_types", .ref rt), ("parameter_count", .int pc),
     ("return_type", .int (retCode f.retType)), ("instructions", .ref ci), ("call_sites", .ref cs)])
  types : h[rt]? = some (.list (f.regTypes.map fun t => .int (tyCode t)))
  code : CodeAt h ci f.code
  sites : h[cs]? = some (.list ss)
  row : h[lk]? = some (.list lks)
  call : ∀ (pc : Nat) dst callee args, f.code[pc]? = some (.call dst callee args) →
    ∃ k sa : Nat, lks[pc]? = some (.int k) ∧ ss[k]? = some (.ref sa) ∧ SiteAt h fl sa dst callee args
  others : rt ≠ fl ∧ ci ≠ fl ∧ cs ≠ fl ∧ lk ≠ fl
  small : (f.code.length : Int) ≤ intMax ∧ (f.regTypes.length : Int) ≤ intMax

structure ProgAt (h : Heap) (fl functions lookup : Nat) (P : Compiler.Ccam.Program) : Prop where
  lists : ∃ fas las : List Nat, h[functions]? = some (.list (fas.map .ref)) ∧
    h[lookup]? = some (.list (las.map .ref)) ∧
    ∀ (i : Nat) f, P.funcs[i]? = some f → ∃ (a lk rt ci cs : Nat) (pc : Int) (lks ss : List Val), fas[i]? = some a ∧ las[i]? = some lk ∧
      FuncAt h fl a lk rt ci cs pc lks ss f
  others : functions ≠ fl ∧ lookup ≠ fl

theorem CodeAt.keep {fl h h' p code} (K : Keeps fl h h') (hp : p ≠ fl) (H : CodeAt h p code) :
    CodeAt h' p code := by
  obtain ⟨is, h1, h2, h3⟩ := H
  refine ⟨is, K _ _ h1 hp, h2, fun k a i ha hi => ?_⟩
  obtain ⟨fs, e, hf⟩ := h3 k a i ha hi
  exact ⟨fs, K _ _ e (by simp [Fixed]), hf⟩

theorem SiteAt.keep {fl h h' a dst callee args} (K : Keeps fl h h') (H : SiteAt h fl a dst callee args) :
    SiteAt h' fl a dst callee args := by
  obtain ⟨ii, dd, ar, h1, h2, h3, h4⟩ := H
  exact ⟨ii, dd, ar, K _ _ h1 (by simp [Fixed]), h2, h3, K _ _ h4 h3⟩

theorem FuncAt.keep {fl h h' a lk rt ci cs pc lks ss f} (K : Keeps fl h h')
    (H : FuncAt h fl a lk rt ci cs pc lks ss f) : FuncAt h' fl a lk rt ci cs pc lks ss f where
  obj := K _ _ H.obj (by simp [Fixed])
  types := K _ _ H.types H.others.1
  code := H.code.keep K H.others.2.1
  sites := K _ _ H.sites H.others.2.2.1
  row := K _ _ H.row H.others.2.2.2
  call := fun pc dst callee args hc => by
    obtain ⟨k, sa, h1, h2, h3⟩ := H.call pc dst callee args hc
    exact ⟨k, sa, h1, h2, h3.keep K⟩
  others := H.others
  small := H.small

theorem ProgAt.keep {fl h h' fs lk P} (K : Keeps fl h h') (H : ProgAt h fl fs lk P) :
    ProgAt h' fl fs lk P := by
  obtain ⟨⟨fas, las, h1, h2, h3⟩, h4⟩ := H
  refine ⟨⟨fas, las, K _ _ h1 h4.1, K _ _ h2 h4.2, fun i f hf => ?_⟩, h4⟩
  obtain ⟨a, l, rt, ci, cs, pc, lks, ss, e1, e2, e3⟩ := h3 i f hf
  exact ⟨a, l, rt, ci, cs, pc, lks, ss, e1, e2, e3.keep K⟩

theorem MemAt.keep {fl h h' a rl next maxR maxC} (K : Keeps fl h h') (hr : rl ≠ fl)
    (H : MemAt h a rl next maxR maxC) : MemAt h' a rl next maxR maxC :=
  ⟨K _ _ H.manager (by simp [Fixed]), K _ _ H.regions hr, H.limits⟩

/-! ### The call stack -/

def frameObj (id : Int) (fr : Frame) (r : Nat) (dd : Int) : Obj := .struct "CCAMFrame"
  [("frame_id", .int id), ("function_index", .int fr.fn), ("pc", .int fr.pc), ("registers", .ref r),
   ("caller_destination", .int dd), ("caller_has_destination", .bool fr.dst.isSome)]

/-- The frame `fr` at `a`; its registers are the objects `as`. -/
structure FrameAt (h : Heap) (fl : Nat) (P : Compiler.Ccam.Program) (a : Nat) (as : List Nat)
    (fr : Frame) (f : Compiler.Ccam.Func) (id : Int) (r : Nat) (dd : Int) : Prop where
  func : P.funcs[fr.fn]? = some f
  obj : h[a]? = some (frameObj id fr r dd)
  regs : RegsAt h r as f.regTypes fr.regs
  dest : ∀ d, fr.dst = some d → dd = d
  other : r ≠ fl
  pos : 0 < id

/-- The frames `L`, oldest first, are at the addresses `A`; the registers of frame `k` are `as k`. No
two frames share an object. -/
structure Stack (h : Heap) (fl : Nat) (P : Compiler.Ccam.Program) (A : List Nat)
    (as : Nat → List Nat) (L : List Frame) : Prop where
  frames : ∀ k fr, L[k]? = some fr → ∃ a f id r dd, A[k]? = some a ∧ FrameAt h fl P a (as k) fr f id r dd
  apart : ∀ j k a b, j < k → k < L.length → A[j]? = some a → A[k]? = some b →
    a ≠ b ∧ ∀ x ∈ as j, x ∉ as k

/-- A frame none of whose objects is in `M` stays. -/
theorem FrameAt.keep {h h' : Heap} {fl P a as fr f id r dd} {M : Nat → Prop} (L : Later h h' M)
    (H : FrameAt h fl P a as fr f id r dd) (h1 : ¬M a) (h2 : ¬M r) (h3 : ∀ x ∈ as, ¬M x) :
    FrameAt h' fl P a as fr f id r dd := by
  have key : ∀ b o, h[b]? = some o → ¬M b → h'[b]? = some o := fun b o hb hm => by
    rw [L.2 b (lt_of_holds hb) hm, hb]
  exact ⟨H.func, key _ _ H.obj h1, ⟨key _ _ H.regs.list h2, H.regs.length, fun i b t hb ht =>
    key _ _ (H.regs.holds i b t hb ht) (h3 b (List.mem_of_getElem? hb)), H.regs.typed,
    H.regs.distinct⟩, H.dest, H.other, H.pos⟩

theorem Stack.init {h fl P A as L x} (H : Stack h fl P A as (L ++ [x])) : Stack h fl P A as L :=
  ⟨fun k fr hk => H.frames k fr (by
      rw [List.getElem?_append_left (List.getElem?_eq_some_iff.1 hk).1]; exact hk),
    fun j k a b hj hk ha hb => H.apart j k a b hj (by simp; omega) ha hb⟩

theorem Stack.last {h fl P A as L x} (H : Stack h fl P A as (L ++ [x])) :
    ∃ a f id r dd, A[L.length]? = some a ∧ FrameAt h fl P a (as L.length) x f id r dd :=
  H.frames L.length x (by simp)

/-- Kinds of object: a register is a `CCAMRegister`. -/
theorem RegsAt.kind {h r as ts regs} (H : RegsAt h r as ts regs) {x : Nat} (hx : x ∈ as) :
    ∃ fs, h[x]? = some (.struct "CCAMRegister" fs) := by
  obtain ⟨i, hi⟩ := List.mem_iff_getElem?.1 hx
  have hi' : i < ts.length := H.length ▸ (List.getElem?_eq_some_iff.1 hi).1
  exact ⟨_, H.holds i x ts[i] hi (by simp [hi'])⟩

/-- What a step may change: the machine at `m`, the list of frames, the frame object `t`, and the
registers `ts`. -/
def Touched (m fl t : Nat) (ts : List Nat) (a : Nat) : Prop := a = m ∨ a = fl ∨ a = t ∨ a ∈ ts

/-- The frames that do not share an object with frame `t` stay when that frame changes. -/
theorem Stack.keep {h h' : Heap} {fl P A as L} {m t : Nat} {ts : List Nat} {M : MachineRec} {id fr r dd}
    {xs : List Val} (H : Stack h fl P A as L) (hm : h[m]? = some M.obj) (hfl : h[fl]? = some (.list xs))
    (ht : h[t]? = some (frameObj id fr r dd)) (hts : ∀ x ∈ ts, ∃ fs, h[x]? = some (.struct "CCAMRegister" fs))
    (L' : Later h h' (Touched m fl t ts))
    (hd : ∀ k a, k < L.length → A[k]? = some a → a ≠ t ∧ ∀ x ∈ as k, x ∉ ts) :
    Stack h' fl P A as L := by
  refine ⟨fun k fr' hk => ?_, H.apart⟩
  obtain ⟨a, f, id', r', dd', ha, F⟩ := H.frames k fr' hk
  have hk' := (List.getElem?_eq_some_iff.1 hk).1
  obtain ⟨d1, d2⟩ := hd k a hk' ha
  refine ⟨a, f, id', r', dd', ha, F.keep L' ?_ ?_ ?_⟩
  · have := F.obj
    rintro (rfl | rfl | rfl | hx)
    · simp [hm, MachineRec.obj, frameObj] at this
    · simp [hfl, frameObj] at this
    · exact d1 rfl
    · obtain ⟨fs, e⟩ := hts _ hx; simp [e, frameObj] at this
  · have := F.regs.list
    rintro (rfl | rfl | rfl | hx)
    · simp [hm, MachineRec.obj] at this
    · exact F.other rfl
    · simp [ht, frameObj] at this
    · obtain ⟨fs, e⟩ := hts _ hx; simp [e] at this
  · intro x hx
    obtain ⟨fs, e⟩ := F.regs.kind hx
    rintro (rfl | rfl | rfl | hx')
    · simp [hm, MachineRec.obj] at e
    · simp [hfl] at e
    · simp [ht, frameObj] at e
    · exact d2 x hx hx'

theorem Stack.snoc {h : Heap} {fl P A A' as as' L} {a : Nat} {fr f id r dd}
    (H : Stack h fl P A as L) (hA : ∀ k, k < L.length → A'[k]? = A[k]?)
    (has : ∀ k, k < L.length → as' k = as k) (ha : A'[L.length]? = some a)
    (F : FrameAt h fl P a (as' L.length) fr f id r dd)
    (hd : ∀ k b, k < L.length → A[k]? = some b → b ≠ a ∧ ∀ x ∈ as k, x ∉ as' L.length) :
    Stack h fl P A' as' (L ++ [fr]) := by
  constructor
  · intro k fr' hk
    by_cases h1 : k < L.length
    · rw [List.getElem?_append_left h1] at hk
      rw [hA k h1, has k h1]; exact H.frames k fr' hk
    · have h2 : k = L.length := by
        have := (List.getElem?_eq_some_iff.1 hk).1; simp at this; omega
      subst h2
      obtain rfl : fr = fr' := by simpa using hk
      exact ⟨a, f, id, r, dd, ha, F⟩
  · intro j k b c hj hk hb hc
    simp at hk
    by_cases h1 : k < L.length
    · rw [hA k h1] at hc; rw [hA j (by omega)] at hb
      rw [has k h1, has j (by omega)]
      exact H.apart j k b c hj h1 hb hc
    · obtain rfl : k = L.length := by omega
      rw [hA j hj] at hb
      obtain rfl : a = c := by simpa [ha] using hc
      rw [has j hj]; exact hd j b hj hb

/-- The frame below the last is apart from it. -/
theorem Stack.last_apart {h fl P A as L x a} (H : Stack h fl P A as (L ++ [x]))
    (ha : A[L.length]? = some a) : ∀ k b, k < L.length → A[k]? = some b →
      b ≠ a ∧ ∀ y ∈ as k, y ∉ as L.length :=
  fun k b hk hb => H.apart k L.length b a hk (by simp) hb ha

theorem Stack.ids {h fl P A as L} (H : Stack h fl P A as L)
    (hl : h[fl]? = some (.list (A.map .ref))) (hn : L.length ≤ A.length) :
    FrameIds h fl L.length := by
  refine ⟨_, hl, by simpa using hn, fun k hk => ?_⟩
  obtain ⟨a, f, id, r, dd, ha, F⟩ := H.frames k L[k] (by simp [hk])
  exact ⟨a, _, id, by simp [ha], F.obj, by simp [get], F.pos⟩

end CapstanVerification.Source
