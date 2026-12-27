import CapstanVerification.Compiler.Assembly

/-!
No two labels are written the same way, so the names in the assembly stand for the labels of `Assembly.lean`.
-/

namespace CapstanVerification.Compiler

def Digit (c : Char) : Prop := 48 ≤ c.toNat ∧ c.toNat ≤ 57

def digitsVal (cs : List Char) : Nat := cs.foldl (fun a c => 10 * a + (c.toNat - 48)) 0

theorem digitsVal_snoc (cs : List Char) (c : Char) : digitsVal (cs ++ [c]) = 10 * digitsVal cs + (c.toNat - 48) := by
  simp [digitsVal]

theorem digitChar_ok : ∀ n : Nat, n < 10 → Digit (Nat.digitChar n) ∧ (Nat.digitChar n).toNat - 48 = n := by
  unfold Digit; decide

theorem toDigitsCore_ok : ∀ (fuel n : Nat) (acc : List Char), n < fuel →
    ∃ ds, Nat.toDigitsCore 10 fuel n acc = ds ++ acc ∧ digitsVal ds = n ∧ ∀ c ∈ ds, Digit c
  | fuel + 1, n, acc, h => by
    obtain ⟨h1, h2⟩ := digitChar_ok (n % 10) (Nat.mod_lt _ (by omega))
    rw [Nat.toDigitsCore]
    by_cases h0 : n / 10 = 0
    · rw [if_pos h0]
      refine ⟨[Nat.digitChar (n % 10)], rfl, ?_, by simpa using h1⟩
      rw [← List.nil_append [_], digitsVal_snoc, h2]; simp only [digitsVal, List.foldl_nil]; omega
    · rw [if_neg h0]
      obtain ⟨ds, e, h3, h4⟩ := toDigitsCore_ok fuel (n / 10) (Nat.digitChar (n % 10) :: acc) (by omega)
      refine ⟨ds ++ [Nat.digitChar (n % 10)], by rw [e]; simp, ?_, fun c hc => ?_⟩
      · rw [digitsVal_snoc, h2, h3]; omega
      · rcases List.mem_append.1 hc with hc | hc
        · exact h4 c hc
        · rw [List.mem_singleton.1 hc]; exact h1

theorem digits_ok (n : Nat) : digitsVal (toString n).data = n ∧ ∀ c ∈ (toString n).data, Digit c := by
  obtain ⟨ds, e, h1, h2⟩ := toDigitsCore_ok (n + 1) n [] (by omega)
  have : (toString n).data = ds := by
    show (Nat.repr n).data = ds
    rw [Nat.repr, Nat.toDigits, e, List.append_nil]; rfl
  rw [this]; exact ⟨h1, h2⟩

/-- What follows a number that ends at a character other than a digit. -/
theorem digits_split : ∀ (a b : List Char) {c d : Char} {r s : List Char}, (∀ x ∈ a, Digit x) → (∀ x ∈ b, Digit x) →
    ¬Digit c → ¬Digit d → a ++ c :: r = b ++ d :: s → a = b ∧ c :: r = d :: s
  | [], [], _, _, _, _, _, _, _, _, e => ⟨rfl, e⟩
  | [], y :: b, _, _, _, _, _, hb, hc, _, e => by
    cases (List.cons.inj e).1; exact absurd (hb y (List.mem_cons_self ..)) hc
  | x :: a, [], _, _, _, _, ha, _, _, hd, e => by
    cases (List.cons.inj e).1; exact absurd (ha x (List.mem_cons_self ..)) hd
  | x :: a, y :: b, _, _, _, _, ha, hb, hc, hd, e => by
    obtain ⟨rfl, e'⟩ := List.cons.inj e
    obtain ⟨rfl, e2⟩ := digits_split a b (fun z h => ha z (List.mem_cons_of_mem _ h)) (fun z h => hb z (List.mem_cons_of_mem _ h)) hc hd e'
    exact ⟨rfl, e2⟩

theorem number_inj {m n : Nat} (h : (toString m).data = (toString n).data) : m = n := by
  rw [← (digits_ok m).1, ← (digits_ok n).1, h]

theorem Lab.text_inj {x y : Lab} (h : x.text = y.text) : x = y := by
  have hu : ¬Digit '_' := by unfold Digit; decide
  have e := congrArg String.data h
  cases x <;> cases y <;>
    simp only [Lab.text, String.data_append, List.append_assoc] at e <;>
    first
    | rfl
    | (exfalso; revert e; simp; done)
    | (exfalso; revert e; decide)
    | (cases number_inj (List.append_cancel_left e); rfl)
    | (replace e := List.append_cancel_left e
       obtain ⟨e1, e2⟩ := digits_split _ _ (digits_ok _).2 (digits_ok _).2 hu hu e
       cases number_inj e1
       first
       | (exfalso; revert e2; simp; done)
       | (cases number_inj (List.append_cancel_left (as := _ :: _) e2); rfl))

end CapstanVerification.Compiler
