import CapstanVerification.Scalar.Works

/-!
# The meaning gives one answer, and the theorem says something

Two checks on the specification itself. `Call.det`: a function called with the same values never means two things. And
`countdown_gives_zero`: a small program with a loop, whose instructions are given in full, meets `ProgramAt`, so the
theorem `program_works` is not true for want of programs.
-/

namespace CapstanVerification.Scalar

open Compiler Compiler.Ccam
open CapstanVerification (Ty Val)

/-- Compare a premise of one derivation with the same premise of the other. -/
local macro "same " A:term : tactic => `(tactic| try (have e := $A _ (by assumption); cases e))

/-- **A call means one thing.** -/
theorem Call.det {P f vs r r'} (h : Call P f vs r) (h' : Call P f vs r') : r = r' :=
  Call.rec (P := P) (motive_1 := fun env e r _ => ∀ r', Eval P env e r' → r = r') (motive_2 := fun env e r _ => ∀ r', EvalArgs P env e r' → r = r')
    (motive_3 := fun f vs r _ => ∀ r', Call P f vs r' → r = r') (motive_4 := fun env s r _ => ∀ r', Run P env s r' → r = r')
    (motive_5 := fun env c st s r _ => ∀ r', Loop P env c st s r' → r = r')
    -- int
    (fun _ h => by cases h; rfl)
    -- bool
    (fun _ h => by cases h; rfl)
    -- var
    (fun a _ h => by cases h <;> simp_all)
    -- unset
    (fun a _ h => by cases h <;> simp_all)
    -- neg
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- negTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- not
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- notTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- bin
    (fun a b c A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B; simp_all)
    -- binLeft
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- binRight
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B; rfl)
    -- andFalse
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- andTrue
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A; exact B _ (by assumption))
    -- andTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- orTrue
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- orFalse
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A; exact B _ (by assumption))
    -- orTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- call
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B; rfl)
    -- callTrap
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B; rfl)
    -- argsTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- nil
    (fun _ h => by cases h; rfl)
    -- cons
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B; rfl)
    -- head
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- tail
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B; rfl)
    -- ret
    (fun f a A _ h => by
      dsimp only at A; clear a
      cases h <;> (rename_i f' _; cases f.symm.trans f') <;> same A; rfl)
    -- fall
    (fun f z a A _ h => by
      dsimp only at A; clear a
      cases h <;> cases f.symm.trans (by assumption) <;> same A <;> simp_all)
    -- missing
    (fun f z a A _ h => by
      dsimp only at A; clear a
      cases h <;> cases f.symm.trans (by assumption) <;> same A <;> simp_all)
    -- trap
    (fun f a A _ h => by
      dsimp only at A; clear a
      cases h <;> cases f.symm.trans (by assumption) <;> same A; rfl)
    -- skip
    (fun _ h => by cases h; rfl)
    -- seq
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A
      · exact B _ (by assumption)
      · contradiction)
    -- seqLeave
    (fun a n A _ h => by dsimp only at A; clear a; cases h <;> same A <;> first | rfl | contradiction)
    -- seqTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- decl
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- declTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- assign
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- assignTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- update
    (fun x a c A _ h => by dsimp only at A; clear a; cases h <;> same A <;> simp_all)
    -- updateCheck
    (fun x a c A _ h => by dsimp only at A; clear a; cases h <;> same A <;> simp_all)
    -- updateTrap
    (fun x a A _ h => by dsimp only at A; clear a; cases h <;> same A <;> simp_all)
    -- updateUnset
    (fun x _ h => by cases h <;> simp_all)
    -- call
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B; rfl)
    -- callTrap
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B; rfl)
    -- argsTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- ret
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- retTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- retVoid
    (fun _ h => by cases h; rfl)
    -- brk
    (fun _ h => by cases h; rfl)
    -- cont
    (fun _ h => by cases h; rfl)
    -- iteTrue
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A; exact B _ (by assumption))
    -- iteFalse
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A; exact B _ (by assumption))
    -- iteTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- while
    (fun a A _ h => by dsimp only at A; clear a; cases h; exact A _ (by assumption))
    -- for
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A; exact B _ (by assumption))
    -- forTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- done
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- condTrap
    (fun a A _ h => by dsimp only at A; clear a; cases h <;> same A; rfl)
    -- turn
    (fun a b f d l A B D L _ h => by
      dsimp only at A B D L; clear a b d l
      cases h <;> same A <;> same B <;> same D <;> first | exact L _ (by assumption) | simp_all)
    -- stepTrap
    (fun a b f d A B D _ h => by
      dsimp only at A B D; clear a b d
      cases h <;> same A <;> same B <;> same D <;> first | rfl | simp_all)
    -- brk
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B <;> first | rfl | simp_all)
    -- ret
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B <;> first | rfl | simp_all)
    -- bodyTrap
    (fun a b A B _ h => by
      dsimp only at A B; clear a b
      cases h <;> same A <;> same B; rfl)
    h r' h'

/-- A program that has a value never shows another value, and never fails a check. -/
theorem program_shows {P : Program} {fns : List Fn} (A : ProgramAt fns P) {fn : Fn} (he : fns[P.entry]? = some fn) (hp : fn.params = []) {lim : Limits} {o : Outcome} (h : Runs P lim o)
    {v : Option Val} (hv : Call fns P.entry [] (.ok v)) : Over o ∨ o = shown v := by
  rcases program_works A he hp h with z | ⟨t, q, -⟩ | ⟨w, q, z⟩
  · exact .inl z
  · cases hv.det q
  · cases hv.det q; exact .inr z

/-- `int main() { int x = 3; while (x > 0) { x -= 1; } return x; }`, where `x` is binding 7. -/
def countdown : Fn := ⟨[], some .int,
  .seq (.decl 7 (.int 3)) (.seq (.while (.bin .gt (.var 7) (.int 0)) (.update .sub 7 (.int 1))) (.ret (.var 7)))⟩

/-- Its instructions, in the form that `ccam_lowering.cap` gives them. -/
def countdownCode : Func := {
  name := "main", paramCount := 0, regTypes := [.int, .int, .int, .int, .bool, .int, .int, .int, .int], retType := some .int
  code := [.constI 0 3, .move 1 0, .move 2 1, .constI 3 0, .cmp .lt 4 3 2, .branch 4 6 11, .move 5 1, .constI 6 1, .arith .sub 7 5 6, .move 1 7, .jump 2,
    .move 8 1, .ret 8, .trap "lowering_fallthrough"] }

theorem countdown_at : ProgramAt [countdown] ⟨[countdownCode], 0⟩ := by
  refine ⟨rfl, fun i fn g hf hg => ?_⟩
  cases i with
  | succ i => simp at hf
  | zero =>
    simp only [List.getElem?_cons_zero, Option.some.injEq] at hf hg
    subst hf hg
    let reg : Nat → Option Nat := fun x => if x = 7 then some 1 else none
    have T : ∀ (r : Nat) t, countdownCode.regTypes[r]? = some t → r ≠ 1 → (ctx countdownCode reg [countdown]).Temp r t := by
      refine fun r t h n => ⟨h, fun x => ?_⟩
      simp only [ctx, reg]; split <;> simp_all <;> omega
    have three : InRange 3 := by decide
    have zero : InRange 0 := by decide
    have one : InRange 1 := by decide
    refine ⟨reg, 13, rfl, rfl, fun i h => absurd h (by simp [countdown]), fun i x t h => by simp [countdown] at h, fun x q _ h => absurd h (by simp [countdown]), ?_, ?_, rfl⟩
    · intro x y q hx hy; simp only [reg] at hx hy; split at hx <;> split at hy <;> simp_all
    refine ⟨2, ⟨1, .int, 0, 1, 1, 0, ⟨rfl, three, T _ _ rfl (by decide), rfl, rfl, rfl, rfl⟩, rfl, rfl, rfl, rfl⟩, 11, ?_,
      ⟨.int, 8, 12, 9, 8, rfl, ⟨1, rfl, rfl, T _ _ rfl (by decide), rfl, rfl, rfl, rfl⟩, rfl, rfl⟩⟩
    refine ⟨2, 5, 5, 4, 10, ⟨.int, 3, 3, 2, 4, 4, 3, ⟨1, rfl, rfl, T _ _ rfl (by decide), rfl, rfl, rfl, rfl⟩, ⟨rfl, zero, T _ _ rfl (by decide), rfl, rfl, rfl, rfl⟩,
      .compare rfl (T _ _ rfl (by decide)) rfl⟩, rfl, ?_, rfl, rfl⟩
    exact ⟨1, 5, 8, 7, 6, rfl, rfl, T _ _ rfl (by decide), rfl, ⟨rfl, one, T _ _ rfl (by decide), rfl, rfl, rfl, rfl⟩, T _ _ rfl (by decide), rfl, rfl, rfl⟩

private theorem turn_down {env : Env} {a : Int} (h : env 7 = some (.int a)) (p : a > 0) {b : Int} (hb : evalArith .sub a 1 = .ok b) {r}
    (L : Loop [countdown] (bind env 7 (.int b)) (.bin .gt (.var 7) (.int 0)) .skip (.update .sub 7 (.int 1)) r) :
    Loop [countdown] env (.bin .gt (.var 7) (.int 0)) .skip (.update .sub 7 (.int 1)) r :=
  .turn (by have := Eval.bin (P := [countdown]) (.var h) (.int (n := 0)) (op := .gt) rfl; simpa [p] using this) (.update h .int hb) (.inl rfl) .skip L

/-- What the source means. -/
theorem countdown_means : Call [countdown] 0 [] (.ok (some (.int 0))) := by
  refine .ret (env := bind (bind (bind (bind (enter [] []) 7 (.int 3)) 7 (.int 2)) 7 (.int 1)) 7 (.int 0)) rfl (.seq (.decl .int) (.seq (.while ?_) (.ret (.var rfl))))
  refine turn_down rfl (by decide) (b := 2) (by rfl) (turn_down rfl (by decide) (b := 1) (by rfl) (turn_down rfl (by decide) (b := 0) (by rfl) (.done ?_)))
  exact Eval.bin (.var rfl) .int rfl

/-- So every run of the instructions that ends within the limits gives 0. -/
theorem countdown_gives_zero {lim : Limits} {o : Outcome} (h : Runs ⟨[countdownCode], 0⟩ lim o) : Over o ∨ o = .halt (.int 0) :=
  program_shows countdown_at rfl rfl h countdown_means

end CapstanVerification.Scalar
