import CapstanVerification.Compiler.Exec
import CapstanVerification.Compiler.Direct.Memory

/-!
Running the bytes, one instruction at a time.

Each rule says: the bytes at `rip` are this instruction's, and if the machine gets to `Q` from the
state after it, with the rest of the bytes at the new `rip`, it gets there from this one. Decoding
is done here, once for each instruction the backend writes.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word Flags Cond upd evalCond)

/-- The code has the bytes `bs` at address `a`. -/
def Here (E : Env) (a : Nat) (bs : List Byte) : Prop :=
  E.base ≤ a ∧ ∃ r, E.image.drop (a - E.base) = bs ++ r

theorem Here.drop {E : Env} {a : Nat} {c r : List Byte} (h : Here E a (c ++ r)) :
    Here E (a + c.length) r := by
  obtain ⟨h1, t, ht⟩ := h
  refine ⟨by omega, t, ?_⟩
  rw [show a + c.length - E.base = (a - E.base) + c.length by omega, ← List.drop_drop, ht,
    List.append_assoc, List.drop_left]

theorem Here.take {E : Env} {a : Nat} {c r : List Byte} (h : Here E a (c ++ r)) : Here E a c := by
  obtain ⟨h1, t, ht⟩ := h
  exact ⟨h1, r ++ t, by rw [ht, List.append_assoc]⟩

theorem Here.inside {E : Env} {a : Nat} {b : Byte} {r : List Byte} (h : Here E a (b :: r)) :
    inImage E a := by
  obtain ⟨h1, t, ht⟩ := h
  refine ⟨h1, ?_⟩
  have := congrArg List.length ht
  simp only [List.length_drop, List.length_append, List.length_cons] at this
  omega

/-- The machine gets from `s` to a state where `Q` holds. -/
inductive Reaches (E : Env) (Q : State → Prop) : State → Prop where
  | here {s} : Q s → Reaches E Q s
  | step {s t} : step E s = .next t → Reaches E Q t → Reaches E Q s

theorem Reaches.bind {E : Env} {Q R : State → Prop} {s : State} (h : Reaches E Q s)
    (h' : ∀ t, Q t → Reaches E R t) : Reaches E R s := by
  induction h with
  | here hq => exact h' _ hq
  | step hs _ ih => exact .step hs ih

theorem Reaches.run {E : Env} {Q : State → Prop} {s : State} {r : Result → Prop} (h : Reaches E Q s)
    (h' : ∀ t, Q t → ∃ n x, run E n t = some x ∧ r x) : ∃ n x, run E n s = some x ∧ r x := by
  induction h with
  | here hq => exact h' _ hq
  | step hs _ ih =>
      obtain ⟨n, x, h1, h2⟩ := ih
      exact ⟨n + 1, x, by simp [Direct.run, hs, h1], h2⟩

theorem run_mono {E r} : ∀ {n s}, run E n s = some r → ∀ k, run E (n + k) s = some r := by
  intro n
  induction n with
  | zero => intro s h; simp [run] at h
  | succ n ih =>
      intro s h k
      rw [Nat.succ_add]
      unfold run at h ⊢
      cases hs : step E s with
      | next s' => simp only [hs] at h ⊢; exact ih h k
      | exit a b => simpa [hs] using h
      | fault => simpa [hs] using h

variable {E : Env} {s : State} {Q : State → Prop}

/-! ### Decoding does not look past the instruction -/

theorem imm32_take {bs r : List Byte} {w : Word} (h : imm32 bs = some w) : imm32 (bs ++ r) = some w := by
  match bs, h with
  | a :: b :: c :: d :: t, h => exact h

/-- Run one instruction whose bytes are `c`. -/
theorem go {b : Byte} {c r : List Byte} {i : Instr} {t : State} (h : Here E s.rip ((b :: c) ++ r))
    (hd : ∀ r, decode ((b :: c) ++ r) = some (i, (b :: c).length))
    (hx : exec E s (s.rip + (b :: c).length) i = .next t)
    (hq : Here E (s.rip + (b :: c).length) r → Reaches E Q t) : Reaches E Q s := by
  refine .step ?_ (hq h.drop)
  have hin := h.inside
  obtain ⟨_, u, hu⟩ := h
  unfold step
  rw [if_pos hin, hu, List.append_assoc, hd]
  exact hx

/-- The same when its last bytes are a field. -/
theorem go2 {b : Byte} {c d r : List Byte} {i : Instr} {t : State}
    (h : Here E s.rip ((b :: c) ++ (d ++ r)))
    (hd : ∀ r, decode ((b :: c) ++ (d ++ r)) = some (i, (b :: c).length + d.length))
    (hx : exec E s (s.rip + ((b :: c).length + d.length)) i = .next t)
    (hq : Here E (s.rip + ((b :: c).length + d.length)) r → Reaches E Q t) : Reaches E Q s := by
  have hl : (b :: (c ++ d)).length = (b :: c).length + d.length := by simp; omega
  rw [← List.append_assoc] at h
  refine go (c := c ++ d) h ?_ (hl ▸ hx) (hl ▸ hq)
  intro r
  rw [hl, ← hd r]
  simp

/-! ### Moves -/

theorem x_movabs {n : Nat} {w : Word} {r : List Byte} (hn : n = 0 ∨ n = 2)
    (h : Here E s.rip (movabs n w ++ r))
    (hq : Here E (s.rip + 10) r → Reaches E Q { s with regs := upd s.regs (reg n) w, rip := s.rip + 10 }) :
    Reaches E Q s := by
  unfold movabs at h
  rw [List.append_assoc] at h
  refine go2 (i := .movImm (reg n) (j64 w)) h ?_ rfl (by rw [j64_eq]; exact hq)
  intro r
  rcases hn with rfl | rfl <;> rfl

/-- `mov $n, %r32` for the registers the backend loads. -/
theorem x_mov32 {b : Byte} {d : Reg} {n : Nat} {r : List Byte} (hn : n < 2 ^ 32)
    (hb : (b = 184 ∧ d = .rax) ∨ (b = 185 ∧ d = .rcx) ∨ (b = 186 ∧ d = .rdx) ∨ (b = 191 ∧ d = .rdi))
    (h : Here E s.rip ([b] ++ (n32 n ++ r)))
    (hq : Here E (s.rip + 5) r →
      Reaches E Q { s with regs := upd s.regs d (BitVec.ofNat 64 n), rip := s.rip + 5 }) : Reaches E Q s := by
  refine go2 (i := .movImm d ((j32 (BitVec.ofNat 32 n)).setWidth 64)) h ?_ rfl
    (by rw [j32_zx hn]; exact hq)
  intro r
  rcases hb with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> rfl

/-- `mov $n, %r8d`, `%r9d` and `%r10d` -/
theorem x_mov32x {b : Byte} {d : Reg} {n : Nat} {r : List Byte} (hn : n < 2 ^ 32)
    (hb : (b = 184 ∧ d = .r8) ∨ (b = 185 ∧ d = .r9) ∨ (b = 186 ∧ d = .r10))
    (h : Here E s.rip ([65#8, b] ++ (n32 n ++ r)))
    (hq : Here E (s.rip + 6) r →
      Reaches E Q { s with regs := upd s.regs d (BitVec.ofNat 64 n), rip := s.rip + 6 }) : Reaches E Q s := by
  refine go2 (i := .movImm d ((j32 (BitVec.ofNat 32 n)).setWidth 64)) h ?_ rfl
    (by rw [j32_zx hn]; exact hq)
  intro r
  rcases hb with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> rfl

/-- Load a slot into `rax` or `rcx`. -/
theorem x_load {n k a : Nat} {r : List Byte} (hn : n = 0 ∨ n = 1) (hk : k * 8 < 2 ^ 31)
    (h : Here E s.rip (slot true n k ++ r)) (ha : spAddr s (BitVec.ofNat 64 (k * 8)) = a)
    (hs : inStack E a 8)
    (hq : Here E (s.rip + 8) r →
      Reaches E Q { s with regs := upd s.regs (reg n) (rd64 s.mem a), rip := s.rip + 8 }) : Reaches E Q s := by
  subst ha
  rw [← j32_sx hk] at hs hq
  unfold slot at h
  rw [List.append_assoc] at h
  refine go2 (i := .load (reg n) ((j32 (BitVec.ofNat 32 (k * 8))).signExtend 64)) h ?_ (if_pos hs) hq
  intro r
  rcases hn with rfl | rfl <;> rfl

/-- Store `rax` into a slot. -/
theorem x_store {k a : Nat} {r : List Byte} (hk : k * 8 < 2 ^ 31)
    (h : Here E s.rip (slot false 0 k ++ r)) (ha : spAddr s (BitVec.ofNat 64 (k * 8)) = a)
    (hs : inStack E a 8)
    (hq : Here E (s.rip + 8) r →
      Reaches E Q { s with mem := wr s.mem a 8 (s.regs .rax), rip := s.rip + 8 }) : Reaches E Q s := by
  subst ha
  rw [← j32_sx hk] at hs hq
  unfold slot at h
  rw [List.append_assoc] at h
  exact go2 (i := .store .s64 .rax ((j32 (BitVec.ofNat 32 (k * 8))).signExtend 64)) h (fun _ => rfl)
    (if_pos hs) hq

/-- `mov disp(%rsp)` with a one-byte distance: `mov %rax, 16(%rsp)`, `mov %rdx, 24(%rsp)`. -/
theorem x_store8 {m : Reg} {d a : Nat} {c : List Byte} {r : List Byte}
    (hb : (c = bytes [72, 137, 68, 36, 16] ∧ m = .rax ∧ d = 16) ∨
      (c = bytes [72, 137, 84, 36, 24] ∧ m = .rdx ∧ d = 24))
    (h : Here E s.rip (c ++ r)) (ha : spAddr s (BitVec.ofNat 64 d) = a) (hs : inStack E a 8)
    (hq : Here E (s.rip + 5) r →
      Reaches E Q { s with mem := wr s.mem a 8 (s.regs m), rip := s.rip + 5 }) : Reaches E Q s := by
  subst ha
  rcases hb with ⟨rfl, rfl, rfl⟩ | ⟨rfl, rfl, rfl⟩
  · exact go (i := .store .s64 .rax 16) h (fun _ => rfl) (if_pos hs) hq
  · exact go (i := .store .s64 .rdx 24) h (fun _ => rfl) (if_pos hs) hq

/-- `mov %r10d, 36(%rsp)` -/
theorem x_store_r10 {a : Nat} {r : List Byte}
    (h : Here E s.rip (bytes [68, 137, 84, 36, 36] ++ r)) (ha : spAddr s 36 = a) (hs : inStack E a 4)
    (hq : Here E (s.rip + 5) r →
      Reaches E Q { s with mem := wr s.mem a 4 (s.regs .r10), rip := s.rip + 5 }) : Reaches E Q s := by
  subst ha
  exact go (i := .store .s32 .r10 36) h (fun _ => rfl) (if_pos hs) hq

/-! ### The stack pointer and the counters -/

theorem x_adjust {res : Bool} {n : Nat} {r : List Byte} (hn : n < 2 ^ 31)
    (h : Here E s.rip (adjust res n ++ r))
    (hq : ∀ f, Here E (s.rip + 7) r → Reaches E Q { s with
      regs := upd s.regs .rsp (if res then s.regs .rsp - BitVec.ofNat 64 n
        else s.regs .rsp + BitVec.ofNat 64 n)
      flags := f, rip := s.rip + 7 }) : Reaches E Q s := by
  unfold adjust at h
  rw [List.append_assoc] at h
  rw [← j32_sx hn] at hq
  cases res with
  | true =>
      exact go2 (i := .aluImm .sub .s64 .rsp ((j32 (BitVec.ofNat 32 n)).signExtend 64)) h
        (fun _ => rfl) rfl (hq _)
  | false =>
      exact go2 (i := .aluImm .add .s64 .rsp ((j32 (BitVec.ofNat 32 n)).signExtend 64)) h
        (fun _ => rfl) rfl (hq _)

/-- `test %r9d, %r9d` -/
theorem x_test_r9 {r : List Byte} {n : Nat} (hr : s.regs .r9 = BitVec.ofNat 64 n) (hn : n < 2 ^ 31)
    (h : Here E s.rip (bytes [69, 133, 201] ++ r))
    (hq : ∀ f, evalCond f .e = some (decide (n = 0)) → Here E (s.rip + 3) r →
      Reaches E Q { s with flags := f, rip := s.rip + 3 }) : Reaches E Q s := by
  refine go (i := .alu .test .s32 .r9 .r9) h (fun _ => rfl) rfl (hq _ ?_)
  show some (decide _) = _
  rw [hr, Option.some.injEq, decide_eq_decide, BitVec.and_self]
  constructor
  · intro h
    have := congrArg BitVec.toNat h
    simp only [BitVec.toNat_setWidth, BitVec.toNat_ofNat, show (0 : BitVec 32).toNat = 0 from rfl] at this
    omega
  · rintro rfl; rfl

theorem low32 (n : Nat) :
    ((BitVec.ofNat 64 n).setWidth 32) = BitVec.ofNat 32 n := by
  apply BitVec.eq_of_toNat_eq
  simp only [BitVec.toNat_setWidth, BitVec.toNat_ofNat]
  omega

theorem sub32 {n m : Nat} (hn : n < 2 ^ 32) (hm : m ≤ n) :
    ((BitVec.ofNat 64 n).setWidth 32 - (BitVec.ofNat 64 m).setWidth 32).setWidth 64 =
      BitVec.ofNat 64 (n - m) := by
  rw [low32, low32]
  apply BitVec.eq_of_toNat_eq
  simp only [BitVec.toNat_setWidth, BitVec.toNat_sub, BitVec.toNat_ofNat]
  omega

/-- `dec %r9d` and `dec %r8d` -/
theorem x_dec {c : List Byte} {d : Reg} {r : List Byte} {n : Nat} (hr : s.regs d = BitVec.ofNat 64 n)
    (hn : n < 2 ^ 31) (h0 : 0 < n)
    (hb : (c = bytes [65, 255, 201] ∧ d = .r9) ∨ (c = bytes [65, 255, 200] ∧ d = .r8))
    (h : Here E s.rip (c ++ r))
    (hq : ∀ f, Here E (s.rip + 3) r →
      Reaches E Q { s with regs := upd s.regs d (BitVec.ofNat 64 (n - 1)), flags := f, rip := s.rip + 3 }) :
    Reaches E Q s := by
  have e : ((s.regs d).setWidth 32 - (1 : Word).setWidth 32).setWidth 64 = BitVec.ofNat 64 (n - 1) := by
    rw [hr]; exact sub32 (m := 1) (by omega) h0
  rcases hb with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> rw [← e] at hq
  · exact go (i := .dec .s32 .r9) h (fun _ => rfl) rfl (hq _)
  · exact go (i := .dec .s32 .r8) h (fun _ => rfl) rfl (hq _)

/-- `inc %r8d` -/
theorem x_inc {r : List Byte} {n : Nat} (hr : s.regs .r8 = BitVec.ofNat 64 n) (hn : n < 2 ^ 31)
    (h : Here E s.rip (bytes [65, 255, 192] ++ r))
    (hq : ∀ f, Here E (s.rip + 3) r →
      Reaches E Q { s with regs := upd s.regs .r8 (BitVec.ofNat 64 (n + 1)), flags := f, rip := s.rip + 3 }) :
    Reaches E Q s := by
  have e : ((s.regs .r8).setWidth 32 + (1 : Word).setWidth 32).setWidth 64 = BitVec.ofNat 64 (n + 1) := by
    rw [hr]
    apply BitVec.eq_of_toNat_eq
    simp only [BitVec.toNat_setWidth, BitVec.toNat_add, BitVec.toNat_ofNat,
      show (1 : Word).toNat = 1 from rfl]
    omega
  rw [← e] at hq
  exact go (i := .inc .s32 .r8) h (fun _ => rfl) rfl (hq _)

/-- `cmp $16, %r8d` -/
theorem x_cmp_r8 {r : List Byte} {n : Nat} (hr : s.regs .r8 = BitVec.ofNat 64 n) (hn : n < 2 ^ 31)
    (h : Here E s.rip (bytes [65, 131, 248, 16] ++ r))
    (hq : ∀ f, evalCond f .ae = some (decide (16 ≤ n)) → Here E (s.rip + 4) r →
      Reaches E Q { s with flags := f, rip := s.rip + 4 }) : Reaches E Q s := by
  refine go (i := .aluImm .cmp .s32 .r8 16) h (fun _ => rfl) rfl (hq _ ?_)
  show some (!decide _) = _
  rw [hr]
  simp only [BitVec.toNat_setWidth, BitVec.toNat_ofNat, Option.some.injEq]
  rw [show n % 2 ^ 64 % 2 ^ 32 = n by omega, show (16 : Word).toNat % 2 ^ 32 = 16 from rfl]
  by_cases h : 16 ≤ n <;> simp [h] <;> omega

/-! ### Jumps -/

theorem x_jcc {b : Nat} {c : Cond} {v : Bool} {n t : Nat} {r : List Byte}
    (hb : (b = 128 ∧ c = .o) ∨ (b = 131 ∧ c = .ae) ∨ (b = 132 ∧ c = .e) ∨ (b = 133 ∧ c = .ne))
    (h : Here E s.rip (bytes [15, b] ++ (rel32 n t ++ r))) (hn : n = s.rip + 6)
    (hs : s.rip < 2 ^ 30) (ht : t < 2 ^ 31) (hv : evalCond s.flags c = some v)
    (hq : Here E (s.rip + 6) r → Reaches E Q { s with rip := if v then t else s.rip + 6 }) :
    Reaches E Q s := by
  subst hn
  refine go2 (i := .jcc c ((j32 (BitVec.ofInt 32 ((t : Int) - (s.rip + 6 : Nat)))).signExtend 64)) h ?_ ?_ hq
  · intro r
    rcases hb with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> rfl
  · show exec E s (s.rip + 6) _ = _
    simp only [exec, hv, j32_rel (show s.rip + 6 < 2 ^ 31 by omega) ht]

theorem x_jmp {n t : Nat} {r : List Byte}
    (h : Here E s.rip (bytes [233] ++ (rel32 n t ++ r))) (hn : n = s.rip + 5)
    (hs : s.rip < 2 ^ 30) (ht : t < 2 ^ 31) (hq : Reaches E Q { s with rip := t }) :
    Reaches E Q s := by
  subst hn
  refine go2 (i := .jmp ((j32 (BitVec.ofInt 32 ((t : Int) - (s.rip + 5 : Nat)))).signExtend 64)) h
    (fun _ => rfl) ?_ (fun _ => hq)
  show exec E s (s.rip + 5) _ = _
  simp only [exec, j32_rel (show s.rip + 5 < 2 ^ 31 by omega) ht]

theorem x_call {n t a : Nat} {r : List Byte}
    (h : Here E s.rip (bytes [232] ++ (rel32 n t ++ r))) (hn : n = s.rip + 5)
    (hs : s.rip < 2 ^ 30) (ht : t < 2 ^ 31) (ha : (s.regs .rsp - 8).toNat = a) (hk : inStack E a 8)
    (hq : Here E (s.rip + 5) r → Reaches E Q { s with
      regs := upd s.regs .rsp (s.regs .rsp - 8)
      mem := wr s.mem a 8 (BitVec.ofNat 64 (s.rip + 5)), rip := t }) :
    Reaches E Q s := by
  subst hn ha
  refine go2 (i := .call ((j32 (BitVec.ofInt 32 ((t : Int) - (s.rip + 5 : Nat)))).signExtend 64)) h
    (fun _ => rfl) ?_ hq
  show exec E s (s.rip + 5) _ = _
  simp only [exec, pushTo, j32_rel (show s.rip + 5 < 2 ^ 31 by omega) ht, if_pos hk]

theorem x_ret {a t : Nat} {r : List Byte} (h : Here E s.rip (bytes [195] ++ r))
    (ha : (s.regs .rsp).toNat = a) (hk : inStack E a 8) (hm : rd64 s.mem a = BitVec.ofNat 64 t)
    (ht : t < 2 ^ 31)
    (hq : Reaches E Q { s with regs := upd s.regs .rsp (s.regs .rsp + 8), rip := t }) : Reaches E Q s := by
  subst ha
  refine go (i := .ret) h (fun _ => rfl) ?_ (fun _ => hq)
  simp only [exec, if_pos hk, hm]
  rw [BitVec.toNat_ofNat, Nat.mod_eq_of_lt (by omega)]
  rfl

theorem x_push {a : Nat} {r : List Byte} (h : Here E s.rip (bytes [80] ++ r))
    (ha : (s.regs .rsp - 8).toNat = a) (hk : inStack E a 8)
    (hq : Here E (s.rip + 1) r → Reaches E Q { s with
      regs := upd s.regs .rsp (s.regs .rsp - 8), mem := wr s.mem a 8 (s.regs .rax)
      rip := s.rip + 1 }) : Reaches E Q s := by
  subst ha
  exact go (i := .push .rax) h (fun _ => rfl) (if_pos hk) hq

/-! ### Arithmetic on `rax`, `rcx` and `rdx` -/

theorem x_test {c : List Byte} {d : Reg} {r : List Byte}
    (hb : (c = bytes [72, 133, 201] ∧ d = .rcx) ∨ (c = bytes [72, 133, 192] ∧ d = .rax))
    (h : Here E s.rip (c ++ r))
    (hq : Here E (s.rip + 3) r →
      Reaches E Q { s with flags := X64.flagsLogic (s.regs d &&& s.regs d), rip := s.rip + 3 }) :
    Reaches E Q s := by
  rcases hb with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩
  · exact go (i := .alu .test .s64 .rcx .rcx) h (fun _ => rfl) rfl hq
  · exact go (i := .alu .test .s64 .rax .rax) h (fun _ => rfl) rfl hq

theorem x_cmp_rcx {r : List Byte} (h : Here E s.rip (bytes [72, 131, 249, 255] ++ r))
    (hq : Here E (s.rip + 4) r → Reaches E Q { s with
      flags := X64.flagsSub (s.regs .rcx) (BitVec.ofInt 64 (-1)), rip := s.rip + 4 }) :
    Reaches E Q s :=
  go (i := .aluImm .cmp .s64 .rcx (BitVec.ofInt 64 (-1))) h (fun _ => rfl) rfl hq

/-- `cmp %rdx, %rax` and `cmp %rcx, %rax` -/
theorem x_cmp {c : List Byte} {d : Reg} {r : List Byte}
    (hb : (c = bytes [72, 57, 208] ∧ d = .rdx) ∨ (c = bytes [72, 57, 200] ∧ d = .rcx))
    (h : Here E s.rip (c ++ r))
    (hq : Here E (s.rip + 3) r →
      Reaches E Q { s with flags := X64.flagsSub (s.regs .rax) (s.regs d), rip := s.rip + 3 }) :
    Reaches E Q s := by
  rcases hb with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩
  · exact go (i := .alu .cmp .s64 .rax .rdx) h (fun _ => rfl) rfl hq
  · exact go (i := .alu .cmp .s64 .rax .rcx) h (fun _ => rfl) rfl hq

/-- `jne` over `k` bytes. -/
theorem x_jne {k : Nat} {v : Bool} {r : List Byte} (hk : k = 4 ∨ k = 19)
    (h : Here E s.rip (bytes [117, k] ++ r)) (hs : s.rip < 2 ^ 30)
    (hv : evalCond s.flags .ne = some v)
    (hq : Here E (s.rip + 2) r →
      Reaches E Q { s with rip := if v then s.rip + 2 + k else s.rip + 2 }) : Reaches E Q s := by
  have e : relAddr (s.rip + 2) (BitVec.ofNat 64 k) = s.rip + 2 + k := by
    unfold relAddr
    rw [BitVec.toNat_add, BitVec.toNat_ofNat, BitVec.toNat_ofNat]
    omega
  refine go (i := .jcc .ne (BitVec.ofNat 64 k)) h ?_ ?_ hq
  · intro r; rcases hk with rfl | rfl <;> rfl
  · show exec E s (s.rip + 2) _ = _
    simp only [exec, hv, e]

/-- `jmp` over 8 bytes. -/
theorem x_jmp8 {r : List Byte} (h : Here E s.rip (bytes [235, 8] ++ r)) (hs : s.rip < 2 ^ 30)
    (hq : Reaches E Q { s with rip := s.rip + 10 }) : Reaches E Q s := by
  have e : relAddr (s.rip + 2) 8 = s.rip + 10 := by
    unfold relAddr
    rw [BitVec.toNat_add, BitVec.toNat_ofNat, show (8 : Word).toNat = 8 from rfl]
    omega
  refine go (i := .jmp 8) h (fun _ => rfl) ?_ (fun _ => hq)
  show exec E s (s.rip + 2) _ = _
  simp only [exec, e]

/-- `xor %eax, %eax` -/
theorem x_zero {r : List Byte} (h : Here E s.rip (bytes [49, 192] ++ r))
    (hq : ∀ f, Here E (s.rip + 2) r →
      Reaches E Q { s with regs := upd s.regs .rax 0, flags := f, rip := s.rip + 2 }) : Reaches E Q s := by
  have e : ((s.regs .rax).setWidth 32 ^^^ (s.regs .rax).setWidth 32).setWidth 64 = (0 : Word) := by
    rw [BitVec.xor_self]; rfl
  rw [← e] at hq
  exact go (i := .alu .xor .s32 .rax .rax) h (fun _ => rfl) rfl (hq _)

/-- `xor $1, %eax` turns a truth value round. -/
theorem x_not {b : Bool} {r : List Byte} (hr : s.regs .rax = boolWord b)
    (h : Here E s.rip (bytes [131, 240, 1] ++ r))
    (hq : ∀ f, Here E (s.rip + 3) r →
      Reaches E Q { s with regs := upd s.regs .rax (boolWord (!b)), flags := f, rip := s.rip + 3 }) :
    Reaches E Q s := by
  have e : ((s.regs .rax).setWidth 32 ^^^ (1 : Word).setWidth 32).setWidth 64 = boolWord (!b) := by
    rw [hr]; cases b <;> rfl
  rw [← e] at hq
  exact go (i := .aluImm .xor .s32 .rax 1) h (fun _ => rfl) rfl (hq _)

/-- `mov %rdx, %rax` -/
theorem x_mov_rdx {r : List Byte} (h : Here E s.rip (bytes [72, 137, 208] ++ r))
    (hq : Here E (s.rip + 3) r →
      Reaches E Q { s with regs := upd s.regs .rax (s.regs .rdx), rip := s.rip + 3 }) : Reaches E Q s :=
  go (i := .mov .s64 .rax .rdx) h (fun _ => rfl) rfl hq

/-- `add`, `sub` and `imul` of `rcx` into `rax`. -/
theorem x_arith {c : List Byte} {op : X64.Alu} {w : Word} {f : Flags} {r : List Byte}
    (hb : (c = bytes [72, 1, 200] ∧ op = .add) ∨ (c = bytes [72, 41, 200] ∧ op = .sub) ∨
      (c = bytes [72, 15, 175, 193] ∧ op = .imul))
    (hv : X64.evalAlu op (s.regs .rax) (s.regs .rcx) = (some w, f))
    (h : Here E s.rip (c ++ r))
    (hq : Here E (s.rip + c.length) r →
      Reaches E Q { s with regs := upd s.regs .rax w, flags := f, rip := s.rip + c.length }) : Reaches E Q s := by
  rcases hb with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> cases hv
  · exact go (i := .alu .add .s64 .rax .rcx) h (fun _ => rfl) rfl hq
  · exact go (i := .alu .sub .s64 .rax .rcx) h (fun _ => rfl) rfl hq
  · exact go (i := .imul .rax .rcx) h (fun _ => rfl) rfl hq

/-- `cqo; idiv %rcx` -/
theorem x_div {x y : Int} {r : List Byte} (hx : Ccam.InRange x) (hyr : Ccam.InRange y) (hy : y ≠ 0)
    (hq' : Ccam.InRange (x.tdiv y)) (hrax : s.regs .rax = enc (.int x))
    (hrcx : s.regs .rcx = enc (.int y))
    (h : Here E s.rip (bytes [72, 153] ++ (bytes [72, 247, 249] ++ r)))
    (hq : Here E (s.rip + 2 + 3) r → Reaches E Q { s with
      regs := upd (upd (upd s.regs .rdx (if (s.regs .rax).toInt < 0 then BitVec.allOnes 64 else 0))
        .rax (enc (.int (x.tdiv y)))) .rdx (enc (.int (x.tmod y)))
      flags := X64.undef, rip := s.rip + 2 + 3 }) :
    Reaches E Q s := by
  refine go (i := .cqo) h (fun _ => rfl) rfl fun h => ?_
  refine go (i := .idiv .rcx) h (fun _ => rfl) ?_ hq
  have hd := X64.cqo_dividend (s.regs .rax)
  have h1 : (s.regs .rax).toInt = x := by
    rw [hrax]; exact X64.toInt_ofInt hx.1 hx.2
  have h2 : (s.regs .rcx).toInt = y := by
    rw [hrcx]; exact X64.toInt_ofInt hyr.1 hyr.2
  rw [h1] at hd
  have hrange : y ≠ 0 ∧ -(2 ^ 63) ≤ x.tdiv y ∧ x.tdiv y < 2 ^ 63 := by
    unfold Ccam.InRange at hq'; omega
  simp only [exec, setReg]
  simp only [show ∀ w, upd s.regs .rdx w .rdx = w from fun _ => rfl,
    show ∀ w, upd s.regs .rdx w .rax = s.regs .rax from fun _ => rfl,
    show ∀ w, upd s.regs .rdx w .rcx = s.regs .rcx from fun _ => rfl, h1, h2, hd]
  rw [if_pos hrange]
  rfl

/-- `setcc %al; movzbl %al, %eax` -/
theorem x_setcc {n : Nat} {c : Cond} {b : Bool} {r : List Byte}
    (hb : (n = 148 ∧ c = .e) ∨ (n = 156 ∧ c = .l)) (hv : evalCond s.flags c = some b)
    (h : Here E s.rip (bytes [15, n, 192] ++ (bytes [15, 182, 192] ++ r)))
    (hq : Here E (s.rip + 3 + 3) r →
      Reaches E Q { s with regs := upd s.regs .rax (boolWord b), rip := s.rip + 3 + 3 }) : Reaches E Q s := by
  refine go (i := .setcc c .rax) (t := { s with regs := upd s.regs .rax (X64.setAl (s.regs .rax) b), rip := s.rip + 3 })
    h ?_ ?_ fun h => ?_
  · intro r; rcases hb with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩ <;> rfl
  · simp only [exec, hv]; rfl
  refine go (i := .movzx .rax .rax) h (fun _ => rfl) ?_ hq
  have hu : upd (upd s.regs .rax (X64.setAl (s.regs .rax) b)) Reg.rax (boolWord b) =
      upd s.regs .rax (boolWord b) := by
    funext x; simp only [upd]; split <;> rfl
  simp only [exec, setReg]
  rw [← hu]
  simp only [upd, if_true, X64.movzx_setAl]
  rfl

end CapstanVerification.Compiler.Direct
