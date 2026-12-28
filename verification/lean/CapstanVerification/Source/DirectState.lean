import CapstanVerification.Source.EmitCall
import CapstanVerification.Compiler.Direct.Emit

/-!
The direct backend's own source, first part: how it writes bytes.

Its functions append to a list of bytes and allocate small records that nobody reads again. `Adds c bs h h'`
says just that: from `h` to `h'` the list at `c` gets the bytes `bs`, and every other object stays. The rules
below run a function's body one statement at a time, with the heap known only through such a fact.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator
open Compiler.Direct (Byte bytes le16 le32 le64 n32 le64n)

/-- Evaluate an expression, whose value may still be open. -/
syntax "ev" "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic
macro_rules
  | `(tactic| ev [$ls,*]) => `(tactic| (run_source [decide_true, decide_false, $ls,*]; try rfl))

/-- A byte as the source holds it. -/
def byteVal (b : Byte) : Val := .int b.toNat

structure Adds (c : Nat) (bs : List Byte) (h h' : Heap) : Prop where
  code : ∀ xs, h[c]? = some (.list xs) → h'[c]? = some (.list (xs ++ bs.map byteVal))
  rest : ∀ a o, a ≠ c → h[a]? = some o → h'[a]? = some o

theorem Adds.refl (c h) : Adds c [] h h := ⟨fun _ e => by simpa using e, fun _ _ _ e => e⟩

theorem Adds.trans {c bs bs' h h' h''} (A : Adds c bs h h') (B : Adds c bs' h' h'') : Adds c (bs ++ bs') h h'' :=
  ⟨fun xs e => by have := B.code _ (A.code xs e); simpa using this, fun a o n e => B.rest a o n (A.rest a o n e)⟩

theorem Adds.of_grows {c h h'} (G : Grows h h') : Adds c [] h h' :=
  ⟨fun _ e => by simpa using G _ _ e, fun _ _ _ e => G _ _ e⟩

theorem Adds.push {h : Heap} {c : Nat} {xs : List Val} (e : h[c]? = some (.list xs)) (b : Byte) :
    Adds c [b] h (h.set c (.list (xs ++ [byteVal b]))) :=
  ⟨fun ys e' => by rw [e] at e'; cases e'; rw [holds_set e]; rfl, fun _ _ n e' => holds_set_ne e' (Ne.symm n)⟩

/-- A list that the older heap does not have may be written. -/
theorem Adds.grows {h0 h h' : Heap} {c bs} (G : Grows h0 h) (hc : h0.length ≤ c) (A : Adds c bs h h') : Grows h0 h' :=
  fun a o e => A.rest a o (by have := lt_of_holds e; omega) (G a o e)

theorem Adds.field {c bs h h' a f v} (A : Adds c bs h h') (n : a ≠ c) (e : fieldOf h[a]? f = .ok v) :
    fieldOf h'[a]? f = .ok v := by
  obtain ⟨x, hx⟩ := fieldOf_ok e; rw [A.rest _ _ n hx, ← hx]; exact e

theorem Adds.listOf {c bs h h' a xs} (A : Adds c bs h h') (n : a ≠ c) (e : listOf h[a]? = .ok xs) :
    Source.listOf h'[a]? = .ok xs := by
  rw [A.rest _ _ n (listOf_ok e)]; rfl

theorem Adds.eq {c bs bs' h h'} (A : Adds c bs h h') (e : bs = bs') : Adds c bs' h h' := e ▸ A

/-- `P bs h`: in `h`, the bytes `bs` have been written to the list at `c`. -/
structure Sink (c : Nat) (P : List Byte → Heap → Prop) : Prop where
  list : ∀ {bs h}, P bs h → ∃ xs, h[c]? = some (.list xs)
  add : ∀ {bs bs' h h'}, P bs h → Adds c bs' h h' → P (bs ++ bs') h'

/-- The list at `c` is a list of the older heap. -/
theorem Sink.of {c : Nat} {h : Heap} (H : ∃ xs, h[c]? = some (.list xs)) : Sink c fun bs h' => Adds c bs h h' :=
  ⟨fun A => let ⟨xs, e⟩ := H; ⟨_, A.code xs e⟩, fun A B => A.trans B⟩

/-! ### Statements -/

theorem Goes_next' {k Q} {env : Env} {h : Heap} (H : Ok (k env h) Q) : Goes k Q (.next, env, h) := H

section
variable {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {n : Nat}
variable {env : Env} {h : Heap} {rest : List Stmt} {Q : Flow × Env × Heap → Prop}

theorem step_decl {x : String} {e : Expr} {v : Val} {h' : Heap} (he : evalE glob call env e h = .ok (v, h'))
    (H : Ok (execs glob call n rest ((x, v) :: env) h') Q) : Ok (execs glob call n (.decl x e :: rest) env h) Q := by
  rw [execs_cons, exec_decl, he]; exact H

theorem step_assign {x : String} {e : Expr} {v : Val} {h' : Heap} {env' : Env} (he : evalE glob call env e h = .ok (v, h'))
    (hx : set env x v = some env') (H : Ok (execs glob call n rest env' h') Q) :
    Ok (execs glob call n (.assign (.var x) e :: rest) env h) Q := by
  rw [execs_cons, exec_assign_var, he]; simp only [ok_bind, hx, orStuck_some]; exact H

theorem step_ite {e : Expr} {a b : List Stmt} {t : Bool} (he : evalE glob call env e h = .ok (.bool t, h))
    (H : Ok (execs glob call n (if t then a else b) env h) (Left env.length (Goes (execs glob call n rest) Q))) :
    Ok (execs glob call n (.ite e a b :: rest) env h) Q := by
  rw [execs_cons, exec_ite, he, ok_andThen]
  simp only [ok_bind, asBool_bool]
  cases t <;> simpa only [if_true, if_false, Bool.false_eq_true, ok_leave] using H

theorem step_block {a : List Stmt}
    (H : Ok (execs glob call n a env h) (Left env.length (Goes (execs glob call n rest) Q))) :
    Ok (execs glob call n (.block a :: rest) env h) Q := by
  rw [execs_cons, exec_block, ok_andThen, ok_leave]; exact H

/-- `for (int x = e; c; x += 1) { body }`, where `e` is `m` and `c` says that `x < N`. `I i` holds before round `i`, of
the variables outside the loop and the heap. The body may return. -/
theorem step_loop {x : String} {e c : Expr} {body : List Stmt} (m N : Nat) (I : Nat → Env → Heap → Prop) (hm : m ≤ N)
    (he : evalE glob call env e h = .ok (.int m, h)) (I0 : I m env h) (hl : ∀ i e h, I i e h → e.length = env.length)
    (hc : ∀ (i : Nat) e h, i ≤ N → I i e h → evalE glob call ((x, .int i) :: e) c h = .ok (.bool (decide (i < N)), h))
    (hb : ∀ (i : Nat) e h, i < N → I i e h → Ok (execs glob call n body ((x, .int i) :: e) h) (Left (((x, .int i) :: e) : Env).length
      fun y => (∃ v, y.1 = .ret v ∧ ∀ e, Q (.ret v, e, y.2.2)) ∨
        ((y.1 = .next ∨ y.1 = .cont) ∧ ∃ e', y.2.1 = (x, .int i) :: e' ∧ I (i + 1) e' y.2.2)))
    (H : ∀ e h', I N e h' → Ok (execs glob call n rest e h') Q) :
    Ok (execs glob call n (.block [.decl x e, .loop c body [.update (.var x) .add (.int 1)]] :: rest) env h) Q := by
  refine step_block (step_decl he ?_)
  rw [execs_cons, exec_loop, ok_andThen]
  refine ok_loop (fun e h' => ∃ (i : Nat) (e' : Env), i ≤ N ∧ e = (x, .int i) :: e' ∧ I i e' h') ?_ _ _ _ ⟨m, env, hm, rfl, I0⟩
  rintro _ h1 ⟨i, e, hi, rfl, p⟩
  rw [hc i e h1 hi p, ok_ok]
  refine ⟨fun h2 => ?_, fun h2 => ?_⟩
  · simp only [Val.bool.injEq, decide_eq_false_iff_not] at h2
    obtain rfl : i = N := by omega
    run_ok [hl _ _ _ p, Nat.add_sub_cancel_left]
    exact H _ _ p
  · simp only [Val.bool.injEq, decide_eq_true_eq] at h2
    rw [ok_leave]
    refine (hb i e h1 h2 p).mono ?_
    rintro ⟨fl, e2, h3⟩ a
    rw [left_eq] at a ⊢
    simp only at a
    rcases a with ⟨v, rfl, a⟩ | ⟨a, e', e1, a3⟩
    · exact a _
    · simp only [e1]
      rcases a with rfl | rfl
      all_goals
        simp only
        run_ok []
        exact fun _ => ⟨i + 1, e', by omega, rfl, a3⟩

/-- The same, for a body that changes no variable outside the loop. -/
theorem step_from {x : String} {e c : Expr} {body : List Stmt} (m N : Nat) (I : Nat → Heap → Prop) (hm : m ≤ N)
    (he : evalE glob call env e h = .ok (.int m, h)) (I0 : I m h)
    (hc : ∀ (i : Nat) h, i ≤ N → I i h → evalE glob call ((x, .int i) :: env) c h = .ok (.bool (decide (i < N)), h))
    (hb : ∀ (i : Nat) h, i < N → I i h → Ok (execs glob call n body ((x, .int i) :: env) h) (Left (((x, .int i) :: env) : Env).length
      fun y => (∃ v, y.1 = .ret v ∧ ∀ e, Q (.ret v, e, y.2.2)) ∨
        ((y.1 = .next ∨ y.1 = .cont) ∧ y.2.1 = (x, .int i) :: env ∧ I (i + 1) y.2.2)))
    (H : ∀ h', I N h' → Ok (execs glob call n rest env h') Q) :
    Ok (execs glob call n (.block [.decl x e, .loop c body [.update (.var x) .add (.int 1)]] :: rest) env h) Q := by
  refine step_loop m N (fun i e h => e = env ∧ I i h) hm he ⟨rfl, I0⟩ (fun _ _ _ p => by rw [p.1]) ?_ ?_ ?_
  · rintro i _ h hi ⟨rfl, p⟩; exact hc i h hi p
  · rintro i _ h hi ⟨rfl, p⟩
    refine (hb i h hi p).mono ?_
    rintro ⟨fl, e2, h3⟩ a
    rcases a with a | ⟨a, e1, a3⟩
    · exact .inl a
    · exact .inr ⟨a, _, e1, rfl, a3⟩
  · rintro _ h ⟨rfl, p⟩; exact H h p

/-- `for (int x = 0; c; x += 1) { body }` -/
theorem step_for {x : String} {c : Expr} {body : List Stmt} (N : Nat) (I : Nat → Heap → Prop) (I0 : I 0 h)
    (hc : ∀ (i : Nat) h, i ≤ N → I i h → evalE glob call ((x, .int i) :: env) c h = .ok (.bool (decide (i < N)), h))
    (hb : ∀ (i : Nat) h, i < N → I i h → Ok (execs glob call n body ((x, .int i) :: env) h) (Left (((x, .int i) :: env) : Env).length
      fun y => (∃ v, y.1 = .ret v ∧ ∀ e, Q (.ret v, e, y.2.2)) ∨
        ((y.1 = .next ∨ y.1 = .cont) ∧ y.2.1 = (x, .int i) :: env ∧ I (i + 1) y.2.2)))
    (H : ∀ h', I N h' → Ok (execs glob call n rest env h') Q) :
    Ok (execs glob call n (.block [.decl x (.int 0), .loop c body [.update (.var x) .add (.int 1)]] :: rest) env h) Q :=
  step_from 0 N I (Nat.zero_le _) (by simp only [evalE]; rfl) I0 hc hb H

/-- A variable that starts with what a call returns. -/
theorem step_decl_call {x f : String} {args : List Expr} {vs : List Val} (ha : evalArgs glob call env args h = .ok (vs, h))
    {A : Val × Heap → Prop} (hf : Ok (call f vs h) A)
    (H : ∀ v h', A (v, h') → Ok (execs glob call n rest ((x, v) :: env) h') Q) :
    Ok (execs glob call n (.decl x (.call f args) :: rest) env h) Q := by
  rw [execs_cons, exec_decl, ok_andThen]
  simp only [evalE, ha, ok_bind, ok_seq]
  refine hf.mono ?_
  rintro ⟨v, h'⟩ a
  simp only [ok_ok]
  exact H v h' a

/-- A call for its effect. -/
theorem step_call {f : String} {args : List Expr} {vs : List Val} (ha : evalArgs glob call env args h = .ok (vs, h))
    {A : Val × Heap → Prop} (hf : Ok (call f vs h) A)
    (H : ∀ v h', A (v, h') → Ok (execs glob call n rest env h') Q) :
    Ok (execs glob call n (.expr (.call f args) :: rest) env h) Q := by
  rw [execs_cons, exec_expr, ok_andThen]
  simp only [evalE, ha, ok_bind, ok_seq]
  refine hf.mono ?_
  rintro ⟨v, h'⟩ a
  simp only [ok_ok]
  exact H v h' a

variable {c : Nat} {P : List Byte → Heap → Prop} (S : Sink c P) {bs : List Byte}
include S

theorem Sink.push {x : String} {e : Expr} {b : Byte} (hx : get env x = some (.ref c))
    (he : evalE glob call env e h = .ok (byteVal b, h)) (p : P bs h)
    (H : ∀ h', P (bs ++ [b]) h' → Ok (execs glob call n rest env h') Q) :
    Ok (execs glob call n (.expr (.push (.var x) e) :: rest) env h) Q := by
  obtain ⟨xs, hc⟩ := S.list p
  rw [execs_cons, exec_expr]
  simp only [evalE, hx, orStuck_some, ok_bind, he, getList_ref, setList_ref, hc, listOf_list, andThen_next]
  exact H _ (S.add p (.push hc b))

omit S in
theorem byte_int {k : Nat} (hk : k < 256) : Val.int (k : Int) = byteVal (BitVec.ofNat 8 k) := by
  simp only [byteVal, BitVec.toNat_ofNat]; rw [Nat.mod_eq_of_lt (by omega)]

/-- `list.push(e)` for a number `e`. -/
theorem Sink.num {x : String} {e : Expr} (k : Nat) (hx : get env x = some (.ref c))
    (he : evalE glob call env e h = .ok (.int k, h)) (hk : k < 256) (p : P bs h)
    (H : ∀ h', P (bs ++ [BitVec.ofNat 8 k]) h' → Ok (execs glob call n rest env h') Q) :
    Ok (execs glob call n (.expr (.push (.var x) e) :: rest) env h) Q :=
  S.push hx (by rw [he, byte_int hk]) p H

/-- `list.push(k)` for a constant `k`. -/
theorem Sink.lit {x : String} {k : Nat} (hk : k < 256) (hx : get env x = some (.ref c)) (p : P bs h)
    (H : ∀ h', P (bs ++ [BitVec.ofNat 8 k]) h' → Ok (execs glob call n rest env h') Q) :
    Ok (execs glob call n (.expr (.push (.var x) (.int k)) :: rest) env h) Q :=
  S.num k hx (by simp only [evalE]) hk p H

/-- `for (int i = 0; i < l.len(); i += 1) { list.push(l[i]); }`, where `E` is the length and `I` the element. -/
theorem Sink.copy {x : String} {E I : Expr} (l : List Byte) (hx : get env x = some (.ref c)) (hi : ¬"i" = x)
    (p : P bs h)
    (hE : ∀ (i : Nat) bs h, P bs h → evalE glob call (("i", .int i) :: env) E h = .ok (.int l.length, h))
    (hI : ∀ (i : Nat) bs h, P bs h → (hi : i < l.length) →
      evalE glob call (("i", .int i) :: env) I h = .ok (byteVal l[i], h))
    (H : ∀ h', P (bs ++ l) h' → Ok (execs glob call n rest env h') Q) :
    Ok (execs glob call n (.block [.decl "i" (.int 0), .loop (.bin .lt (.var "i") E) [.expr (.push (.var x) I)]
      [.update (.var "i") .add (.int 1)]] :: rest) env h) Q := by
  refine step_block (step_decl (by simp only [evalE]; rfl) ?_)
  rw [execs_cons, exec_loop, ok_andThen]
  refine ok_loop (fun e h' => ∃ i : Nat, i ≤ l.length ∧ e = ("i", .int i) :: env ∧ P (bs ++ l.take i) h') ?_ _ _ _
    ⟨0, by omega, rfl, by simpa using p⟩
  rintro _ h1 ⟨i, hi1, rfl, p1⟩
  have e1 := hE i _ _ p1
  run_ok [e1, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
  refine ⟨fun h2 => ?_, fun h2 => ?_⟩
  · simp only [execs_nil, ok_ok, left_eq, goes_next, List.length_cons, Nat.add_sub_cancel_left, List.drop_succ_cons, List.drop_zero]
    refine H _ ?_
    rwa [List.take_of_length_le (by omega)] at p1
  · have h3 : i < l.length := by omega
    obtain ⟨xs, hc⟩ := S.list p1
    run_ok [hx, hi, hI i _ _ p1 h3, hc]
    refine fun _ => ⟨i + 1, by omega, rfl, ?_⟩
    have := S.add p1 (.push hc l[i])
    rw [List.take_succ, List.getElem?_eq_getElem h3]
    simpa using this
end

/-! ### Fields -/

/-- The low `w` bytes of `x`, the lowest first. -/
def lowBytes (x w : Nat) : List Byte := (List.range w).map fun i => BitVec.ofNat 8 (x / 256 ^ i)

theorem lowBytes_succ (x w : Nat) : lowBytes x (w + 1) = lowBytes x w ++ [BitVec.ofNat 8 (x / 256 ^ w)] := by
  simp [lowBytes, List.range_succ]

theorem cast2 : ((2 : Nat) : Int) = 2 := id rfl
theorem cast4 : ((4 : Nat) : Int) = 4 := id rfl
theorem cast8 : ((8 : Nat) : Int) = 8 := id rfl

/-- `native_binary_field` -/
theorem binary_field_ok {x w : Nat} (hx : w = 2 ∧ x < 65536 ∨ w = 4 ∧ x < 4294967296 ∨ w = 8)
    (h : Heap) (n : Nat) : Ok (callN program n "native_binary_field" [.int x, .int w] h) fun r =>
      Grows h r.2 ∧ ∃ a b, r.1 = .ref a ∧ h.length ≤ a ∧ h.length ≤ b ∧ fieldOf r.2[a]? "bytes" = .ok (.ref b) ∧
        listOf r.2[b]? = .ok ((lowBytes x w).map byteVal) := by
  refine ok_call (g := native_binary_field) rfl rfl (fun n => ?_) n
  simp only [native_binary_field]
  have e1 : ¬(x : Int) < 0 := by omega
  have e2 : w = 4 → ¬(4294967295 : Int) < x := by omega
  have e3 : w = 2 → ¬(65535 : Int) < x := by omega
  have main : Ok (loopN (globVal program n) (callN program n) n (.bin .lt (.var "i") (.var "width"))
      [.expr (.push (.var "bytes") (.bin .rem (.var "value") (.int 256))),
        .assign (.var "value") (.bin .div (.var "value") (.int 256))] [.update (.var "i") .add (.int 1)] n
      [("i", .int 0), ("bytes", .ref h.length), ("value", .int x), ("width", .int w)] (h ++ [.list []])) fun r =>
      r.1 = .next ∧ Grows h r.2.2 ∧ r.2.2[h.length]? = some (.list ((lowBytes x w).map byteVal)) ∧
        ∃ i y, r.2.1 = [("i", .int i), ("bytes", .ref h.length), ("value", .int y), ("width", .int w)] := by
    refine ok_loop (fun e h' => ∃ i : Nat, i ≤ w ∧ e = [("i", .int i), ("bytes", .ref h.length),
      ("value", .int (x / 256 ^ i : Nat)), ("width", .int w)] ∧ Grows h h' ∧
      h'[h.length]? = some (.list ((lowBytes x i).map byteVal))) ?_ _ _ _
      ⟨0, by omega, by simp, grows_append _ _, by rw [holds_new]; rfl⟩
    rintro _ h1 ⟨i, hi, rfl, G, hb⟩
    run_ok [Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
    refine ⟨fun h2 => ?_, fun h2 => ?_⟩
    · obtain rfl : i = w := by omega
      exact ⟨G, hb, _, _, rfl⟩
    · have m : ((x / 256 ^ i : Nat) : Int).tmod 256 = ((x / 256 ^ i % 256 : Nat) : Int) := rfl
      have d : ((x / 256 ^ i : Nat) : Int).tdiv 256 = ((x / 256 ^ (i + 1) : Nat) : Int) := by
        rw [Nat.pow_succ, ← Nat.div_div_eq_div_mul]; rfl
      run_ok [hb, m, d]
      refine fun _ _ _ => ⟨i + 1, by omega, rfl, G.set (Nat.le_refl _) _, ?_⟩
      rw [holds_set hb, lowBytes_succ]
      simp [byteVal]
  rcases hx with ⟨rfl, hx⟩ | ⟨rfl, hx⟩ | rfl
  all_goals
    simp only [cast2, cast4, cast8] at main
    run_ok [e1, e2, e3, cast2, cast4, cast8, ok_seq]
    refine main.mono ?_
    rintro ⟨_, _, h1⟩ ⟨rfl, G, hb, i, y, rfl⟩
    run_ok [goes_next]
    refine ⟨G.put _, _, h.length, rfl, G.size, Nat.le_refl _, ?_, ?_⟩
    · rw [holds_new]; rfl
    · rw [holds_append hb]; rfl

/-- `native_elf_field` -/
theorem elf_field_ok {x w c : Nat} (hx : w = 2 ∧ x < 65536 ∨ w = 4 ∧ x < 4294967296 ∨ w = 8) {h : Heap}
    (hc : ∃ xs, h[c]? = some (.list xs)) (n : Nat) :
    Ok (callN program n "native_elf_field" [.ref c, .int x, .int w] h) fun r => Adds c (lowBytes x w) h r.2 := by
  refine ok_call (g := native_elf_field) rfl rfl (fun n => ?_) n
  simp only [native_elf_field]
  rw [execs_cons, exec_decl, ok_andThen]
  simp only [evalE, evalArgs, get, String.reduceEq, if_true, if_false, reduceIte, orStuck_some, ok_bind]
  rw [ok_seq]
  refine (binary_field_ok hx h n).mono ?_
  rintro ⟨_, h1⟩ ⟨G, a, b, rfl, na, nb, ha, hb⟩
  simp only at G ha hb
  rw [ok_ok, goes_next]
  have hl : c < h.length := let ⟨_, e⟩ := hc; lt_of_holds e
  have hc1 : ∃ xs, h1[c]? = some (.list xs) := let ⟨xs, e⟩ := hc; ⟨xs, G _ _ e⟩
  have rd : ∀ bs h2, Adds c bs h1 h2 → fieldOf h2[a]? "bytes" = .ok (.ref b) ∧
      listOf h2[b]? = .ok ((lowBytes x w).map byteVal) := fun bs h2 A =>
    ⟨A.field (by omega) ha, A.listOf (by omega) hb⟩
  refine (Sink.of hc1).copy (lowBytes x w) rfl (by decide) (.refl _ _) (fun i bs h2 A => ?_) (fun i bs h2 A hi => ?_) fun h2 A => ?_
  · run_source [(rd _ _ A).1, (rd _ _ A).2, List.length_map]
  · run_source [(rd _ _ A).1]
    rw [index_vals (rd _ _ A).2]
    simp [hi, ok_bind]
  · simp only [execs_nil, ok_ok, returned_next]
    exact (Adds.of_grows G).trans A

theorem lowBytes2 (x : Nat) : lowBytes x 2 = le16 x := by simp [lowBytes, List.range_succ, le16, bytes]

theorem lowBytes4 (x : Nat) : lowBytes x 4 = n32 x := by
  simp only [lowBytes, List.range_succ, List.range_zero, n32, le32, List.nil_append, List.map_append, List.map_cons, List.map_nil,
    List.cons_append, List.cons.injEq, and_true]
  refine ⟨?_, ?_, ?_, ?_⟩ <;> apply BitVec.eq_of_toNat_eq <;>
    simp only [BitVec.toNat_ofNat, BitVec.extractLsb'_toNat, Nat.shiftRight_eq_div_pow] <;> omega

theorem lowBytes8 (x : Nat) : lowBytes x 8 = le64n x := by
  simp only [lowBytes, List.range_succ, List.range_zero, le64n, le64, List.nil_append, List.map_append, List.map_cons, List.map_nil,
    List.cons_append, List.cons.injEq, and_true]
  refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩ <;> apply BitVec.eq_of_toNat_eq <;>
    simp only [BitVec.toNat_ofNat, BitVec.extractLsb'_toNat, Nat.shiftRight_eq_div_pow] <;> omega

section
variable {n : Nat} {env : Env} {h : Heap} {rest : List Stmt} {Q : Flow × Env × Heap → Prop}
variable {c : Nat} {P : List Byte → Heap → Prop} (S : Sink c P) {bs : List Byte} {x : String} {e : Expr}
include S

/-- `f(list, …);` where `f` adds the bytes `l` -/
theorem Sink.call {f : String} {args : List Expr} {vs : List Val} (l : List Byte)
    (hf : ∀ h n, (∃ xs, h[c]? = some (.list xs)) → Ok (callN program n f vs h) fun r => Adds c l h r.2)
    (p : P bs h) (ha : evalArgs (globVal program n) (callN program n) env args h = .ok (vs, h))
    (H : ∀ h', P (bs ++ l) h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n (.expr (.call f args) :: rest) env h) Q :=
  step_call ha (hf h n (S.list p)) fun _ _ a => H _ (S.add p a)

theorem Sink.f2 (k : Nat) (hx : get env x = some (.ref c))
    (he : evalE (globVal program n) (callN program n) env e h = .ok (.int k, h)) (hk : k < 65536) (p : P bs h)
    (H : ∀ h', P (bs ++ le16 k) h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n (.expr (.call "native_elf_field" [.var x, e, .int 2]) :: rest) env h) Q :=
  S.call _ (fun _ n hc => lowBytes2 k ▸ elf_field_ok (w := 2) (by omega) hc n) p
    (by simp only [evalArgs, evalE, hx, orStuck_some, ok_bind, he]; rfl) H

theorem Sink.f4 (k : Nat) (hx : get env x = some (.ref c))
    (he : evalE (globVal program n) (callN program n) env e h = .ok (.int k, h)) (hk : k < 4294967296) (p : P bs h)
    (H : ∀ h', P (bs ++ n32 k) h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n (.expr (.call "native_elf_field" [.var x, e, .int 4]) :: rest) env h) Q :=
  S.call _ (fun _ n hc => lowBytes4 k ▸ elf_field_ok (w := 4) (by omega) hc n) p
    (by simp only [evalArgs, evalE, hx, orStuck_some, ok_bind, he]; rfl) H

theorem Sink.f8 (k : Nat) (hx : get env x = some (.ref c))
    (he : evalE (globVal program n) (callN program n) env e h = .ok (.int k, h)) (p : P bs h)
    (H : ∀ h', P (bs ++ le64n k) h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n (.expr (.call "native_elf_field" [.var x, e, .int 8]) :: rest) env h) Q :=
  S.call _ (fun _ n hc => lowBytes8 k ▸ elf_field_ok (w := 8) (by omega) hc n) p
    (by simp only [evalArgs, evalE, hx, orStuck_some, ok_bind, he]; rfl) H

theorem Sink.lit2 {k : Nat} (hk : k < 65536) (hx : get env x = some (.ref c)) (p : P bs h)
    (H : ∀ h', P (bs ++ le16 k) h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n (.expr (.call "native_elf_field" [.var x, .int k, .int 2]) :: rest) env h) Q :=
  S.f2 k hx (by simp only [evalE]) hk p H

theorem Sink.lit4 {k : Nat} (hk : k < 4294967296) (hx : get env x = some (.ref c)) (p : P bs h)
    (H : ∀ h', P (bs ++ n32 k) h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n (.expr (.call "native_elf_field" [.var x, .int k, .int 4]) :: rest) env h) Q :=
  S.f4 k hx (by simp only [evalE]) hk p H

theorem Sink.lit8 {k : Nat} (hx : get env x = some (.ref c)) (p : P bs h)
    (H : ∀ h', P (bs ++ le64n k) h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n (.expr (.call "native_elf_field" [.var x, .int k, .int 8]) :: rest) env h) Q :=
  S.f8 k hx (by simp only [evalE]) p H
end

end CapstanVerification.Source
