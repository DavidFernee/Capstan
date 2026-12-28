import CapstanVerification.Compiler.Direct.Finish

/-!
`ccam_direct_record`: copy the template to the stack, fill in the value or the place and the steps,
and write it.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word Flags Cond upd evalCond)

variable {E : Env} {s : State} {Q : State → Prop}

/-- The template with everything filled in. -/
def filled (v : Word) (steps pc : Nat) : Kind → List Byte
  | .value => record 0 0 v (BitVec.ofNat 64 steps) 4294967295 4294967295 "" ""
  | .void => record 1 0 0 (BitVec.ofNat 64 steps) 4294967295 4294967295 "" ""
  | .trap code fn name detail => record 2 code 0 (BitVec.ofNat 64 steps) fn pc name detail

theorem strBytes_length (s : String) : (strBytes s).length = s.length := by
  simp [strBytes, String.length]

theorem record_length (kind trap : Nat) (v steps : Word) (fn pc : Nat) (name detail : String) :
    (record kind trap v steps fn pc name detail).length = 48 + name.length + detail.length := by
  simp only [record, List.length_append, strBytes_length, n32_length, le64_length]
  rfl

theorem filled_length (v steps pc k) : (filled v steps pc k).length = (template k).length := by
  cases k <;> simp only [filled, template, record_length]

/-- The parts of a record. -/
theorem record_parts (kind trap fn : Nat) (name detail : String) :
    ∃ A B, A.length = 16 ∧ ∀ (v steps : Word) (pc : Nat), record kind trap v steps fn pc name detail =
      A ++ le64 v ++ (le64 steps ++ n32 fn ++ n32 pc ++ B) := by
  refine ⟨bytes [67, 67, 65, 77, 82, 69, 83, 0] ++ le16 1 ++ le16 kind ++ n32 trap,
    n32 name.length ++ n32 detail.length ++ strBytes name ++ strBytes detail, rfl, ?_⟩
  intro v steps pc
  simp only [record, List.append_assoc]

theorem x_lea {r : List Byte} (h : Here E s.rip (bytes [72, 141, 53] ++ (n32 5 ++ r)))
    (hq : Here E (s.rip + 7) r → Reaches E Q { s with
      regs := upd s.regs .rsi (BitVec.ofNat 64 (s.rip + 7 + 5)), rip := s.rip + 7 }) :
    Reaches E Q s := by
  refine go2 (i := .lea .rsi 5) h (fun _ => rfl) ?_ hq
  show Result.next _ = _
  rw [show (5 : Word) = BitVec.ofNat 64 5 from rfl, ← BitVec.ofNat_add]
  rfl

/-- `jmp` over `t`. -/
theorem x_skip {t r : List Byte} (ht : t.length < 2 ^ 30) (hs : s.rip < 2 ^ 30)
    (h : Here E s.rip (bytes [233] ++ (n32 t.length ++ (t ++ r))))
    (hq : Here E (s.rip + 5) t → Here E (s.rip + 5 + t.length) r →
      Reaches E Q { s with rip := s.rip + 5 + t.length }) : Reaches E Q s := by
  refine go2 (i := .jmp ((j32 (BitVec.ofNat 32 t.length)).signExtend 64)) h (fun _ => rfl) ?_
    (fun h => hq h.take h.drop)
  show Result.next { s with rip := relAddr (s.rip + 5) _ } = _
  rw [j32_sx (by omega)]
  unfold relAddr
  rw [← BitVec.ofNat_add, toNat_ofNat (by omega)]

/-- `sub %r9d, %edx` -/
theorem x_used {n k : Nat} {r : List Byte} (hd : s.regs .rdx = BitVec.ofNat 64 n)
    (h9 : s.regs .r9 = BitVec.ofNat 64 (n - k)) (hn : n < 2 ^ 31) (hk : k ≤ n)
    (h : Here E s.rip (bytes [68, 41, 202] ++ r))
    (hq : ∀ f, Here E (s.rip + 3) r → Reaches E Q { s with
      regs := upd s.regs .rdx (BitVec.ofNat 64 k), flags := f, rip := s.rip + 3 }) :
    Reaches E Q s := by
  have e : ((s.regs .rdx).setWidth 32 - (s.regs .r9).setWidth 32).setWidth 64 = BitVec.ofNat 64 k := by
    rw [hd, h9, sub32 (by omega) (by omega)]; congr 1; omega
  rw [← e] at hq
  exact go (i := .alu .sub .s32 .rdx .r9) h (fun _ => rfl) rfl (hq _)

theorem x_cld {r : List Byte} (h : Here E s.rip (bytes [252] ++ r))
    (hq : Here E (s.rip + 1) r → Reaches E Q { s with df := false, rip := s.rip + 1 }) :
    Reaches E Q s := go (i := .cld) h (fun _ => rfl) rfl hq

theorem spAddr_ofNat {a d : Nat} (h : s.regs .rsp = BitVec.ofNat 64 a) (hs : a + d < 2 ^ 64) :
    spAddr s (BitVec.ofNat 64 d) = a + d := by
  unfold spAddr
  rw [h, ← BitVec.ofNat_add, toNat_ofNat hs]

theorem ofNat_sub {a d : Nat} (h : d ≤ a) :
    BitVec.ofNat 64 a - BitVec.ofNat 64 d = BitVec.ofNat 64 (a - d) := by
  rw [show a = (a - d) + d by omega, BitVec.ofNat_add, BitVec.add_sub_cancel]
  congr 1; omega

/-- The value or the place goes into the copy. -/
theorem x_fill {k : Kind} {v : Word} {pc a : Nat} {r : List Byte} (hsp : s.regs .rsp = BitVec.ofNat 64 a)
    (hm : Holds s.mem a (template k)) (hlo : E.lo ≤ a) (hhi : a + (template k).length ≤ E.hi)
    (hsm : E.hi < 2 ^ 64)
    (hv : k = .value → s.regs .rax = v)
    (hp : (∃ c f n d, k = .trap c f n d) → s.regs .r10 = BitVec.ofNat 64 pc)
    (h : Here E s.rip (fill k ++ r))
    (hq : ∀ m rip, (∃ A B, A.length = 24 ∧ Holds m a (A ++ le64 0 ++ B) ∧
        ∀ n, filled v n pc k = A ++ le64 (BitVec.ofNat 64 n) ++ B) → Here E rip r →
      Reaches E Q { s with mem := m, rip := rip }) : Reaches E Q s := by
  have hlen : 48 ≤ (template k).length := by cases k <;> simp only [template, record_length] <;> omega
  cases k with
  | void =>
      refine hq s.mem s.rip ?_ h
      obtain ⟨A, B, hA, hr⟩ := record_parts 1 0 4294967295 "" ""
      refine ⟨A ++ le64 0, n32 4294967295 ++ n32 4294967295 ++ B, by simp [hA, le64_length], ?_, ?_⟩
      · have := hm; simp only [template] at this; rw [hr] at this; simpa only [List.append_assoc] using this
      · intro n; simp only [filled]; rw [hr]; simp only [List.append_assoc]
  | value =>
      obtain ⟨A, B, hA, hr⟩ := record_parts 0 0 4294967295 "" ""
      refine x_store8 (.inl ⟨rfl, rfl, rfl⟩) h (spAddr_ofNat hsp (by omega)) ⟨by omega, by omega⟩ fun h => ?_
      refine hq _ _ ⟨A ++ le64 v, n32 4294967295 ++ n32 4294967295 ++ B, by simp [hA, le64_length], ?_, ?_⟩ h
      · simp only [template] at hm; rw [hr] at hm
        have := hm.wr (w := s.regs .rax) (n := 8) rfl (p := a + 16) (by rw [hA])
        rw [low8_64, hv rfl] at this
        rw [hv rfl]
        simpa only [List.append_assoc] using this
      · intro n; simp only [filled]; rw [hr]; simp only [List.append_assoc]
  | trap c f nm d =>
      obtain ⟨A, B, hA, hr⟩ := record_parts 2 c f nm d
      refine x_store_r10 h (spAddr_ofNat (d := 36) hsp (by omega)) ⟨by omega, by omega⟩ fun h => ?_
      refine hq _ _ ⟨A ++ le64 0, n32 f ++ n32 pc ++ B, by simp [hA, le64_length], ?_, ?_⟩ h
      · simp only [template] at hm; rw [hr] at hm
        have hm' : Holds s.mem a ((A ++ le64 0 ++ le64 0 ++ n32 f) ++ n32 0 ++ B) := by
          simpa only [List.append_assoc] using hm
        have := hm'.wr (w := s.regs .r10) (n := 4) rfl (p := a + 36) (by simp [hA, le64_length, n32_length])
        rw [hp ⟨_, _, _, _, rfl⟩, low8_32] at this
        rw [hp ⟨_, _, _, _, rfl⟩]
        simpa only [List.append_assoc] using this
      · intro n; simp only [filled]; rw [hr]; simp only [List.append_assoc]

/-- `ccam_direct_record` -/
theorem x_record {k : Kind} {v : Word} {budget n pc b : Nat} {r : List Byte}
    (hsp : s.regs .rsp = BitVec.ofNat 64 b) (h9 : s.regs .r9 = BitVec.ofNat 64 (budget - n))
    (hb : budget < 2 ^ 31) (hn : n ≤ budget) (hk : (template k).length ≤ 1136)
    (hv : k = .value → s.regs .rax = v)
    (hp : (∃ c f n d, k = .trap c f n d) → s.regs .r10 = BitVec.ofNat 64 pc)
    (hlo : E.lo + 1136 ≤ b) (hhi : b ≤ E.hi) (hsm : E.hi < 2 ^ 64)
    (hap : E.base + E.image.length ≤ E.lo ∨ E.hi ≤ E.base) (hs : s.rip < 2 ^ 29) (ho : s.out = [])
    (h : Here E s.rip (writeRecord budget k ++ r)) :
    Reaches E (fun t => ∃ st w, step E t = .exit st w ∧
      ((E.answer (template k).length = BitVec.ofNat 64 (template k).length ∧
          w = filled v n pc k ∧ st = 0) ∨
       (E.answer (template k).length ≠ BitVec.ofNat 64 (template k).length ∧ st = 76))) s := by
  simp only [writeRecord, List.append_assoc] at h
  refine x_lea h fun h => ?_
  refine x_skip (by omega) (by show s.rip + 7 < _; omega) h fun ht h => ?_
  refine x_adjust (res := true) (n := (template k).length) (by omega)
    (by simpa only [adjust, List.append_assoc] using h) fun f h => ?_
  have hsp' : s.regs .rsp - BitVec.ofNat 64 (template k).length =
      BitVec.ofNat 64 (b - (template k).length) := by rw [hsp, ofNat_sub (by omega)]
  refine x_mov_rsp (.inr ⟨rfl, rfl⟩) h fun h => ?_
  refine x_mov32 (d := .rcx) (by omega) (.inr (.inl ⟨rfl, rfl⟩)) h fun h => ?_
  refine x_cld h fun h => ?_
  refine x_rep (t := template k) (a := b - (template k).length) (b := s.rip + 7 + 5) rfl rfl hsp' rfl
    (by omega) ht (by omega) (by omega) hsm (by omega) h fun regs m hr hm _ h => ?_
  have q1 : regs .rsp = BitVec.ofNat 64 (b - (template k).length) :=
    (hr .rsp (by decide) (by decide) (by decide)).trans hsp'
  have q2 : regs .rax = s.regs .rax := hr .rax (by decide) (by decide) (by decide)
  have q3 : regs .r10 = s.regs .r10 := hr .r10 (by decide) (by decide) (by decide)
  have q4 : regs .r9 = s.regs .r9 := hr .r9 (by decide) (by decide) (by decide)
  refine x_fill (v := v) (pc := pc) q1 hm (by omega) (by omega) hsm (fun e => q2.trans (hv e))
    (fun e => q3.trans (hp e)) h fun m rip ⟨A, B, hA, hm, hf⟩ h => ?_
  refine x_mov32 (d := .rdx) (n := budget) (by omega) (.inr (.inr (.inl ⟨rfl, rfl⟩))) h fun h => ?_
  refine x_used (n := budget) (k := n) rfl (q4.trans h9) hb hn h fun f h => ?_
  have hlen : 48 ≤ (template k).length := by cases k <;> simp only [template, record_length] <;> omega
  refine x_store8 (.inr ⟨rfl, rfl, rfl⟩) h (spAddr_ofNat q1 (by omega)) ⟨by omega, by omega⟩ fun h => ?_
  have hm' := hm.wr (w := BitVec.ofNat 64 n) (n := 8) rfl (p := b - (template k).length + 24) (by rw [hA])
  rw [low8_64, ← hf] at hm'
  exact x_write (l := filled v n pc k) (fail := 76) (a := b - (template k).length)
    (filled_length v n pc k) q1 hm' (by omega) (by omega) hsm hap (by omega) (by decide) ho h

end CapstanVerification.Compiler.Direct
