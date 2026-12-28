import CapstanVerification.Source.DirectInstr
import CapstanVerification.Compiler.Direct.Layout

/-!
The direct backend's own source, seventh part: a distance as four bytes, and the program file around the code.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Direct (Byte bytes le16 le32 le64 n32 le64n)

attribute [local irreducible] execs exec Ok callN

/-- What the functions of this part return: a new record with `ok` and, if that is true, bytes that are `good`. -/
def Gives (h : Heap) (good : List Byte → Prop) (r : Val × Heap) : Prop :=
  Grows h r.2 ∧ ∃ a b ok, r.1 = .ref a ∧ h.length ≤ a ∧ fieldOf r.2[a]? "ok" = .ok (.bool ok) ∧ fieldOf r.2[a]? "bytes" = .ok (.ref b) ∧
    (ok = true → h.length ≤ b ∧ ∃ bs, listOf r.2[b]? = .ok (bs.map byteVal) ∧ good bs)

theorem gives_new {h h' : Heap} (G : Grows h h') {s : String} {b : Nat} {ok : Bool} {good : List Byte → Prop}
    (H : ok = true → h.length ≤ b ∧ ∃ bs, h'[b]? = some (.list (bs.map byteVal)) ∧ good bs) :
    Gives h good (.ref h'.length, h' ++ [.struct s [("ok", .bool ok), ("bytes", .ref b)]]) := by
  refine ⟨G.put _, _, b, ok, rfl, G.size, by simp only [holds_new]; rfl, by simp only [holds_new]; rfl, fun e => ?_⟩
  obtain ⟨h1, bs, h2, h3⟩ := H e
  exact ⟨h1, bs, by rw [holds_append h2]; rfl, h3⟩

/-- A byte of a list. -/
theorem byte_index {h : Heap} {a : Nat} {l : List Byte} (hl : listOf h[a]? = .ok (l.map byteVal)) {i : Nat} (hi : i < l.length) :
    getIndex h (.ref a) (.int i) = .ok (.int l[i].toNat) := by
  rw [index_vals hl]; simp [hi, byteVal]

theorem byte_lt (b : Byte) : decide ((b.toNat : Int) < 0) = false := by simp
theorem byte_gt (b : Byte) : decide ((b.toNat : Int) > 255) = false := by have := b.isLt; simp; omega

/-- To prove what a condition of comparisons is. -/
macro "cond_eq" : tactic => `(tactic| (
  repeat' split
  all_goals first
    | rfl
    | (simp only [Except.ok.injEq, Prod.mk.injEq, Val.bool.injEq, and_true]; rw [decide_eq_decide]; omega)
    | exact absurd ‹_› (by omega)
    | (exfalso; omega)
    | (simp only [Except.ok.injEq, Prod.mk.injEq, Val.bool.injEq, and_true, decide_eq_true_eq, decide_eq_false_iff_not]; omega)))

theorem step_update {glob : String → R Val} {call : String → List Val → Heap → R (Val × Heap)} {n : Nat} {env env' : Env} {h : Heap}
    {rest : List Stmt} {Q : Flow × Env × Heap → Prop} {x : String} {op : BinOp} {e : Expr} {u v w : Val}
    (hx : get env x = some u) (he : evalE glob call env e h = .ok (v, h)) (hb : binop op u v = .ok w) (hs : set env x w = some env')
    (H : Ok (execs glob call n rest env' h) Q) : Ok (execs glob call n (.update (.var x) op e :: rest) env h) Q := by
  rw [execs_cons, exec_update_var, hx]
  simp only [orStuck_some, ok_bind, he, hb, hs, andThen_next]; exact H

/-- **The program file.** `native_elf64_image_with_stack(code, 0, true)` puts the header before the code. -/
theorem elf_image_ok {h : Heap} {cl : Nat} {l : List Byte} (hl : listOf h[cl]? = .ok (l.map byteVal)) (n : Nat) :
    Ok (callN program n "native_elf64_image_with_stack" [.ref cl, .int 0, .bool true] h)
      (Gives h fun bs => bs = Direct.header l.length ++ l ∧ l.length ≤ 1048576) := by
  have hcl := lt_of_holds (listOf_ok hl)
  refine ok_call (g := native_elf64_image_with_stack) rfl rfl (fun n => ?_) n
  simp only [native_elf64_image_with_stack]
  refine step_decl (by ev []) ?_
  have G : Grows h (h ++ [.list []]) := grows_append h _
  have hc : (h ++ [Obj.list []])[h.length]? = some (.list []) := holds_new _ _ _
  generalize h ++ [Obj.list []] = h1 at G hc ⊢
  refine step_decl (by ev [G.list hl, List.length_map]) ?_
  by_cases ht : 1 ≤ l.length ∧ l.length ≤ 1048576
  case neg =>
    refine step_then (by ev []; cond_eq) ?_
    run_ok []
    exact gives_new G (fun h => by cases h)
  refine step_skip (by ev []; cond_eq) ?_
  refine step_for l.length (fun _ h' => h' = h1) rfl (fun i h' hi e => ?_) (fun i h' hi e => ?_) (fun h' e => ?_)
  · ev []; simp
  · subst e
    · refine step_skip (by ev [byte_index (G.list hl) hi, byte_lt, byte_gt]) ?_
      fin
      exact .inr ⟨.inl trivial, trivial, trivial⟩
  subst e
  refine step_decl (by ev []) ?_
  refine step_decl (by ev []) ?_
  refine step_then (by ev []) ?_
  refine step_update (w := .int 2) rfl (by ev []) (by ev [fits (x := 1 + 1) (by decide) (by decide)]) rfl ?_
  fin
  refine step_decl (v := .int 176) (by ev [fits (x := 2 * 56) (by decide) (by decide), fits (x := 64 + 2 * 56) (by decide) (by decide)]) ?_
  refine step_decl (v := .int (176 + l.length : Nat)) (by ev [fits (x := (176 : Int) + l.length) (by omega) (by omega)]) ?_
  have hc0 := lt_of_holds hc
  have S := Sink.of ⟨_, hc⟩
  have A := Adds.refl h.length h'
  iterate 7 push S
  refine step_from 7 16 (fun i h2 => 7 ≤ i ∧ Adds h.length (bytes [127, 69, 76, 70, 2, 1, 1] ++ List.replicate (i - 7) 0) h' h2) (by decide)
    (by ev []) ⟨by decide, Adds.eq (by assumption) (by simp [bytes])⟩ (fun i h2 hi e => ?_) (fun i h2 hi e => ?_) (fun h2 e => ?_)
  · ev []; cond_eq
  · refine S.lit (k := 0) (by decide) rfl e.2 fun h2 A => ?_
    fin
    refine .inr ⟨.inl trivial, trivial, by have := e.1; omega, A.eq ?_⟩
    rw [show i + 1 - 7 = (i - 7) + 1 by have := e.1; omega, List.replicate_succ', List.append_assoc]; rfl
  replace e : Adds _ _ h' h2 := e.2
  iterate 3 push S
  refine S.f8 (4194304 + 176) rfl (by ev [fits (x := 4194304 + 176) (by decide) (by decide)]) (by assumption) fun _ _ => ?_
  iterate 5 push S
  refine S.f2 2 rfl (by ev []) (by decide) (by assumption) fun _ _ => ?_
  iterate 6 push S
  refine S.f8 4194304 rfl (by ev []) (by assumption) fun _ _ => ?_
  refine S.f8 4194304 rfl (by ev []) (by assumption) fun _ _ => ?_
  refine S.f8 (176 + l.length) rfl (by ev []) (by assumption) fun _ _ => ?_
  refine S.f8 (176 + l.length) rfl (by ev []) (by assumption) fun _ _ => ?_
  push S
  refine step_then (by ev []) ?_
  push S
  refine S.lit4 (by decide) rfl (by assumption) fun h2 A => ?_
  obtain ⟨B, hB, A⟩ : ∃ B, B = _ ∧ Adds h.length B h' h2 := ⟨_, rfl, A⟩
  refine step_for 5 (fun i h2 => Adds h.length (B ++ (List.replicate i (le64n 0)).flatten) h' h2)
    (A.eq (by simp)) (fun i h2 hi e => ?_) (fun i h2 hi e => ?_) (fun h2 e => ?_)
  · ev []; cond_eq
  · refine S.f8 0 rfl (by ev []) e fun h2 A => ?_
    fin
    refine .inr ⟨.inl trivial, trivial, A.eq ?_⟩
    rw [List.replicate_succ', List.append_assoc]; simp
  replace e : Adds _ _ h' h2 := e
  push S
  fin
  rename_i h3 A
  replace A : Adds h.length (Direct.header l.length) h' h3 := A.eq (by
    rw [hB]
    simp only [Direct.header, bytes, List.map_cons, List.map_nil, List.append_assoc, List.cons_append, List.nil_append,
      List.replicate, List.flatten, Nat.reduceSub, Nat.reduceAdd]
    rfl)
  refine step_skip (by ev [A.code _ hc, Direct.header_length, List.length_map]) ?_
  have hcl3 : ∀ {bs h4}, Adds h.length bs h' h4 → listOf h4[cl]? = .ok (l.map byteVal) := fun A => A.listOf (by omega) (G.list hl)
  refine S.copy l rfl (by decide) A (fun i bs h4 A => by ev []) (fun i bs h4 A hi => by ev [byte_index (hcl3 A) hi]) fun h4 A => ?_
  run_ok []
  exact gives_new (A.grows G (Nat.le_refl _)) fun _ => ⟨Nat.le_refl _, _, A.code _ hc, rfl, ht.2⟩

end CapstanVerification.Source
