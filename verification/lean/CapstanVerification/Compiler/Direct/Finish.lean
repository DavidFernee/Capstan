import CapstanVerification.Compiler.Direct.Exec
import CapstanVerification.Compiler.Direct.Spec

/-!
How the process ends: building the result record on the stack, writing it to descriptor 3, and
`exit`.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word Flags Cond upd evalCond)

variable {E : Env} {s : State} {Q : State → Prop}

/-! ### The instructions used only here -/

theorem syscall_exit {n next : Nat} (ha : s.regs .rax = 60) (hd : s.regs .rdi = BitVec.ofNat 64 n) :
    syscall E s next = .exit (BitVec.ofNat 8 n) s.out := by
  unfold syscall
  rw [if_pos ha, hd]
  congr 1
  apply BitVec.eq_of_toNat_eq
  simp only [BitVec.toNat_setWidth, BitVec.toNat_ofNat]
  omega

theorem x_exit {r w : List Byte} {n : Nat} (hd : s.regs .rdi = BitVec.ofNat 64 n) (hw : s.out = w)
    (h : Here E s.rip (exitCall ++ r)) :
    Reaches E (fun t => step E t = .exit (BitVec.ofNat 8 n) w) s := by
  simp only [exitCall, List.append_assoc] at h
  refine x_mov32 (d := .rax) (by decide) (.inl ⟨rfl, rfl⟩) h fun h => .here ?_
  have hin := h.inside
  obtain ⟨_, u, hu⟩ := h
  unfold step
  rw [if_pos hin, hu, List.append_assoc,
    show ∀ r, decode (bytes [15, 5] ++ r) = some (.syscall, 2) from fun _ => rfl]
  subst hw
  exact syscall_exit rfl hd

/-- `ccam_direct_exit` -/
theorem x_exit_status {r w : List Byte} {n : Nat} (hn : n < 2 ^ 32) (hw : s.out = w)
    (h : Here E s.rip (exit n ++ r)) :
    Reaches E (fun t => step E t = .exit (BitVec.ofNat 8 n) w) s := by
  simp only [exit, List.append_assoc] at h
  exact x_mov32 (d := .rdi) hn (.inr (.inr (.inr ⟨rfl, rfl⟩))) h fun h => x_exit rfl hw h

/-- `write(3, buf, n)` where the bytes at `buf` are `bs`. -/
theorem x_syscall_write {bs r : List Byte} {n : Nat} (ha : s.regs .rax = 1) (hd : s.regs .rdi = 3)
    (hn : (s.regs .rdx).toNat = n) (hr : readBytes E s (s.regs .rsi).toNat n = some bs)
    (h : Here E s.rip (bytes [15, 5] ++ r))
    (hq : Here E (s.rip + 2) r → Reaches E Q { s with
      regs := upd (upd (upd s.regs .rax (E.answer n)) .rcx (BitVec.ofNat 64 (s.rip + 2))) .r11 E.junk
      out := s.out ++ (if 0 ≤ (E.answer n).toInt then bs.take (E.answer n).toNat else [])
      rip := s.rip + 2 }) : Reaches E Q s := by
  subst hn
  refine go (i := .syscall) h (fun _ => rfl) ?_ hq
  show syscall E s (s.rip + 2) = _
  unfold syscall
  rw [if_neg (by rw [ha]; decide), if_pos ⟨ha, by rw [hd]; rfl⟩, hr]

/-- `mov %rsp, %rsi` and `mov %rsp, %rdi` -/
theorem x_mov_rsp {c : List Byte} {d : Reg} {r : List Byte}
    (hb : (c = bytes [72, 137, 230] ∧ d = .rsi) ∨ (c = bytes [72, 137, 231] ∧ d = .rdi))
    (h : Here E s.rip (c ++ r))
    (hq : Here E (s.rip + 3) r →
      Reaches E Q { s with regs := upd s.regs d (s.regs .rsp), rip := s.rip + 3 }) : Reaches E Q s := by
  rcases hb with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩
  · exact go (i := .mov .s64 .rsi .rsp) h (fun _ => rfl) rfl hq
  · exact go (i := .mov .s64 .rdi .rsp) h (fun _ => rfl) rfl hq

/-- `cmp $n, %rax`, in its short or its long form. -/
theorem x_cmp_rax {n : Nat} {r : List Byte} (hn : n < 2 ^ 31)
    (h : Here E s.rip ((if n ≤ 127 then bytes [72, 131, 248, n] else bytes [72, 61] ++ n32 n) ++ r))
    (hq : ∀ rip, Here E rip r → Reaches E Q { s with
      flags := X64.flagsSub (s.regs .rax) (BitVec.ofNat 64 n), rip := rip }) :
    Reaches E Q s := by
  by_cases h1 : n ≤ 127
  · rw [if_pos h1] at h
    have e : (BitVec.ofNat 8 n).signExtend 64 = BitVec.ofNat 64 n := by
      apply BitVec.eq_of_toInt_eq
      rw [BitVec.toInt_signExtend_of_le (by decide), BitVec.toInt_eq_toNat_cond,
        BitVec.toInt_eq_toNat_cond]
      simp only [BitVec.toNat_ofNat]
      rw [Nat.mod_eq_of_lt (by omega), Nat.mod_eq_of_lt (by omega), if_pos (by omega),
        if_pos (by omega)]
    rw [← e] at hq
    exact go (i := .aluImm .cmp .s64 .rax ((BitVec.ofNat 8 n).signExtend 64)) h (fun _ => rfl) rfl (hq _)
  · rw [if_neg h1, List.append_assoc] at h
    rw [← j32_sx hn] at hq
    exact go2 (i := .aluImm .cmp .s64 .rax ((j32 (BitVec.ofNat 32 n)).signExtend 64)) h (fun _ => rfl)
      rfl (hq _)

/-- `cmove %edx, %edi` -/
theorem x_cmove {b : Bool} {n m : Nat} {r : List Byte} (hv : evalCond s.flags .e = some b)
    (hdi : s.regs .rdi = BitVec.ofNat 64 n) (hdx : s.regs .rdx = BitVec.ofNat 64 m)
    (hn : n < 2 ^ 32) (hm : m < 2 ^ 32) (h : Here E s.rip (bytes [15, 68, 250] ++ r))
    (hq : Here E (s.rip + 3) r → Reaches E Q { s with
      regs := upd s.regs .rdi (BitVec.ofNat 64 (if b then m else n)), rip := s.rip + 3 }) : Reaches E Q s := by
  refine go (i := .cmov .e .rdi .rdx) h (fun _ => rfl) ?_ hq
  have e : ∀ k, k < 2 ^ 32 → low .s32 (BitVec.ofNat 64 k) = BitVec.ofNat 64 k := by
    intro k hk
    apply BitVec.eq_of_toNat_eq
    simp only [low, BitVec.toNat_setWidth, BitVec.toNat_ofNat]
    omega
  simp only [exec, hv]
  cases b
  · show Result.next { s with regs := upd s.regs .rdi (low .s32 (s.regs .rdi)), rip := _ } = _
    rw [hdi, e n hn]; rfl
  · show Result.next { s with regs := upd s.regs .rdi (low .s32 (s.regs .rdx)), rip := _ } = _
    rw [hdx, e m hm]; rfl

/-! ### Writing the result -/

/-- `ccam_direct_write_result`: `l` is at `rsp`. -/
theorem x_write {l r : List Byte} {a n fail : Nat} (hl' : l.length = n)
    (hsp : s.regs .rsp = BitVec.ofNat 64 a)
    (hm : Holds s.mem a l) (hlo : E.lo ≤ a) (hhi : a + n ≤ E.hi) (hsm : E.hi < 2 ^ 64)
    (hap : E.base + E.image.length ≤ E.lo ∨ E.hi ≤ E.base) (hl : n < 2 ^ 31)
    (hf : fail < 2 ^ 31) (ho : s.out = [])
    (h : Here E s.rip (writeResult n fail ++ r)) :
    Reaches E (fun t => ∃ st w, step E t = .exit st w ∧
      ((E.answer n = BitVec.ofNat 64 n ∧ w = l ∧ st = 0) ∨
       (E.answer n ≠ BitVec.ofNat 64 n ∧ st = BitVec.ofNat 8 fail))) s := by
  subst hl'
  simp only [writeResult, List.append_assoc] at h
  refine x_mov_rsp (.inl ⟨rfl, rfl⟩) h fun h => ?_
  refine x_mov32 (d := .rdx) (by omega) (.inr (.inr (.inl ⟨rfl, rfl⟩))) h fun h => ?_
  refine x_mov32 (d := .rdi) (by decide) (.inr (.inr (.inr ⟨rfl, rfl⟩))) h fun h => ?_
  refine x_mov32 (d := .rax) (by decide) (.inl ⟨rfl, rfl⟩) h fun h => ?_
  have hr : ∀ s' : State, s'.mem = s.mem → readBytes E s' (BitVec.ofNat 64 a).toNat
      (BitVec.ofNat 64 l.length).toNat = some l := by
    intro s' h'
    rw [BitVec.toNat_ofNat, BitVec.toNat_ofNat, Nat.mod_eq_of_lt (by omega), Nat.mod_eq_of_lt (by omega)]
    exact readBytes_holds (h' ▸ hm) hlo hhi hap
  have hn : (BitVec.ofNat 64 l.length).toNat = l.length := by
    rw [BitVec.toNat_ofNat, Nat.mod_eq_of_lt (by omega)]
  refine x_syscall_write (bs := l) rfl rfl hn ?_ h fun h => ?_
  · show readBytes E _ (s.regs .rsp).toNat _ = _
    rw [hn] at hr
    rw [hsp]
    exact hr _ rfl
  refine x_cmp_rax hl h fun rip h => ?_
  refine x_mov32 (d := .rdi) (by omega) (.inr (.inr (.inr ⟨rfl, rfl⟩))) h fun h => ?_
  refine x_mov32 (d := .rdx) (n := 0) (by decide) (.inr (.inr (.inl ⟨rfl, rfl⟩))) h fun h => ?_
  refine x_cmove (X64.cmp_eq _ _) (n := fail) (m := 0) rfl rfl (by omega) (by decide) h fun h => ?_
  refine (x_exit rfl rfl h).bind fun t ht => .here ⟨_, _, ht, ?_⟩
  show (_ ∧ s.out ++ _ = l ∧ _) ∨ _
  simp only [setReg, upd, reduceCtorEq, if_true, if_false]
  by_cases ha : E.answer l.length = BitVec.ofNat 64 l.length
  · left
    refine ⟨ha, ?_, by simp [ha]⟩
    rw [ho, ha, hn]
    have : 0 ≤ (BitVec.ofNat 64 l.length).toInt := by
      rw [BitVec.toInt_eq_toNat_cond, hn]; split <;> omega
    simp [this]
  · right
    exact ⟨ha, by simp [ha]⟩

/-! ### The copy of the template -/

theorem Here.byte {a : Nat} {x : Byte} {l : List Byte} (h : Here E a (x :: l)) (s : State) :
    readByte E s a = some x := by
  have hin := h.inside
  obtain ⟨h1, t, ht⟩ := h
  unfold readByte
  rw [if_pos hin]
  have := congrArg (·[0]?) ht
  simpa using this

theorem toNat_ofNat {n : Nat} (h : n < 2 ^ 64) : (BitVec.ofNat 64 n).toNat = n := by
  rw [BitVec.toNat_ofNat, Nat.mod_eq_of_lt h]

theorem ofNat_succ (n : Nat) : BitVec.ofNat 64 n + 1 = BitVec.ofNat 64 (n + 1) :=
  (BitVec.ofNat_add n 1).symm

/-- `rep movsb` from the code to the stack. -/
theorem x_rep {r : List Byte} : ∀ {t : List Byte} {s : State} {a b : Nat},
    s.regs .rcx = BitVec.ofNat 64 t.length → s.regs .rsi = BitVec.ofNat 64 b →
    s.regs .rdi = BitVec.ofNat 64 a → s.df = false → t.length < 2 ^ 32 →
    Here E b t → E.lo ≤ a → a + t.length ≤ E.hi → E.hi < 2 ^ 64 → b + t.length < 2 ^ 64 →
    Here E s.rip (bytes [243, 164] ++ r) →
    (∀ regs m, (∀ q, q ≠ .rcx → q ≠ .rsi → q ≠ .rdi → regs q = s.regs q) → Holds m a t →
      (∀ x, x < a ∨ a + t.length ≤ x → m x = s.mem x) → Here E (s.rip + 2) r →
      Reaches E Q { s with regs := regs, mem := m, rip := s.rip + 2 }) → Reaches E Q s := by
  have hstep : ∀ {s : State}, Here E s.rip (bytes [243, 164] ++ r) →
      step E s = exec E s (s.rip + 2) .repMovsb := by
    intro s h
    have hin := h.inside
    obtain ⟨_, u, hu⟩ := h
    unfold step
    rw [if_pos hin, hu]
    rfl
  intro t
  induction t with
  | nil =>
      intro s a b hc _ _ hd _ _ _ _ _ _ h hq
      refine .step (t := { s with rip := s.rip + 2 }) ?_
        (hq s.regs s.mem (fun _ _ _ _ => rfl) .nil (fun _ _ => rfl) h.drop)
      rw [hstep h]
      simp only [exec, hd, Bool.false_eq_true, if_false]
      rw [if_pos (by rw [hc]; rfl)]
  | cons x t ih =>
      intro s a b hc hs hi hd hn hb hlo hhi hsm hbs h hq
      simp only [List.length_cons] at hc hn hhi hbs hq
      refine .step (t := { s with
        regs := upd (upd (upd s.regs .rcx (s.regs .rcx - 1)) .rsi (s.regs .rsi + 1)) .rdi
          (s.regs .rdi + 1)
        mem := upd s.mem a x }) ?_ ?_
      · rw [hstep h]
        have h0 : s.regs .rcx ≠ 0 := by
          rw [hc]; intro h
          have := congrArg BitVec.toNat h
          rw [toNat_ofNat (by omega)] at this
          simp at this
        have ea : (s.regs .rdi).toNat = a := by rw [hi, toNat_ofNat (by omega)]
        have eb : (s.regs .rsi).toNat = b := by rw [hs, toNat_ofNat (by omega)]
        simp only [exec, hd, Bool.false_eq_true, if_false, h0, ea, eb, hb.byte s]
        rw [if_pos ⟨by omega, by omega⟩]
      · refine ih (a := a + 1) (b := b + 1) ?_ ?_ ?_ hd (by omega) (Here.drop (c := [x]) hb) (by omega)
          (by omega) hsm (by omega) h ?_
        · show s.regs .rcx - 1 = _
          rw [hc, ← ofNat_succ, BitVec.add_sub_cancel]
        · show s.regs .rsi + 1 = _
          rw [hs, ofNat_succ]
        · show s.regs .rdi + 1 = _
          rw [hi, ofNat_succ]
        · intro regs m h1 h2 h3 h4
          refine hq regs m ?_ (.cons ?_ h2) ?_ h4
          · intro q q1 q2 q3
            rw [h1 q q1 q2 q3]
            simp [upd, q1, q2, q3]
          · rw [h3 a (by omega)]; simp [upd]
          · intro y hy
            rw [h3 y (by omega)]
            simp [upd, show y ≠ a by omega]

end CapstanVerification.Compiler.Direct
