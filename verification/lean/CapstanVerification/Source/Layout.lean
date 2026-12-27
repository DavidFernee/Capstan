import CapstanVerification.Compiler.Correct
import CapstanVerification.Source.Run

/-!
A heap that holds a program ready to run, and what the evaluator then does with every valid program.

`layout P lim` is written in Lean, so there is such a heap for every valid program. `Create.lean` proves
that a machine which the evaluator's own `ccam_call_machine_create` accepts also stands for the model's
first state.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-! ### Putting a program in the heap -/

structure Fields where
  op : Int
  dst : Nat := 0
  lhs : Nat := 0
  rhs : Nat := 0
  src : Nat := 0
  target : Nat := 0
  ifTrue : Nat := 0
  ifFalse : Nat := 0
  value : Int := 0
  bool : Bool := false
  reason : String := ""

def arithCode : ArithOp → Int
  | .add => 3 | .sub => 4 | .mul => 5 | .div => 6 | .rem => 7

def cmpCode : CmpOp → Int
  | .eq => 8 | .lt => 9

def fieldsOf : Instr → Fields
  | .constI d x => { op := 1, dst := d, value := x }
  | .constB d b => { op := 2, dst := d, bool := b }
  | .move d r => { op := 16, dst := d, src := r }
  | .arith op d l r => { op := arithCode op, dst := d, lhs := l, rhs := r }
  | .cmp op d l r => { op := cmpCode op, dst := d, lhs := l, rhs := r }
  | .notB d r => { op := 10, dst := d, lhs := r }
  | .jump t => { op := 11, target := t }
  | .branch c t e => { op := 12, lhs := c, ifTrue := t, ifFalse := e }
  | .call .. => { op := 17 }
  | .ret r => { op := 13, lhs := r }
  | .retVoid => { op := 14 }
  | .trap reason => { op := 15, reason }

/-- The fields of the `CCAMInstruction`; `bytes` is its empty list of bytes. -/
def Fields.list (f : Fields) (bytes : Nat) : List (String × Val) :=
  [("op", .int f.op), ("dst", .int f.dst), ("lhs", .int f.lhs), ("rhs", .int f.rhs),
   ("src", .int f.src), ("target", .int f.target), ("if_true", .int f.ifTrue),
   ("if_false", .int f.ifFalse), ("int_value", .int f.value), ("bool_value", .bool f.bool),
   ("reason", .str f.reason), ("byte_data", .ref bytes)]

/-- Put each element of a list, first to last; the addresses are in the same order. -/
def putAll {α : Type} (put : α → Heap → Heap × Nat) : List α → Heap → Heap × List Nat
  | [], h => (h, [])
  | x :: xs, h =>
    let r := put x h
    let rs := putAll put xs r.1
    (rs.1, r.2 :: rs.2)

def putInstr (i : Instr) (h : Heap) : Heap × Nat :=
  (h ++ [.list [], .struct "CCAMInstruction" ((fieldsOf i).list h.length)], h.length + 1)

/-- The call sites of `code`, whose first instruction is at `pc`, and the row that finds them, whose first
site has the index `k`. -/
def putSites : List Instr → (pc k : Nat) → Heap → Heap × List Nat × List Int
  | [], _, _, h => (h, [], [])
  | .call dst callee args :: code, pc, k, h =>
    let h' := h ++ [.list (args.map fun r : Nat => .int r), .struct "CCAMCallSite"
      [("instruction_index", .int pc), ("callee_index", .int callee), ("argument_registers", .ref h.length),
       ("destination_register", .int (dst.getD 0)), ("has_destination", .bool dst.isSome)]]
    let r := putSites code (pc + 1) (k + 1) h'
    (r.1, (h.length + 1) :: r.2.1, (k : Int) :: r.2.2)
  | _ :: code, pc, k, h =>
    let r := putSites code (pc + 1) k h
    (r.1, r.2.1, -1 :: r.2.2)

/-- One function: its address, and the address of its row. -/
def putFunc (f : Compiler.Ccam.Func) (h : Heap) : Heap × Nat × Nat :=
  let r := putAll putInstr f.code h
  let s := putSites f.code 0 0 r.1
  let n := s.1.length
  (s.1 ++ [.list (f.regTypes.map fun t => .int (tyCode t)), .list (r.2.map .ref), .list (s.2.1.map .ref),
    .list (s.2.2.map .int), .struct "CCAMFunction" [("name", .str f.name), ("register_types", .ref n),
      ("parameter_count", .int f.paramCount), ("return_type", .int (retCode f.retType)),
      ("instructions", .ref (n + 1)), ("call_sites", .ref (n + 2))]], n + 4, n + 3)

def putFuncs : List Compiler.Ccam.Func → Heap → Heap × List Nat × List Nat
  | [], h => (h, [], [])
  | f :: fs, h =>
    let r := putFunc f h
    let rs := putFuncs fs r.1
    (rs.1, r.2.1 :: rs.2.1, r.2.2 :: rs.2.2)

/-- The machine for `P`, at the start; the list of frames is at address 0. -/
def firstMachine (n : Nat) (lim : Limits) : MachineRec where
  functions := n
  frames := 0
  lookup := n + 1
  depth := 1
  nextId := 2
  mem := n + 3
  steps := 0
  maxSteps := lim.maxSteps
  maxDepth := lim.maxDepth
  halted := false
  hasValue := false
  value := 0
  boolValue := false
  code := ""
  fn := ""
  trapPc := 0
  detail := ""
  out := n + 4
  maxOut := 1048576

/-- The heap before the run of `P` under `lim`, and the machine's address in it. -/
def layout (P : Compiler.Ccam.Program) (lim : Limits) : Heap × Nat :=
  let types := match P.funcs[P.entry]? with
    | some f => f.regTypes
    | none => []
  let r := putFuncs P.funcs [.list []]
  let h := newRegs r.1 types types.length
  let n := h.length
  let h := h ++ [.list (r.2.1.map .ref), .list (r.2.2.map .ref), .list [], .struct "CCAMMemManager"
      [("regions", .ref (n + 2)), ("next_identity", .int 1), ("live_regions", .int 0),
       ("live_capacity", .int 0), ("max_regions", .int 8), ("max_capacity", .int 4096)],
    .list [], frameObj 1 (init P).top r.1.length 0, (firstMachine n lim).obj]
  (h.set 0 (.list [.ref (n + 5)]), n + 6)

/-! ### The heap stands for the model's first state -/

theorem instr_fields (i : Instr) (b : Nat) : InstrFields ((fieldsOf i).list b) i := by
  cases i <;> simp [InstrFields, fieldsOf, Fields.list, get, arithCode, cmpCode] <;> rfl

theorem new_at (h l : Heap) (k : Nat) {o : Obj} (e : l[k]? = some o) : (h ++ l)[h.length + k]? = some o := by
  rw [List.getElem?_append_right (by omega), Nat.add_sub_cancel_left]; exact e

theorem putAll_ok {α : Type} {put : α → Heap → Heap × Nat} {Q : α → Heap → Nat → Prop}
    (grow : ∀ x h, Grows h (put x h).1) (ok : ∀ x h, Q x (put x h).1 (put x h).2)
    (keep : ∀ x a {h h'}, Grows h h' → Q x h a → Q x h' a) : ∀ (xs : List α) (h : Heap),
    Grows h (putAll put xs h).1 ∧ (putAll put xs h).2.length = xs.length ∧
      ∀ (k a : Nat) (x : α), (putAll put xs h).2[k]? = some a → xs[k]? = some x → Q x (putAll put xs h).1 a
  | [], h => ⟨fun _ _ e => e, rfl, by simp [putAll]⟩
  | x :: xs, h => by
    obtain ⟨h1, h2, h3⟩ := putAll_ok grow ok keep xs (put x h).1
    refine ⟨(grow x h).trans h1, by simp [putAll, h2], fun k a y ha hy => ?_⟩
    cases k with
    | zero =>
      simp [putAll] at ha hy; subst ha hy
      exact keep _ _ h1 (ok _ _)
    | succ k => exact h3 k a y (by simpa [putAll] using ha) (by simpa using hy)

theorem putCode_ok (code : List Instr) (h : Heap) : Grows h (putAll putInstr code h).1 ∧
    (putAll putInstr code h).2.length = code.length ∧
    ∀ (k a : Nat) (i : Instr), (putAll putInstr code h).2[k]? = some a → code[k]? = some i →
      ∃ fs, (putAll putInstr code h).1[a]? = some (.struct "CCAMInstruction" fs) ∧ InstrFields fs i :=
  putAll_ok (Q := fun i h a => ∃ fs, h[a]? = some (.struct "CCAMInstruction" fs) ∧ InstrFields fs i)
    (fun _ _ => grows_append _ _) (fun i h => ⟨_, new_at h _ 1 rfl, instr_fields i _⟩)
    (fun _ _ _ _ G ⟨fs, e, hf⟩ => ⟨fs, G _ _ e, hf⟩) code h

theorem SiteAt.grow {h h' : Heap} {fl a dst callee args} (G : Grows h h')
    (H : SiteAt h fl a dst callee args) : SiteAt h' fl a dst callee args :=
  H.keep fun a o e _ => G a o e

theorem putSites_ok : ∀ (code : List Instr) (pc k : Nat) (h : Heap), 0 < h.length →
    Grows h (putSites code pc k h).1 ∧ ∀ (j : Nat) dst callee args, code[j]? = some (.call dst callee args) →
      ∃ i sa : Nat, (putSites code pc k h).2.2[j]? = some ((k + i : Nat) : Int) ∧
        (putSites code pc k h).2.1[i]? = some sa ∧ SiteAt (putSites code pc k h).1 0 sa dst callee args
  | [], _, _, _, _ => ⟨fun _ _ e => e, by simp⟩
  | i :: code, pc, k, h, h0 => by
    by_cases hc : ∃ dst callee args, i = .call dst callee args
    · obtain ⟨dst, callee, args, rfl⟩ := hc
      simp only [putSites]
      generalize hh : h ++ [Obj.list (args.map fun r : Nat => .int r), _] = h'
      have g : Grows h h' := hh ▸ grows_append _ _
      obtain ⟨g', H⟩ := putSites_ok code (pc + 1) (k + 1) h' (by rw [← hh]; simp)
      refine ⟨g.trans g', fun j dst' callee' args' hj => ?_⟩
      cases j with
      | zero =>
        simp at hj
        obtain ⟨rfl, rfl, rfl⟩ := hj
        refine ⟨0, h.length + 1, by simp, by simp, SiteAt.grow g' ⟨pc, dst.getD 0, h.length, ?_, ?_, by omega, ?_⟩⟩
        · rw [← hh]; exact new_at h _ 1 rfl
        · rintro d rfl; rfl
        · rw [← hh]; exact new_at h _ 0 rfl
      | succ j =>
        obtain ⟨i, sa, e1, e2, e3⟩ := H j dst' callee' args' (by simpa using hj)
        exact ⟨i + 1, sa, by simp only [List.getElem?_cons_succ, e1]; congr 2; omega, by simpa using e2, e3⟩
    · have hs : putSites (i :: code) pc k h = ((putSites code (pc + 1) k h).1, (putSites code (pc + 1) k h).2.1,
          -1 :: (putSites code (pc + 1) k h).2.2) := by
        cases i <;> first | rfl | exact absurd ⟨_, _, _, rfl⟩ hc
      obtain ⟨g', H⟩ := putSites_ok code (pc + 1) k h h0
      rw [hs]
      refine ⟨g', fun j dst callee args hj => ?_⟩
      cases j with
      | zero => exact absurd ⟨dst, callee, args, by simpa using hj⟩ hc
      | succ j => simpa using H j dst callee args (by simpa using hj)

theorem Grows.length {h h' : Heap} (G : Grows h h') : h.length ≤ h'.length := (G.later (fun _ => False)).1

theorem putFunc_ok (f : Compiler.Ccam.Func) (h : Heap) (h0 : 0 < h.length)
    (hs : (f.code.length : Int) ≤ intMax ∧ (f.regTypes.length : Int) ≤ intMax) :
    Grows h (putFunc f h).1 ∧ ∃ (rt ci cs : Nat) (pc : Int) (lks ss : List Val),
      FuncAt (putFunc f h).1 0 (putFunc f h).2.1 (putFunc f h).2.2 rt ci cs pc lks ss f := by
  obtain ⟨g1, l1, H1⟩ := putCode_ok f.code h
  obtain ⟨g2, H2⟩ := putSites_ok f.code 0 0 (putAll putInstr f.code h).1 (by have := g1.length; omega)
  have hn : 0 < (putSites f.code 0 0 (putAll putInstr f.code h).1).1.length := by
    have := g1.length; have := g2.length; omega
  simp only [putFunc]
  generalize putAll putInstr f.code h = r at *
  generalize putSites f.code 0 0 r.1 = s at *
  have G : ∀ l, Grows s.1 (s.1 ++ l) := fun l => grows_append _ l
  refine ⟨(g1.trans g2).trans (G _), s.1.length, s.1.length + 1, s.1.length + 2, f.paramCount,
    s.2.2.map .int, s.2.1.map .ref, ?_⟩
  exact {
    obj := new_at _ _ 4 rfl
    types := new_at _ _ 0 rfl
    code := ⟨r.2, new_at _ _ 1 rfl, l1, fun k a i ha hi => by
      obtain ⟨fs, e, hf⟩ := H1 k a i ha hi
      exact ⟨fs, G _ _ _ (g2 _ _ e), hf⟩⟩
    sites := new_at _ _ 2 rfl
    row := new_at _ _ 3 rfl
    call := fun pc dst callee args hc => by
      obtain ⟨i, sa, e1, e2, e3⟩ := H2 pc dst callee args hc
      exact ⟨i, sa, by simp [e1], by simp [e2], e3.grow (G _)⟩
    others := by omega
    small := hs }

theorem putFuncs_ok : ∀ (fs : List Compiler.Ccam.Func) (h : Heap), 0 < h.length →
    (∀ f ∈ fs, (f.code.length : Int) ≤ intMax ∧ (f.regTypes.length : Int) ≤ intMax) →
    Grows h (putFuncs fs h).1 ∧ ∀ (i : Nat) f, fs[i]? = some f →
      ∃ (a lk rt ci cs : Nat) (pc : Int) (lks ss : List Val), (putFuncs fs h).2.1[i]? = some a ∧
        (putFuncs fs h).2.2[i]? = some lk ∧ FuncAt (putFuncs fs h).1 0 a lk rt ci cs pc lks ss f
  | [], _, _, _ => ⟨fun _ _ e => e, by simp⟩
  | f :: fs, h, h0, hs => by
    obtain ⟨g1, rt, ci, cs, pc, lks, ss, H1⟩ := putFunc_ok f h h0 (hs f (by simp))
    obtain ⟨g2, H2⟩ := putFuncs_ok fs (putFunc f h).1 (by have := g1.length; omega)
      fun f hf => hs f (by simp [hf])
    refine ⟨g1.trans g2, fun i f' hi => ?_⟩
    cases i with
    | zero =>
      obtain rfl : f = f' := by simpa using hi
      exact ⟨_, _, rt, ci, cs, pc, lks, ss, rfl, rfl, H1.keep fun a o e _ => g2 a o e⟩
    | succ i => exact H2 i f' (by simpa using hi)

/-- What the sizes and limits must satisfy; the validator and `ccam_call_machine_create` ask for much
less than this. -/
def Small (P : Compiler.Ccam.Program) (lim : Limits) : Prop :=
  ((lim.maxSteps : Int) + 2 ≤ intMax ∧ (lim.maxDepth : Int) ≤ intMax ∧ 1 ≤ lim.maxDepth) ∧
    ∀ f ∈ P.funcs, (f.code.length : Int) ≤ intMax ∧ (f.regTypes.length : Int) ≤ intMax

theorem layout_rep {P : Compiler.Ccam.Program} {lim : Limits} (V : Valid P) (S : Small P lim) :
    ∃ M A as rl next maxR maxC,
      Rep (layout P lim).1 (layout P lim).2 M P lim (init P) A as rl next maxR maxC := by
  obtain ⟨f, hf, -⟩ := V.entry
  obtain ⟨g, H⟩ := putFuncs_ok P.funcs [.list []] (by simp) S.2
  have h0 := g.length
  simp only [layout, hf]
  generalize putFuncs P.funcs [.list []] = r at *
  have hR := newRegs_regsAt r.1 f.regTypes
  have hG : Grows r.1 (newRegs r.1 f.regTypes f.regTypes.length) := grows_append _ _
  have hl := hG.length
  generalize newRegs r.1 f.regTypes f.regTypes.length = h1 at *
  simp only [List.length_cons, List.length_nil] at h0
  have hR0 := hR []
  simp only [List.append_nil] at hR0
  generalize hh2 : h1 ++ [Obj.list (r.2.1.map .ref), _, _, _, _, _, _] = h2
  have a0 : h2[h1.length + 0]? = _ := hh2 ▸ new_at h1 _ 0 rfl
  have a1 : h2[h1.length + 1]? = _ := hh2 ▸ new_at h1 _ 1 rfl
  have a2 : h2[h1.length + 2]? = _ := hh2 ▸ new_at h1 _ 2 rfl
  have a3 : h2[h1.length + 3]? = _ := hh2 ▸ new_at h1 _ 3 rfl
  have a5 : h2[h1.length + 5]? = _ := hh2 ▸ new_at h1 _ 5 rfl
  have a6 : h2[h1.length + 6]? = _ := hh2 ▸ new_at h1 _ 6 rfl
  have G2 : Grows h1 h2 := hh2 ▸ grows_append _ _
  have z : h2[0]? = some (.list []) := G2 _ _ (hG _ _ (g 0 _ rfl))
  have K : Keeps 0 h2 (h2.set 0 (.list [.ref (h1.length + 5)])) := fun a o ha hf => by
    refine holds_set_ne ha ?_
    rintro rfl
    rw [z] at ha
    obtain rfl := Option.some.inj ha
    exact hf rfl
  have o : ∀ {k ob}, h2[h1.length + k]? = some ob →
      (h2.set 0 (.list [.ref (h1.length + 5)]))[h1.length + k]? = some ob := fun e =>
    holds_set_ne e (by omega)
  refine ⟨firstMachine h1.length lim, [h1.length + 5],
    fun _ => (List.range f.regTypes.length).map (r.1.length + 1 + ·), h1.length + 2, 1, 8, 4096, ?_⟩
  exact {
    machine := o a6
    prog := ⟨⟨r.2.1, r.2.2, o a0, o a1, fun i f hi => by
      obtain ⟨a, lk, rt, ci, cs, pc, lks, ss, e1, e2, e3⟩ := H i f hi
      exact ⟨a, lk, rt, ci, cs, pc, lks, ss, e1, e2, (e3.keep fun a o e _ => G2 a o (hG a o e)).keep K⟩⟩,
      by simp only [firstMachine]; omega⟩
    list := holds_set z _
    len := by simp [stackOf, init]
    stack := ⟨fun k fr hk => by
        have hk0 : k = 0 := by
          have := (List.getElem?_eq_some_iff.1 hk).1; simp [stackOf, init] at this; omega
        subst hk0
        obtain rfl : (init P).top = fr := by simpa [stackOf, init] using hk
        exact ⟨h1.length + 5, f, 1, r.1.length, 0, rfl, hf, o a5,
          (hR0.grow G2).set _ (by omega) (by simp), by simp [init], by simp only [firstMachine]; omega, by omega⟩,
      fun j k a b hj hk => by simp [stackOf, init] at hk; omega⟩
    linked := fun k c fr _ h => by simp [stackOf, init] at h
    depth := by simp [stackOf, init, firstMachine]
    ids := by simp [init, firstMachine]
    steps := rfl
    maxSteps := rfl
    maxDepth := rfl
    bounds := ⟨S.1.1, S.1.2.1, by simpa [stackOf, init] using S.1.2.2⟩
    fresh := ⟨rfl, rfl, rfl, rfl⟩
    mem := ⟨o a3, o a2, by omega⟩
    apart := by simp only [firstMachine]; omega }

/-- **The evaluator refines the model.** For every valid program and limits, the loop that calls
`ccam_call_machine_step` until the machine has halted ends, in one way, and with the outcome that the
model gives, whatever depth of nesting `F` is allowed beyond `Enough`. -/
theorem evaluator_refines {P : Compiler.Ccam.Program} {lim : Limits} (V : Valid P) (S : Small P lim)
    {F : Nat} (hF : Enough P lim F) : ∃ o h', Runs P lim o ∧
      Drive (layout P lim).2 (F + 1) (layout P lim).1 h' ∧ Ends h' (layout P lim).2 P o := by
  obtain ⟨M, A, as, rl, next, maxR, maxC, R⟩ := layout_rep V S
  obtain ⟨o, n, hn⟩ := runs_total P lim
  obtain ⟨h', D, E⟩ := drive_refines V hF n R hn
  exact ⟨o, h', ⟨n, hn⟩, D, E⟩

/-- **From the evaluator's source to machine code.** The compiled code of a valid program stops, and
shows the outcome that the evaluator's own source ends with. -/
theorem compiled_as_evaluated {P : Compiler.Ccam.Program} {lim : Limits} {E : Compiler.X64.Env}
    {frame : Nat} {s : Compiler.X64.State} (H : Compiler.Fits P lim E frame) (V : Valid P)
    (hs : Compiler.Start lim E s) (S : Small P lim) {F : Nat} (hF : Enough P lim F) :
    ∃ o h' n k w, Drive (layout P lim).2 (F + 1) (layout P lim).1 h' ∧ Ends h' (layout P lim).2 P o ∧
      Compiler.X64.run E n s = some (.stop k w) ∧ Compiler.Shows o k w := by
  obtain ⟨o, h', hr, D, e⟩ := evaluator_refines V S hF
  obtain ⟨n, k, w, h1, h2⟩ := Compiler.compile_correct H V hs hr
  exact ⟨o, h', n, k, w, D, e, h1, h2⟩

end CapstanVerification.Source
