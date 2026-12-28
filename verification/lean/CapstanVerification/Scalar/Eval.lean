import CapstanVerification.Scalar.Layout

/-!
# The instructions of an expression compute its value

Every statement here starts from a run of the CCAM machine that has ended, and says what the source program did. That is
the direction a user of the compiler needs: whatever the compiled program shows is what the source means, or the machine
stopped at one of its two limits.
-/

set_option linter.unusedSectionVars false

namespace CapstanVerification.Scalar

open Compiler Compiler.Ccam
open CapstanVerification (Ty Val)

/-- The machine stopped at a limit. -/
def Over (o : Outcome) : Prop := ∃ f k, o = .trap .stepLimitExceeded f k ∨ o = .trap .callDepthExceeded f k
/-- The machine stopped at a failed check. -/
def Fails (t : TrapCode) (o : Outcome) : Prop := ∃ f k, o = .trap t f k

/-- What follows one transition, when a run of `n` more ends with `o`. -/
def After (P : Program) (lim : Limits) (n : Nat) (o : Outcome) : Except TrapCode Next → Prop
  | .ok (.cont s) => run P lim n s = some o
  | .ok (.done o') => o = o'
  | .error t => Fails t o

theorem one {P : Program} {lim : Limits} {n : Nat} {o : Outcome} {i k : Nat} {ρ : RegFile} {dst : Option Nat} {R : List Frame} {c : Nat} {g : Func} {ins : Instr}
    (h : run P lim n ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o) (hg : P.funcs[i]? = some g) (hi : g.code[k]? = some ins) :
    Over o ∨ ∃ m, m < n ∧ After P lim m o (exec P lim g ⟨⟨i, k, ρ, dst⟩, R, c + 1⟩ ins) := by
  cases n with
  | zero => simp [run] at h
  | succ m =>
    unfold run step at h
    simp only [hg, hi] at h
    by_cases q : c < lim.maxSteps
    · rw [if_pos q] at h
      refine .inr ⟨m, Nat.lt_succ_self m, ?_⟩
      cases e : exec P lim g ⟨⟨i, k, ρ, dst⟩, R, c + 1⟩ ins with
      | error t => rw [e] at h; exact ⟨i, k, (Option.some.inj h).symm⟩
      | ok x =>
        rw [e] at h
        cases x with
        | cont s => exact h
        | done o' => exact (Option.some.inj h).symm
    · rw [if_neg q] at h
      exact .inl ⟨i, k, .inl (Option.some.inj h).symm⟩

/-- The registers of the variables hold what the environment says. -/
def Match (C : Ctx) (ρ : RegFile) (env : Env) : Prop := ∀ x q, C.reg x = some q → ρ q = env x
/-- Every variable holds a value of its type. -/
def Fit (C : Ctx) (env : Env) : Prop := ∀ x q t v, C.reg x = some q → C.tys q = some t → env x = some v → ValOk v t

/-- A value fits what a function promises. -/
def Promised : Option Ty → Option Val → Prop
  | none, none => True
  | some t, some v => ValOk v t
  | _, _ => False

/-- The function has returned `v` to the frames `R`. -/
def Back (P : Program) (lim : Limits) (j : Nat) (dst : Option Nat) (R : List Frame) (n : Nat) (o : Outcome) (v : Option Val) : Prop :=
  ∃ regs pc c, After P lim n o (doReturn P ⟨⟨j, pc, regs, dst⟩, R, c⟩ v)

/-- Calls that end within `N` transitions do what the source function does. -/
def Calls (P : Program) (lim : Limits) (fns : List Fn) (N : Nat) : Prop :=
  ∀ (n : Nat), n < N → ∀ (j : Nat) fn vs dst R c o, fns[j]? = some fn → vs.length = fn.params.length →
    (∀ (a : Nat) v p, vs[a]? = some v → fn.params[a]? = some p → ValOk v p.2) →
    run P lim n ⟨⟨j, 0, fun r => vs[r]?, dst⟩, R, c⟩ = some o →
    Over o ∨ (∃ t, Call fns j vs (.error t) ∧ Fails t o) ∨ ∃ v n', n' ≤ n ∧ Call fns j vs (.ok v) ∧ Promised fn.ret v ∧ Back P lim j dst R n' o v

section
variable {P : Program} {lim : Limits} {fns : List Fn} {N : Nat} {i : Nat} {g : Func} {reg : Nat → Option Nat}

theorem write_temp {s : State} {r : Nat} {t : Ty} {v : Val} (h : (ctx g reg fns).tys r = some t) (hv : ValOk v t) :
    writeNext g s r v = .ok (.cont ⟨⟨s.top.fn, s.top.pc + 1, setReg s.top.regs r v, s.top.dst⟩, s.rest, s.steps⟩) := by
  have h : g.regTypes[r]? = some t := h
  simp only [writeNext, writeReg, h, if_pos hv]

theorem read_reg {ρ : RegFile} {r : Nat} {v : Val} {t : Ty} (h : (ctx g reg fns).tys r = some t) (e : ρ r = some v) : readReg g ρ r = .ok v := by
  have l := (List.getElem?_eq_some_iff.1 (show g.regTypes[r]? = some t from h)).1
  simp only [readReg, if_pos l, e]

theorem read_int {ρ : RegFile} {r : Nat} {n : Int} {t : Ty} (h : (ctx g reg fns).tys r = some t) (e : ρ r = some (.int n)) : Ccam.readInt g ρ r = .ok n := by
  simp only [Ccam.readInt, read_reg h e]

theorem read_bool {ρ : RegFile} {r : Nat} {b : Bool} {t : Ty} (h : (ctx g reg fns).tys r = some t) (e : ρ r = some (.bool b)) : Ccam.readBool g ρ r = .ok b := by
  simp only [Ccam.readBool, read_reg h e]

theorem bool_ok (b : Bool) : ValOk (.bool b) .bool := trivial
theorem int_of {v : Val} (h : ValOk v .int) : ∃ n, v = .int n ∧ InRange n := by cases v with | int n => exact ⟨n, rfl, h⟩ | bool b => exact h.elim
theorem bool_of {v : Val} (h : ValOk v .bool) : ∃ b, v = .bool b := by cases v with | bool b => exact ⟨b, rfl⟩ | int n => exact h.elim

/-- From the registers `ρ` the machine has gone on to `k'` with `ρ'`, and has written only registers from `r` on that hold no variable. -/
structure Went (P : Program) (lim : Limits) (C : Ctx) (i : Nat) (dst : Option Nat) (R : List Frame) (o : Outcome) (n r k' : Nat) (ρ ρ' : RegFile) (n' c' : Nat) : Prop where
  low : ∀ q, q < r → ρ' q = ρ q
  vars : ∀ x q, C.reg x = some q → ρ' q = ρ q
  less : n' < n
  run : run P lim n' ⟨⟨i, k', ρ', dst⟩, R, c'⟩ = some o

theorem Went.to {C dst R o n r k' ρ ρ' n' c' r1 k'' ρ'' n'' c''} (W : Went P lim C i dst R o n r k' ρ ρ' n' c') (V : Went P lim C i dst R o n' r1 k'' ρ' ρ'' n'' c'') (h : r ≤ r1) :
    Went P lim C i dst R o n r k'' ρ ρ'' n'' c'' :=
  ⟨fun q hq => (V.low q (by omega)).trans (W.low q hq), fun x q hx => (V.vars x q hx).trans (W.vars x q hx), by have := W.less; have := V.less; omega, V.run⟩

theorem Went.lower {C dst R o n r k' ρ ρ' n' c' r0} (W : Went P lim C i dst R o n r k' ρ ρ' n' c') (h : r0 ≤ r) : Went P lim C i dst R o n r0 k' ρ ρ' n' c' :=
  ⟨fun q hq => W.low q (by omega), W.vars, W.less, W.run⟩

theorem Went.match {C dst R o n r k' ρ ρ' n' c' env} (W : Went P lim C i dst R o n r k' ρ ρ' n' c') (M : Match C ρ env) : Match C ρ' env :=
  fun x q h => (W.vars x q h).trans (M x q h)

theorem set_same {ρ : RegFile} {r v} : setReg ρ r v r = some v := by simp [setReg]
theorem set_other {ρ : RegFile} {r q v} (h : q ≠ r) : setReg ρ r v q = ρ q := by simp [setReg, h]

/-- One transition that writes a temporary register. -/
theorem went_set {C : Ctx} {dst R o m n r r1 k' ρ v c t} (l : m < n) (T : C.Temp r t) (h : r1 ≤ r) (e : run P lim m ⟨⟨i, k', setReg ρ r v, dst⟩, R, c⟩ = some o) :
    Went P lim C i dst R o n r1 k' ρ (setReg ρ r v) m c :=
  ⟨fun q hq => set_other (by omega), fun x q hx => set_other fun e => T.2 x (e ▸ hx), l, e⟩

/-- One transition that writes nothing. -/
theorem went_jump {C : Ctx} {dst R o m n r k' ρ c} (l : m < n) (e : run P lim m ⟨⟨i, k', ρ, dst⟩, R, c⟩ = some o) : Went P lim C i dst R o n r k' ρ ρ m c :=
  ⟨fun _ _ => rfl, fun _ _ _ => rfl, l, e⟩

/-- What a finished run says about an expression whose instructions it has reached. -/
def Told (P : Program) (lim : Limits) (C : Ctx) (i : Nat) (dst : Option Nat) (R : List Frame) (o : Outcome) (n r k' : Nat) (ρ : RegFile) (t : Ty) (d : Nat) (Q : Except TrapCode Val → Prop) : Prop :=
  Over o ∨ (∃ e, Q (.error e) ∧ Fails e o) ∨ ∃ v ρ' n' c', Q (.ok v) ∧ ValOk v t ∧ ρ' d = some v ∧ Went P lim C i dst R o n r k' ρ ρ' n' c'

variable (hg : P.funcs[i]? = some g)
include hg

theorem const_told {dst R o n r k ρ c t v ins} {Q : Except TrapCode Val → Prop} (T : (ctx g reg fns).Temp r t) (hc : g.code[k]? = some ins) (hv : ValOk v t)
    (he : ∀ s, exec P lim g s ins = writeNext g s r v) (q : Q (.ok v)) (h : run P lim n ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o) :
    Told P lim (ctx g reg fns) i dst R o n r (k + 1) ρ t r Q := by
  rcases one h hg hc with z | ⟨m, l, a⟩
  · exact .inl z
  rw [he, write_temp T.1 hv] at a
  exact .inr (.inr ⟨v, _, _, _, q, hv, set_same, went_set l T (Nat.le_refl _) a⟩)

omit hg in
theorem arith_ok {op a b n} (ha : InRange a) (h : evalArith op a b = .ok n) : InRange n := by
  cases op <;> simp only [evalArith, checked] at h
  · split at h <;> simp_all
  · split at h <;> simp_all
  · split at h <;> simp_all
  · split at h
    · simp at h
    · split at h <;> simp_all
  · split at h
    · simp at h
    · obtain rfl := Except.ok.inj h
      rename_i nz
      unfold InRange at *
      have h1 := Int.natAbs_tmod a b
      have h2 : (a.tmod b).natAbs ≤ a.natAbs := by rw [h1]; exact Nat.mod_le _ _
      rcases Int.le_total 0 a with p | p
      · have := Int.tmod_nonneg b p; omega
      · have : a.tmod b ≤ 0 := by have := Int.tmod_nonneg b (show 0 ≤ -a by omega); rw [Int.neg_tmod] at this; omega
        omega

/-- Steps joined: first to `ρ1`, and from there on to the rest. -/
theorem told_after {C : Ctx} {dst R o n r k1 ρ ρ1 n1 c1 r1 k' t d} {Q : Except TrapCode Val → Prop} (W : Went P lim C i dst R o n r k1 ρ ρ1 n1 c1) (h : r ≤ r1)
    (T : Told P lim C i dst R o n1 r1 k' ρ1 t d Q) : Told P lim C i dst R o n r k' ρ t d Q := by
  rcases T with T | T | ⟨v, ρ', n', c', q, hv, hd, V⟩
  · exact .inl T
  · exact .inr (.inl T)
  · exact .inr (.inr ⟨v, ρ', n', c', q, hv, hd, W.to V h⟩)

theorem told_mono {C : Ctx} {dst R o n r k' ρ t d} {Q Q' : Except TrapCode Val → Prop} (T : Told P lim C i dst R o n r k' ρ t d Q) (h : ∀ x, Q x → Q' x) : Told P lim C i dst R o n r k' ρ t d Q' := by
  rcases T with T | ⟨e, q, f⟩ | ⟨v, ρ', n', c', q, H⟩
  · exact .inl T
  · exact .inr (.inl ⟨e, h _ q, f⟩)
  · exact .inr (.inr ⟨v, ρ', n', c', h _ q, H⟩)

/-- The instructions after the two operands. -/
theorem bin_told {op u t a b k r k' r' d} (B : BinAt (ctx g reg fns) op u t a b k r k' r' d) {n ρ dst R c o v w} (hv : ValOk v u) (hw : ValOk w u) (ea : ρ a = some v) (eb : ρ b = some w)
    (ta : (ctx g reg fns).tys a = some u) (tb : (ctx g reg fns).tys b = some u) (h : run P lim n ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o) :
    Told P lim (ctx g reg fns) i dst R o n r k' ρ t d fun x => binary op v w = some x := by
  cases B with
  | arith T hc =>
    obtain ⟨x, rfl, ix⟩ := int_of hv
    obtain ⟨y, rfl, iy⟩ := int_of hw
    rcases one h hg hc with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_int ta ea, read_int tb eb] at z
    cases e : evalArith _ x y with
    | error t => rw [e] at z; exact .inr (.inl ⟨t, by simp [binary, e, Except.map], z⟩)
    | ok q =>
      rw [e] at z
      have iq : ValOk (.int q) .int := arith_ok ix e
      simp only [write_temp T.1 iq] at z
      exact .inr (.inr ⟨.int q, _, _, _, by simp [binary, e, Except.map], iq, set_same, went_set l T (Nat.le_refl _) z⟩)
  | @compare _ cmp swap _ _ _ _ hcmp T hc =>
    obtain ⟨x, rfl, ix⟩ := int_of hv
    obtain ⟨y, rfl, iy⟩ := int_of hw
    rcases one h hg hc with z | ⟨m, l, z⟩
    · exact .inl z
    have e1 : Ccam.readInt g ρ (if swap then b else a) = .ok (if swap then y else x) := by cases swap; exact read_int ta ea; exact read_int tb eb
    have e2 : Ccam.readInt g ρ (if swap then a else b) = .ok (if swap then x else y) := by cases swap; exact read_int tb eb; exact read_int ta ea
    simp only [exec, e1, e2, write_temp T.1 (bool_ok _)] at z
    refine .inr (.inr ⟨_, _, _, _, ?_, bool_ok _, set_same, went_set l T (Nat.le_refl _) z⟩)
    cases op <;> simp [comparison] at hcmp <;> obtain ⟨rfl, rfl⟩ := hcmp <;> simp [binary, evalCmp]
  | @compareNot _ cmp swap _ _ _ _ hcmp T T1 hc hc1 =>
    obtain ⟨x, rfl, ix⟩ := int_of hv
    obtain ⟨y, rfl, iy⟩ := int_of hw
    rcases one h hg hc with z | ⟨m, l, z⟩
    · exact .inl z
    have e1 : Ccam.readInt g ρ (if swap then b else a) = .ok (if swap then y else x) := by cases swap; exact read_int ta ea; exact read_int tb eb
    have e2 : Ccam.readInt g ρ (if swap then a else b) = .ok (if swap then x else y) := by cases swap; exact read_int tb eb; exact read_int ta ea
    simp only [exec, e1, e2, write_temp T.1 (bool_ok _)] at z
    refine told_after hg (went_set l T (Nat.le_refl _) z) (Nat.le_succ _) ?_
    rcases one z hg hc1 with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_bool T.1 set_same, write_temp T1.1 (bool_ok _)] at z
    refine .inr (.inr ⟨_, _, _, _, ?_, bool_ok _, set_same, went_set l T1 (Nat.le_refl _) z⟩)
    cases op <;> simp [comparison] at hcmp <;> obtain ⟨rfl, rfl⟩ := hcmp <;> simp [binary, evalCmp] <;> (rw [← decide_not]; exact decide_eq_decide.2 (by omega))
  | eqBool T h0 h1 h2 h3 =>
    obtain ⟨x, rfl⟩ := bool_of hv
    obtain ⟨y, rfl⟩ := bool_of hw
    rcases one h hg h0 with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_bool ta ea, goto] at z
    refine told_after hg (went_jump l z) (Nat.le_refl _) ?_
    cases x with
    | true =>
      rcases one z hg h1 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, read_reg tb eb, write_temp T.1 hw] at z
      refine told_after hg (went_set l T (Nat.le_refl _) z) (Nat.le_refl _) ?_
      rcases one z hg h2 with z | ⟨m, l, z⟩
      · exact .inl z
      exact .inr (.inr ⟨_, _, _, _, by cases y <;> rfl, hw, set_same, went_jump l z⟩)
    | false =>
      rcases one z hg h3 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, read_bool tb eb, write_temp T.1 (bool_ok _)] at z
      exact .inr (.inr ⟨_, _, _, _, by cases y <;> rfl, bool_ok _, set_same, went_set l T (Nat.le_refl _) z⟩)
  | neBool T h0 h1 h2 h3 =>
    obtain ⟨x, rfl⟩ := bool_of hv
    obtain ⟨y, rfl⟩ := bool_of hw
    rcases one h hg h0 with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_bool ta ea, goto] at z
    refine told_after hg (went_jump l z) (Nat.le_refl _) ?_
    cases x with
    | false =>
      rcases one z hg h1 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, read_reg tb eb, write_temp T.1 hw] at z
      refine told_after hg (went_set l T (Nat.le_refl _) z) (Nat.le_refl _) ?_
      rcases one z hg h2 with z | ⟨m, l, z⟩
      · exact .inl z
      exact .inr (.inr ⟨_, _, _, _, by cases y <;> rfl, hw, set_same, went_jump l z⟩)
    | true =>
      rcases one z hg h3 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, read_bool tb eb, write_temp T.1 (bool_ok _)] at z
      exact .inr (.inr ⟨_, _, _, _, by cases y <;> rfl, bool_ok _, set_same, went_set l T (Nat.le_refl _) z⟩)

omit hg in
theorem bin_lt {C : Ctx} {op u t a b k r k' r' d} (B : BinAt C op u t a b k r k' r' d) : r ≤ d ∧ d < r' ∧ C.tys d = some t := by
  cases B with
  | arith T | compare _ T | eqBool T | neBool T => exact ⟨by omega, by omega, T.1⟩
  | compareNot _ _ T => exact ⟨by omega, by omega, T.1⟩

omit hg in
theorem binary_typed {op u t v w x} {C : Ctx} {a b k r k' r' d} (B : BinAt C op u t a b k r k' r' d) (hv : ValOk v u) (hw : ValOk w u) (e : binary op v w = some (.ok x)) : ValOk x t := by
  cases B with
  | arith =>
    obtain ⟨x, rfl, ix⟩ := int_of hv
    obtain ⟨y, rfl, iy⟩ := int_of hw
    simp only [binary, Option.some.injEq] at e
    cases h : evalArith _ x y with
    | error t => rw [h] at e; simp [Except.map] at e
    | ok q => rw [h] at e; simp only [Except.map, Except.ok.injEq] at e; subst e; exact arith_ok ix h
  | compare h | compareNot h =>
    obtain ⟨x, rfl, ix⟩ := int_of hv
    obtain ⟨y, rfl, iy⟩ := int_of hw
    cases op <;> simp [comparison] at h <;> simp only [binary, Option.some.injEq, Except.ok.injEq] at e <;> subst e <;> trivial
  | eqBool | neBool =>
    obtain ⟨x, rfl⟩ := bool_of hv
    obtain ⟨y, rfl⟩ := bool_of hw
    simp only [binary, Option.some.injEq, Except.ok.injEq] at e; subst e; trivial

/-- What a finished run says about arguments. -/
def ToldArgs (P : Program) (lim : Limits) (C : Ctx) (i : Nat) (dst : Option Nat) (R : List Frame) (o : Outcome) (n r k' : Nat) (ρ : RegFile) (ts : List Ty) (ds : List Nat)
    (Q : Except TrapCode (List Val) → Prop) : Prop :=
  Over o ∨ (∃ e, Q (.error e) ∧ Fails e o) ∨ ∃ vs ρ' n' c', Q (.ok vs) ∧ readArgs g ρ' ds ts = .ok vs ∧ n' ≤ n ∧ (∀ q, q < r → ρ' q = ρ q) ∧ (∀ x q, C.reg x = some q → ρ' q = ρ q) ∧
    run P lim n' ⟨⟨i, k', ρ', dst⟩, R, c'⟩ = some o

omit hg in
theorem args_typed {ρ : RegFile} : ∀ {ds : List Nat} {ts : List Ty} {vs : List Val}, readArgs g ρ ds ts = .ok vs → vs.length = ts.length ∧ ∀ (a : Nat) v t, vs[a]? = some v → ts[a]? = some t → ValOk v t
  | [], [], vs, h => by obtain rfl := Except.ok.inj h; exact ⟨rfl, fun a v t h => by simp at h⟩
  | [], _ :: _, _, h => by simp [readArgs] at h
  | _ :: _, [], _, h => by simp [readArgs] at h
  | d :: ds, t :: ts, vs, h => by
    unfold readArgs at h
    split at h
    · simp at h
    · split at h
      · split at h
        · simp at h
        · rename_i v e hv _ vs' e'
          obtain rfl := Except.ok.inj h
          obtain ⟨l, H⟩ := args_typed e'
          refine ⟨by simp [l], fun a w u h1 h2 => ?_⟩
          cases a with
          | zero => simp only [List.getElem?_cons_zero, Option.some.injEq] at h1 h2; subst h1 h2; exact hv
          | succ a => exact H a w u h1 h2
      · simp at h

omit hg in
mutual
/-- The registers of an expression go up, and its value is in one of them, of its type. -/
theorem Exp.At.range {C : Ctx} : ∀ {e : Exp} {t k r k' r' d}, e.At C t k r k' r' d → r ≤ d ∧ d < r' ∧ C.tys d = some t
  | .int n, t, k, r, k', r', d, h => by simp only [Exp.At] at h; obtain ⟨rfl, _, T, _, _, rfl, rfl⟩ := h; exact ⟨by omega, by omega, T.1⟩
  | .bool b, t, k, r, k', r', d, h => by simp only [Exp.At] at h; obtain ⟨rfl, T, _, _, rfl, rfl⟩ := h; exact ⟨by omega, by omega, T.1⟩
  | .var x, t, k, r, k', r', d, h => by simp only [Exp.At] at h; obtain ⟨q, _, _, T, _, _, rfl, rfl⟩ := h; exact ⟨by omega, by omega, T.1⟩
  | .neg e, t, k, r, k', r', d, h => by
    simp only [Exp.At] at h; obtain ⟨k1, r1, d1, rfl, h1, _, T, _, _, _, rfl, rfl⟩ := h; have := h1.range; exact ⟨by omega, by omega, T.1⟩
  | .not e, t, k, r, k', r', d, h => by
    simp only [Exp.At] at h; obtain ⟨k1, r1, d1, rfl, h1, T, _, _, rfl, rfl⟩ := h; have := h1.range; exact ⟨by omega, by omega, T.1⟩
  | .bin op a b, t, k, r, k', r', d, h => by
    simp only [Exp.At] at h; obtain ⟨u, k1, r1, d1, k2, r2, d2, h1, h2, B⟩ := h; have := h1.range; have := h2.range; have := bin_lt B
    exact ⟨by omega, by omega, this.2.2⟩
  | .and a b, t, k, r, k', r', d, h => by
    simp only [Exp.At] at h; obtain ⟨k1, r1, d1, k2, d2, rfl, h1, T, _, _, _, _, _, h2, _, _, rfl⟩ := h; have := h1.range; have := h2.range; exact ⟨by omega, by omega, T.1⟩
  | .or a b, t, k, r, k', r', d, h => by
    simp only [Exp.At] at h; obtain ⟨k1, r1, d1, k2, d2, rfl, h1, T, _, _, _, _, _, h2, _, _, rfl⟩ := h; have := h1.range; have := h2.range; exact ⟨by omega, by omega, T.1⟩
  | .call f args, t, k, r, k', r', d, h => by
    simp only [Exp.At] at h; obtain ⟨fn, k1, r1, ds, _, _, h1, T, _, _, rfl, rfl⟩ := h; have := h1.up; exact ⟨by omega, by omega, T.1⟩
theorem Args.At.up {C : Ctx} : ∀ {as : Args} {ts k r k' r' ds}, as.At C ts k r k' r' ds → r ≤ r'
  | .nil, ts, k, r, k', r', ds, h => by simp only [Args.At] at h; omega
  | .cons e rest, ts, k, r, k', r', ds, h => by
    simp only [Args.At] at h; obtain ⟨t, ts', k1, r1, d, ds', _, _, h1, h2⟩ := h; have := h1.range; have := h2.up; omega
end
end

section
variable {P : Program} {lim : Limits} {fns : List Fn} {N : Nat} {i : Nat} {g : Func} {reg : Nat → Option Nat} (hg : P.funcs[i]? = some g) (IH : Calls P lim fns N)
  (hc : ∀ (j : Nat) fn, fns[j]? = some fn → ∃ g', P.funcs[j]? = some g' ∧ g'.paramCount = fn.params.length ∧ g'.regTypes.take g'.paramCount = fn.params.map Prod.snd)
include hg IH hc

/-- A call with its arguments in registers. -/
theorem call_told {f fn vs ds dst' n k ρ dst R c o} (hf : fns[f]? = some fn) (hcode : g.code[k]? = some (.call dst' f ds)) (ha : readArgs g ρ ds (fn.params.map Prod.snd) = .ok vs) (hn : n ≤ N)
    (h : run P lim n ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o) :
    Over o ∨ (∃ t, Call fns f vs (.error t) ∧ Fails t o) ∨ ∃ v n', n' < n ∧ Call fns f vs (.ok v) ∧ Promised fn.ret v ∧ Back P lim f dst' (⟨i, k + 1, ρ, dst⟩ :: R) n' o v := by
  rcases one h hg hcode with z | ⟨m, l, z⟩
  · exact .inl z
  obtain ⟨g', h1, h2, h3⟩ := hc f fn hf
  simp only [exec, h1, h3, ha] at z
  split at z
  · obtain ⟨l1, l2⟩ := args_typed ha
    rw [List.length_map] at l1
    rcases IH m (by omega) f fn vs dst' _ _ o hf l1 (fun a v p e1 e2 => l2 a v p.2 e1 (by rw [List.getElem?_map, e2]; rfl)) z with z | z | ⟨v, n', l', z⟩
    · exact .inl z
    · exact .inr (.inl z)
    · exact .inr (.inr ⟨v, n', by omega, z⟩)
  · obtain ⟨f', k', e⟩ := z
    exact .inl ⟨f', k', .inr e⟩

mutual
/-- **An expression.** If the machine stands at the first instruction of an expression and its run ends, then it stopped at a limit, or a
check failed that fails in the source, or it has reached the end of the expression with the source's value in `d`. -/
theorem eval_told : ∀ {e : Exp} {t k r k' r' d}, e.At (ctx g reg fns) t k r k' r' d → ∀ {n ρ env dst R c o}, n ≤ N → Match (ctx g reg fns) ρ env → Fit (ctx g reg fns) env →
    run P lim n ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o → Told P lim (ctx g reg fns) i dst R o n r k' ρ t d (Eval fns env e)
  | .int x, t, k, r, k', r', d, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Exp.At] at L; obtain ⟨rfl, ix, T, hk, rfl, rfl, rfl⟩ := L
    exact const_told hg T hk (show ValOk (.int x) .int from ix) (fun _ => rfl) .int h
  | .bool b, t, k, r, k', r', d, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Exp.At] at L; obtain ⟨rfl, T, hk, rfl, rfl, rfl⟩ := L
    exact const_told hg T hk (bool_ok b) (fun _ => rfl) .bool h
  | .var x, t, k, r, k', r', d, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Exp.At] at L; obtain ⟨q, hq, tq, T, hk, rfl, rfl, rfl⟩ := L
    rcases one h hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    have lq := (List.getElem?_eq_some_iff.1 (show g.regTypes[q]? = some t from tq)).1
    cases e : env x with
    | none =>
      simp only [exec, readReg, if_pos lq, (M x q hq).trans e] at z
      exact .inr (.inl ⟨_, .unset e, z⟩)
    | some v =>
      have hv := F x q t v hq tq e
      simp only [exec, read_reg tq ((M x q hq).trans e), write_temp T.1 hv] at z
      exact .inr (.inr ⟨v, _, _, _, .var e, hv, set_same, went_set l T (Nat.le_refl _) z⟩)
  | .neg e, t, k, r, k', r', d, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Exp.At] at L; obtain ⟨k1, r1, d1, rfl, L1, T, T1, hk, hk1, rfl, rfl, rfl⟩ := L
    have rg := L1.range
    rcases eval_told L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .negTrap q, f⟩)
    obtain ⟨x, rfl, ix⟩ := int_of hv
    refine told_after hg W (by omega : r ≤ r1) ?_
    rcases one W.run hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, write_temp T.1 (show ValOk (.int 0) .int by decide)] at z
    refine told_after hg (went_set l T (Nat.le_refl _) z) (Nat.le_succ _) ?_
    rcases one z hg hk1 with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_int T.1 set_same, read_int rg.2.2 ((set_other (show d1 ≠ r1 by omega)).trans hd)] at z
    have q := Eval.neg q
    cases e : evalArith .sub 0 x with
    | error t => rw [e] at z q; exact .inr (.inl ⟨t, q, z⟩)
    | ok y =>
      rw [e] at z q
      have iy : ValOk (.int y) .int := arith_ok (show InRange 0 by decide) e
      simp only [write_temp T1.1 iy] at z
      exact .inr (.inr ⟨.int y, _, _, _, q, iy, set_same, went_set l T1 (Nat.le_refl _) z⟩)
  | .not e, t, k, r, k', r', d, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Exp.At] at L; obtain ⟨k1, r1, d1, rfl, L1, T, hk, rfl, rfl, rfl⟩ := L
    have rg := L1.range
    rcases eval_told L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .notTrap q, f⟩)
    obtain ⟨x, rfl⟩ := bool_of hv
    refine told_after hg W (by omega : r ≤ d) ?_
    rcases one W.run hg hk with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_bool rg.2.2 hd, write_temp T.1 (bool_ok _)] at z
    exact .inr (.inr ⟨_, _, _, _, .not q, bool_ok _, set_same, went_set l T (Nat.le_refl _) z⟩)
  | .bin op a b, t, k, r, k', r', d, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Exp.At] at L; obtain ⟨u, k1, r1, d1, k2, r2, d2, L1, L2, B⟩ := L
    have g1 := L1.range
    have g2 := L2.range
    rcases eval_told L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q1, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .binLeft q, f⟩)
    have ln := W.less
    refine told_after hg W (by omega : r ≤ r1) ?_
    rcases eval_told L2 (by omega) (W.match M) F W.run with z | ⟨x, q, f⟩ | ⟨w, ρ2, n2, c2, q2, hw, hd2, V⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .binRight q1 q, f⟩)
    refine told_after hg V (by omega : r1 ≤ r2) ?_
    exact told_mono hg (bin_told hg B hv hw ((V.low d1 (by omega)).trans hd) hd2 g1.2.2 g2.2.2 V.run) fun x e => .bin q1 q2 e
  | .and a b, t, k, r, k', r', d, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Exp.At] at L; obtain ⟨k1, r1, d1, k2, d2, rfl, L1, T, T1, h0, h1, h2, h3, L2, h4, rfl, rfl⟩ := L
    have g1 := L1.range
    have g2 := L2.range
    rcases eval_told L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q1, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .andTrap q, f⟩)
    have ln := W.less
    obtain ⟨x, rfl⟩ := bool_of hv
    refine told_after hg W (by omega : r ≤ d) ?_
    rcases one W.run hg h0 with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_bool g1.2.2 hd, goto] at z
    refine told_after hg (went_jump l z) (Nat.le_refl _) ?_
    cases x with
    | false =>
      rcases one z hg h1 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, write_temp T1.1 (bool_ok _)] at z
      refine told_after hg (went_set l T1 (Nat.le_succ _) z) (Nat.le_refl _) ?_
      rcases one z hg h2 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, read_reg T1.1 set_same, write_temp T.1 (bool_ok _)] at z
      refine told_after hg (went_set l T (Nat.le_refl _) z) (Nat.le_refl _) ?_
      rcases one z hg h3 with z | ⟨m, l, z⟩
      · exact .inl z
      exact .inr (.inr ⟨_, _, _, _, .andFalse q1, bool_ok _, set_same, went_jump l z⟩)
    | true =>
      rcases eval_told L2 (by omega) (W.match M) F z with z | ⟨x, q, f⟩ | ⟨w, ρ2, n2, c2, q2, hw, hd2, V⟩
      · exact .inl z
      · exact .inr (.inl ⟨x, .andTrue q1 q, f⟩)
      refine told_after hg (V.lower (show d ≤ d + 2 by omega)) (Nat.le_refl _) ?_
      rcases one V.run hg h4 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, read_reg g2.2.2 hd2, write_temp T.1 hw] at z
      exact .inr (.inr ⟨w, _, _, _, .andTrue q1 q2, hw, set_same, went_set l T (Nat.le_refl _) z⟩)
  | .or a b, t, k, r, k', r', d, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Exp.At] at L; obtain ⟨k1, r1, d1, k2, d2, rfl, L1, T, T1, h0, h1, h2, h3, L2, h4, rfl, rfl⟩ := L
    have g1 := L1.range
    have g2 := L2.range
    rcases eval_told L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q1, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .orTrap q, f⟩)
    have ln := W.less
    obtain ⟨x, rfl⟩ := bool_of hv
    refine told_after hg W (by omega : r ≤ d) ?_
    rcases one W.run hg h0 with z | ⟨m, l, z⟩
    · exact .inl z
    simp only [exec, read_bool g1.2.2 hd, goto] at z
    refine told_after hg (went_jump l z) (Nat.le_refl _) ?_
    cases x with
    | true =>
      rcases one z hg h1 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, write_temp T1.1 (bool_ok _)] at z
      refine told_after hg (went_set l T1 (Nat.le_succ _) z) (Nat.le_refl _) ?_
      rcases one z hg h2 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, read_reg T1.1 set_same, write_temp T.1 (bool_ok _)] at z
      refine told_after hg (went_set l T (Nat.le_refl _) z) (Nat.le_refl _) ?_
      rcases one z hg h3 with z | ⟨m, l, z⟩
      · exact .inl z
      exact .inr (.inr ⟨_, _, _, _, .orTrue q1, bool_ok _, set_same, went_jump l z⟩)
    | false =>
      rcases eval_told L2 (by omega) (W.match M) F z with z | ⟨x, q, f⟩ | ⟨w, ρ2, n2, c2, q2, hw, hd2, V⟩
      · exact .inl z
      · exact .inr (.inl ⟨x, .orFalse q1 q, f⟩)
      refine told_after hg (V.lower (show d ≤ d + 2 by omega)) (Nat.le_refl _) ?_
      rcases one V.run hg h4 with z | ⟨m, l, z⟩
      · exact .inl z
      simp only [exec, read_reg g2.2.2 hd2, write_temp T.1 hw] at z
      exact .inr (.inr ⟨w, _, _, _, .orFalse q1 q2, hw, set_same, went_set l T (Nat.le_refl _) z⟩)
  | .call f args, t, k, r, k', r', d, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Exp.At] at L; obtain ⟨fn, k1, r1, ds, hf, ht, L1, T, hk, rfl, rfl, rfl⟩ := L
    have up := L1.up
    rcases args_told L1 hn M F h with z | ⟨x, q, f⟩ | ⟨vs, ρ1, n1, c1, q1, ha, ln, low, vars, run1⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .argsTrap q, f⟩)
    rcases call_told hg IH hc hf hk ha (by omega) run1 with z | ⟨x, q, f⟩ | ⟨v, n2, l, q, pr, regs, pc, c2, B⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .callTrap q1 q, f⟩)
    rw [ht] at pr
    cases v with
    | none => exact pr.elim
    | some v =>
      have hw : writeReg g ρ1 d v = .ok (setReg ρ1 d v) := by
        have h : g.regTypes[d]? = some t := T.1
        have pr : ValOk v t := pr
        simp only [writeReg, h, if_pos pr]
      simp only [doReturn, hg, hw] at B
      exact .inr (.inr ⟨v, _, n2, c2, .call q1 q, pr, set_same, fun q hq => (set_other (by omega)).trans (low q hq), fun x q hx => (set_other (by rintro rfl; exact T.2 x hx)).trans (vars x q hx), by omega, B⟩)
/-- **Arguments,** from left to right. -/
theorem args_told : ∀ {as : Args} {ts k r k' r' ds}, as.At (ctx g reg fns) ts k r k' r' ds → ∀ {n ρ env dst R c o}, n ≤ N → Match (ctx g reg fns) ρ env → Fit (ctx g reg fns) env →
    run P lim n ⟨⟨i, k, ρ, dst⟩, R, c⟩ = some o → ToldArgs (g := g) P lim (ctx g reg fns) i dst R o n r k' ρ ts ds (EvalArgs fns env as)
  | .nil, ts, k, r, k', r', ds, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Args.At] at L; obtain ⟨rfl, rfl, rfl, rfl⟩ := L
    exact .inr (.inr ⟨[], ρ, n, c, .nil, rfl, Nat.le_refl _, fun _ _ => rfl, fun _ _ _ => rfl, h⟩)
  | .cons e rest, ts, k, r, k', r', ds, L, n, ρ, env, dst, R, c, o, hn, M, F, h => by
    simp only [Args.At] at L; obtain ⟨t, ts', k1, r1, d, ds', rfl, rfl, L1, L2⟩ := L
    have g1 := L1.range
    rcases eval_told L1 hn M F h with z | ⟨x, q, f⟩ | ⟨v, ρ1, n1, c1, q1, hv, hd, W⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .head q, f⟩)
    have ln := W.less
    rcases args_told L2 (by omega) (W.match M) F W.run with z | ⟨x, q, f⟩ | ⟨vs, ρ2, n2, c2, q2, ha, ln2, low, vars, run2⟩
    · exact .inl z
    · exact .inr (.inl ⟨x, .tail q1 q, f⟩)
    refine .inr (.inr ⟨v :: vs, ρ2, n2, c2, .cons q1 q2, ?_, by omega, fun q hq => (low q (by omega)).trans (W.low q hq), fun x q hx => (vars x q hx).trans (W.vars x q hx), run2⟩)
    simp only [readArgs, read_reg g1.2.2 ((low d (by omega)).trans hd), if_pos hv, ha]
end
end
end CapstanVerification.Scalar
