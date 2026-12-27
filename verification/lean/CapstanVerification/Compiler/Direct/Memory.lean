import CapstanVerification.Compiler.Direct.Emit

/-!
Little-endian bytes: what `decode` and the memory of `Machine.lean` make of what `Emit.lean` writes.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word upd)

/-! ### Fields -/

theorem raw32_le32 (w : BitVec 32) (r : List Byte) : raw32 (le32 w ++ r) = some w := by
  show some _ = some w
  congr 1
  apply BitVec.eq_of_getLsbD_eq
  intro i hi
  simp only [BitVec.getLsbD_append, BitVec.getLsbD_extractLsb']
  by_cases h1 : i < 8
  · simp [h1]
  by_cases h2 : i - 8 < 8
  · simp [h1, h2, show 8 + (i - 8) = i by omega]
  by_cases h3 : i - 8 - 8 < 8
  · simp [h1, h2, h3, show 16 + (i - 8 - 8) = i by omega]
  · simp [h1, h2, h3, show i - 8 - 8 - 8 < 8 by omega, show 24 + (i - 8 - 8 - 8) = i by omega]

theorem join64 (w : Word) :
    (w.extractLsb' 56 8 ++ w.extractLsb' 48 8 ++ w.extractLsb' 40 8 ++ w.extractLsb' 32 8 ++
      w.extractLsb' 24 8 ++ w.extractLsb' 16 8 ++ w.extractLsb' 8 8 ++ w.extractLsb' 0 8 : Word) = w := by
  apply BitVec.eq_of_getLsbD_eq
  intro i hi
  simp only [BitVec.getLsbD_append, BitVec.getLsbD_extractLsb']
  by_cases h1 : i < 8
  · simp [h1]
  by_cases h2 : i - 8 < 8
  · simp [h1, h2, show 8 + (i - 8) = i by omega]
  by_cases h3 : i - 8 - 8 < 8
  · simp [h1, h2, h3, show 16 + (i - 8 - 8) = i by omega]
  by_cases h4 : i - 8 - 8 - 8 < 8
  · simp [h1, h2, h3, h4, show 24 + (i - 8 - 8 - 8) = i by omega]
  by_cases h5 : i - 8 - 8 - 8 - 8 < 8
  · simp [h1, h2, h3, h4, h5, show 32 + (i - 8 - 8 - 8 - 8) = i by omega]
  by_cases h6 : i - 8 - 8 - 8 - 8 - 8 < 8
  · simp [h1, h2, h3, h4, h5, h6, show 40 + (i - 8 - 8 - 8 - 8 - 8) = i by omega]
  by_cases h7 : i - 8 - 8 - 8 - 8 - 8 - 8 < 8
  · simp [h1, h2, h3, h4, h5, h6, h7, show 48 + (i - 8 - 8 - 8 - 8 - 8 - 8) = i by omega]
  · simp [h1, h2, h3, h4, h5, h6, h7, show i - 8 - 8 - 8 - 8 - 8 - 8 - 8 < 8 by omega,
      show 56 + (i - 8 - 8 - 8 - 8 - 8 - 8 - 8) = i by omega]

theorem raw64_le64 (w : Word) (r : List Byte) : raw64 (le64 w ++ r) = some w :=
  congrArg some (join64 w)

/-- What `raw32` and `raw64` make of the bytes of `w`. -/
def j32 (w : BitVec 32) : BitVec 32 :=
  w.extractLsb' 24 8 ++ w.extractLsb' 16 8 ++ w.extractLsb' 8 8 ++ w.extractLsb' 0 8

def j64 (w : Word) : Word :=
  w.extractLsb' 56 8 ++ w.extractLsb' 48 8 ++ w.extractLsb' 40 8 ++ w.extractLsb' 32 8 ++
    w.extractLsb' 24 8 ++ w.extractLsb' 16 8 ++ w.extractLsb' 8 8 ++ w.extractLsb' 0 8

theorem j32_eq (w : BitVec 32) : j32 w = w := Option.some.inj (raw32_le32 w [])
theorem j64_eq (w : Word) : j64 w = w := join64 w

/-- A 32-bit field that is not negative as a signed number means itself. -/
theorem imm32_n32 {n : Nat} (h : n < 2 ^ 31) (r : List Byte) :
    imm32 (n32 n ++ r) = some (BitVec.ofNat 64 n) := by
  unfold imm32 n32
  rw [raw32_le32]
  show some _ = some _
  congr 1
  apply BitVec.eq_of_toInt_eq
  rw [BitVec.toInt_signExtend_of_le (by decide)]
  rw [BitVec.toInt_eq_toNat_cond, BitVec.toInt_eq_toNat_cond]
  simp only [BitVec.toNat_ofNat]
  rw [Nat.mod_eq_of_lt (by omega), Nat.mod_eq_of_lt (by omega), if_pos (by omega), if_pos (by omega)]

theorem raw32_n32 {n : Nat} (h : n < 2 ^ 32) (r : List Byte) :
    (raw32 (n32 n ++ r)).map (·.setWidth 64) = some (BitVec.ofNat 64 n) := by
  unfold n32
  rw [raw32_le32]
  show some _ = some _
  congr 1
  apply BitVec.eq_of_toNat_eq
  simp only [BitVec.toNat_setWidth, BitVec.toNat_ofNat]
  omega

theorem j32_sx {n : Nat} (h : n < 2 ^ 31) :
    (j32 (BitVec.ofNat 32 n)).signExtend 64 = BitVec.ofNat 64 n := Option.some.inj (imm32_n32 h [])

theorem j32_zx {n : Nat} (h : n < 2 ^ 32) :
    (j32 (BitVec.ofNat 32 n)).setWidth 64 = BitVec.ofNat 64 n := Option.some.inj (raw32_n32 h [])

/-- A distance field leads to its label. -/
theorem relAddr_rel32 {next target : Nat} (hn : next < 2 ^ 31) (ht : target < 2 ^ 31) (r : List Byte) :
    ∃ w, imm32 (rel32 next target ++ r) = some w ∧ relAddr next w = target := by
  unfold imm32 rel32
  rw [raw32_le32]
  refine ⟨_, rfl, ?_⟩
  unfold relAddr
  have hd : (BitVec.ofInt 32 ((target : Int) - next)).signExtend 64 =
      BitVec.ofInt 64 ((target : Int) - next) := by
    apply BitVec.eq_of_toInt_eq
    rw [BitVec.toInt_signExtend_of_le (by decide), BitVec.toInt_ofInt, BitVec.toInt_ofInt,
      Int.bmod, Int.bmod]
    split <;> split <;> omega
  show (BitVec.ofNat 64 next + (BitVec.ofInt 32 ((target : Int) - next)).signExtend 64).toNat = _
  rw [hd]
  have : BitVec.ofNat 64 next + BitVec.ofInt 64 ((target : Int) - next) = BitVec.ofNat 64 target := by
    rw [← BitVec.ofInt_natCast, ← BitVec.ofInt_natCast, ← BitVec.ofInt_add]
    congr 1; omega
  rw [this, BitVec.toNat_ofNat, Nat.mod_eq_of_lt (by omega)]

theorem j32_rel {next target : Nat} (hn : next < 2 ^ 31) (ht : target < 2 ^ 31) :
    relAddr next ((j32 (BitVec.ofInt 32 ((target : Int) - next))).signExtend 64) = target := by
  obtain ⟨w, h, h'⟩ := relAddr_rel32 hn ht []
  have e : (j32 (BitVec.ofInt 32 ((target : Int) - next))).signExtend 64 = w := Option.some.inj h
  rw [e]; exact h'

/-! ### Memory -/

theorem wr_in {m : Nat → Byte} {a n x : Nat} {w : Word} (h : a ≤ x ∧ x < a + n) :
    wr m a n w x = w.extractLsb' (8 * (x - a)) 8 := by unfold wr; rw [if_pos h]

theorem wr_out {m : Nat → Byte} {a n x : Nat} {w : Word} (h : x < a ∨ a + n ≤ x) :
    wr m a n w x = m x := by unfold wr; rw [if_neg (by omega)]

theorem rd64_same {m : Nat → Byte} {a : Nat} {w : Word} : rd64 (wr m a 8 w) a = w := by
  have h : ∀ k, k < 8 → wr m a 8 w (a + k) = w.extractLsb' (8 * k) 8 := by
    intro k hk
    rw [wr_in (by omega)]
    congr 2; omega
  have h0 := h 0 (by omega)
  rw [Nat.add_zero] at h0
  unfold rd64
  rw [h0, h 1 (by omega), h 2 (by omega), h 3 (by omega), h 4 (by omega), h 5 (by omega),
    h 6 (by omega), h 7 (by omega)]
  exact join64 w

theorem rd64_congr {m m' : Nat → Byte} {a : Nat} (h : ∀ x, a ≤ x → x < a + 8 → m' x = m x) :
    rd64 m' a = rd64 m a := by
  unfold rd64
  rw [h a (by omega) (by omega), h (a + 1) (by omega) (by omega), h (a + 2) (by omega) (by omega),
    h (a + 3) (by omega) (by omega), h (a + 4) (by omega) (by omega),
    h (a + 5) (by omega) (by omega), h (a + 6) (by omega) (by omega), h (a + 7) (by omega) (by omega)]

theorem rd64_other {m : Nat → Byte} {a b n : Nat} {w : Word} (h : b + 8 ≤ a ∨ a + n ≤ b) :
    rd64 (wr m a n w) b = rd64 m b := rd64_congr fun x h1 h2 => wr_out (by omega)

/-! ### Lists of bytes in memory -/

/-- The bytes `l` are in memory from `a`. -/
def Holds (m : Nat → Byte) (a : Nat) (l : List Byte) : Prop :=
  ∀ (i : Nat) (x : Byte), l[i]? = some x → m (a + i) = x

theorem Holds.nil {m a} : Holds m a [] := fun i x h => by simp at h

theorem Holds.cons {m a x l} (h : m a = x) (h' : Holds m (a + 1) l) : Holds m a (x :: l) := by
  intro i y hi
  cases i with
  | zero => simp at hi; rw [Nat.add_zero, h, hi]
  | succ i => simp at hi; rw [← h' i y hi]; congr 1; omega

theorem Holds.uncons {m a x l} (h : Holds m a (x :: l)) : m a = x ∧ Holds m (a + 1) l :=
  ⟨h 0 x rfl, fun i y hi => by rw [← h (i + 1) y (by simpa using hi)]; congr 1; omega⟩

/-- The low `n` bytes of `w`. -/
def low8 (n : Nat) (w : Word) : List Byte := (List.range n).map fun i => w.extractLsb' (8 * i) 8

/-- A write into the middle of a list replaces that part of it. -/
theorem Holds.wr {m : Nat → Byte} {a n p : Nat} {A B C : List Byte} {w : Word}
    (h : Holds m a (A ++ B ++ C)) (hB : B.length = n) (hp : p = a + A.length) :
    Holds (wr m p n w) a (A ++ low8 n w ++ C) := by
  subst hp
  have hl : (low8 n w).length = n := by simp [low8]
  intro i x hi
  by_cases h1 : i < A.length
  · rw [wr_out (by omega)]
    apply h
    rw [List.append_assoc, List.getElem?_append_left h1] at hi ⊢
    exact hi
  by_cases h2 : i < A.length + n
  · rw [wr_in (by omega)]
    rw [List.append_assoc, List.getElem?_append_right (by omega),
      List.getElem?_append_left (by omega)] at hi
    simp only [low8, List.getElem?_map] at hi
    rw [List.getElem?_range (by omega)] at hi
    simp only [Option.map_some', Option.some.injEq] at hi
    rw [← hi]; congr 2; omega
  · rw [wr_out (by omega)]
    apply h
    rw [List.getElem?_append_right (by simp; omega)] at hi ⊢
    simp only [List.length_append, hl, hB] at hi ⊢
    exact hi

theorem low8_64 (w : Word) : low8 8 w = le64 w := rfl

theorem low8_32 (n : Nat) : low8 4 (BitVec.ofNat 64 n) = n32 n := by
  have : ∀ i, i + 8 ≤ 32 → (BitVec.ofNat 64 n).extractLsb' i 8 = (BitVec.ofNat 32 n).extractLsb' i 8 := by
    intro i hi
    apply BitVec.eq_of_getLsbD_eq
    intro j hj
    simp only [BitVec.getLsbD_extractLsb', hj, decide_true, Bool.true_and, BitVec.getLsbD_ofNat]
    simp [show i + j < 64 by omega, show i + j < 32 by omega]
  show [BitVec.extractLsb' 0 8 _, BitVec.extractLsb' 8 8 _, BitVec.extractLsb' 16 8 _,
    BitVec.extractLsb' 24 8 _] = _
  rw [this 0 (by omega), this 8 (by omega), this 16 (by omega), this 24 (by omega)]
  rfl

theorem le64_length (w : Word) : (le64 w).length = 8 := rfl
theorem n32_length (n : Nat) : (n32 n).length = 4 := rfl

/-- What `write` sees in the stack. -/
theorem readBytes_holds {E : Env} {s : State} : ∀ {l : List Byte} {a : Nat}, Holds s.mem a l →
    E.lo ≤ a → a + l.length ≤ E.hi → (E.base + E.image.length ≤ E.lo ∨ E.hi ≤ E.base) →
    readBytes E s a l.length = some l := by
  intro l
  induction l with
  | nil => intro a _ _ _ _; rfl
  | cons x l ih =>
      intro a h hlo hhi hap
      obtain ⟨h1, h2⟩ := h.uncons
      simp only [List.length_cons] at hhi
      have hr : readByte E s a = some x := by
        unfold readByte
        rw [if_neg (by unfold inImage; omega), if_pos (by unfold inStack; omega), h1]
      simp only [List.length_cons, readBytes, hr, ih h2 (by omega) (by omega) hap]

end CapstanVerification.Compiler.Direct
