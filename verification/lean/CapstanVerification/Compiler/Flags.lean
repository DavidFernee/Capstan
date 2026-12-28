import CapstanVerification.Compiler.X64

/-!
Signed comparison by flags, and signed arithmetic by the overflow flag.

`cmp_lt`, `cmp_le` and `cmp_eq` are the Lean statements of the release theorems `T1.cmp_lt`,
`T1.cmp_le` and `T1.cmp_eq` of `docs/architecture/KEY-THEOREMS.md`, stated about this package's own
flags and proved here without reference to the HOL proofs.
-/

namespace CapstanVerification.Compiler.X64

theorem toInt_bounds (a : Word) : -9223372036854775808 ≤ a.toInt ∧ a.toInt < 9223372036854775808 := by
  have h := a.isLt
  rw [BitVec.toInt_eq_toNat_cond]
  split <;> omega

theorem toInt_sub_cases (a b : Word) :
    (a - b).toInt = a.toInt - b.toInt ∨ (a - b).toInt = a.toInt - b.toInt - 18446744073709551616 ∨
      (a - b).toInt = a.toInt - b.toInt + 18446744073709551616 := by
  have ha := toInt_bounds a
  have hb := toInt_bounds b
  rw [BitVec.toInt_sub, Int.bmod]
  split <;> omega

/-- **T1, `<`.** After `cmp a, b`, condition `l` is the true signed `<`. -/
theorem cmp_lt (a b : Word) : evalCond (flagsSub a b) .l = some (decide (a.toInt < b.toInt)) := by
  have ha := toInt_bounds a
  have hb := toInt_bounds b
  have hd := toInt_bounds (a - b)
  have h := toInt_sub_cases a b
  simp only [evalCond, flagsSub, overflow, Option.some.injEq]
  generalize (a - b).toInt = d at *
  generalize a.toInt = x at *
  generalize b.toInt = y at *
  by_cases h1 : d < 0 <;> by_cases h2 : d ≠ x - y <;> by_cases h3 : x < y <;>
    first
      | (exfalso; omega)
      | (first | rw [decide_eq_true h1] | rw [decide_eq_false h1]) <;>
        (first | rw [decide_eq_true h2] | rw [decide_eq_false h2]) <;>
        (first | rw [decide_eq_true h3] | rw [decide_eq_false h3]) <;> rfl

theorem sub_eq_zero (a b : Word) : a - b = 0 ↔ a = b := by
  constructor
  · intro h
    have : a - b + b = 0 + b := by rw [h]
    simpa [BitVec.sub_add_cancel] using this
  · intro h; subst h; exact BitVec.sub_self a

/-- **T1, `==`.** After `cmp a, b`, condition `e` is equality. -/
theorem cmp_eq (a b : Word) : evalCond (flagsSub a b) .e = some (decide (a = b)) := by
  simp only [evalCond, flagsSub, Option.some.injEq, decide_eq_decide]
  exact sub_eq_zero a b

/-- **T1, `<=`.** After `cmp a, b`, condition `le` is the true signed `<=`. -/
theorem cmp_le (a b : Word) : evalCond (flagsSub a b) .le = some (decide (a.toInt ≤ b.toInt)) := by
  have hl := cmp_lt a b
  have he := cmp_eq a b
  simp only [evalCond, flagsSub, Option.some.injEq] at hl he ⊢
  rw [hl, he]
  by_cases h : a = b
  · subst h; simp
  · have : a.toInt ≠ b.toInt := fun h' => h (BitVec.toInt_inj.mp h')
    simp [h]; omega

theorem cmp_ae (a b : Word) : evalCond (flagsSub a b) .ae = some (decide (b.toNat ≤ a.toNat)) := by
  simp only [evalCond, flagsSub, Option.map_some', Option.some.injEq]
  by_cases h : a.toNat < b.toNat <;> simp [h] <;> omega

/-! ### Integers in the signed range as words -/

theorem toInt_ofInt {x : Int} (h : -9223372036854775808 ≤ x) (h' : x ≤ 9223372036854775807) :
    (BitVec.ofInt 64 x).toInt = x := by
  rw [BitVec.toInt_ofInt, Int.bmod]
  split <;> omega

theorem toInt_ofInt_ne {x : Int} (h : ¬ (-9223372036854775808 ≤ x ∧ x ≤ 9223372036854775807)) :
    (BitVec.ofInt 64 x).toInt ≠ x := by
  have := toInt_bounds (BitVec.ofInt 64 x)
  omega

/-- `setcc %al; movzbq %al, %rax` leaves 0 or 1, whatever `rax` held. -/
theorem movzx_setAl (w : Word) (b : Bool) :
    (BitVec.extractLsb' 0 8 (setAl w b)).setWidth 64 = if b then 1#64 else 0#64 := by
  have : BitVec.extractLsb' 0 8 (setAl w b) = if b then 1#8 else 0#8 := by
    unfold setAl
    apply BitVec.eq_of_getLsbD_eq
    intro i hi
    simp only [BitVec.getLsbD_extractLsb', Nat.zero_add, BitVec.getLsbD_append, hi, decide_true,
      Bool.true_and, if_true]
  rw [this]
  cases b <;> rfl

/-- After `cqo`, the dividend `rdx:rax` is `rax` read as signed. -/
theorem cqo_dividend (a : Word) :
    (if a.toInt < 0 then BitVec.allOnes 64 else (0 : Word)).toInt * 2 ^ 64 + (a.toNat : Int) = a.toInt := by
  have h := a.isLt
  by_cases hn : a.toInt < 0
  · simp only [hn, if_true]
    have : (BitVec.allOnes 64).toInt = -1 := by decide
    rw [this]
    rw [BitVec.toInt_eq_toNat_cond] at hn ⊢
    split at hn <;> omega
  · simp only [hn, if_false]
    have : (0 : Word).toInt = 0 := by decide
    rw [this]
    rw [BitVec.toInt_eq_toNat_cond] at hn ⊢
    split at hn <;> omega

end CapstanVerification.Compiler.X64
