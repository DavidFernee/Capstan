import CapstanVerification.Compiler.Direct.Calls

/-!
**The program file does what the program means.** For every valid CCAM v0.1 program that the direct
backend takes, a Linux process started from the file `elf P o` ends exactly as CCAM says: its
result record (or bare value) on descriptor 3 and its exit status show CCAM's outcome and its
number of steps, or the status says that the result could not be written.

`elf_correct` is the forward direction. `elf_refines` is the one to read for safety: *every* way
the process can end is CCAM's one outcome. The machine never faults, so it never reads or writes
outside its stack, never runs a byte that is not an instruction of the file, never uses an
undefined flag and never divides by zero.

What the theorem is about, and what it is not, is in `docs/architecture/LEAN-COMPILER-PROOF.md`.
-/

namespace CapstanVerification.Compiler.Direct

open X64 (Word Flags Cond upd evalCond)
open Ccam (Program Func Limits Frame Outcome TrapCode Next RegFile ValOk InRange Valid Reach DstOk)

variable {P : Program} {o : Options} {E : Env} {f : Func} {b : Nat} {cs : Ccam.State} {s : State}
  {Q : State → Prop}

/-- Every instruction, after its step charge. -/
theorem exec_sim {i : CInstr} (H : Setup P o E) (h : Ready P o E f b cs s i)
    (hc : At P o E s.rip (body P o cs.top.fn f i)) :
    FollowsE P o E cs.steps cs.top.fn cs.top.pc s (Ccam.exec P (limits o) f cs i) := by
  have hf := H.valid.funcs f (List.mem_of_getElem? h.inv.func)
  have hok := hf.instrs _ _ h.code
  have hflow : ∀ {t}, t ∈ Ccam.succs cs.top.pc i → t < f.code.length :=
    fun ht => hf.flow _ (.next h.reach h.code ht)
  cases i with
  | constI d x =>
      exact const_sim (v := .int x) H h rfl (by simp [Ccam.succs]) rfl hok.1 hok.2 hc
  | constB d x =>
      exact const_sim (v := .bool x) H h rfl (by simp [Ccam.succs]) (by cases x <;> rfl) hok trivial hc
  | move d r => obtain ⟨t, h1, h2⟩ := hok; exact move_sim H h h1 h2 hc
  | arith op d l r =>
      obtain ⟨h1, h2, h3⟩ := hok
      cases op with
      | add => exact addsub_sim H h (.inl rfl) h1 h2 h3 hc
      | sub => exact addsub_sim H h (.inr (.inl rfl)) h1 h2 h3 hc
      | mul => exact addsub_sim H h (.inr (.inr rfl)) h1 h2 h3 hc
      | div => exact div_sim H h h1 h2 h3 hc
      | rem => exact rem_sim H h h1 h2 h3 hc
  | cmp op d l r => exact cmp_sim H h hok.1 hok.2.1 hok.2.2 hc
  | notB d r => exact notB_sim H h hok.1 hok.2 hc
  | jump t => exact jump_sim H h (hflow (by simp [Ccam.succs])) hc
  | branch c t e =>
      exact branch_sim H h hok.1 (hflow (by simp [Ccam.succs])) (hflow (by simp [Ccam.succs])) hc
  | call dst callee args =>
      obtain ⟨g, hg, hdst, hargs⟩ := hok
      exact call_sim H h hg hdst hargs hc
  | ret r => obtain ⟨t, h1, h2⟩ := hok; exact ret_sim H h h1 h2 hc
  | retVoid => exact retVoid_sim H h hok hc
  | trap reason => exact explicit_sim H h hok hc

/-! ### The step charge -/

theorem pc_le_addr {k : Nat} (h : P.funcs[k]? = some f) : ∀ {pc : Nat}, pc ≤ f.code.length →
    pc ≤ addr P o (.instr k pc) := by
  intro pc
  induction pc with
  | zero => intro _; exact Nat.zero_le _
  | succ pc ih =>
      intro hp
      have := ih (by omega)
      rw [addr_succ h (List.getElem?_eq_getElem (by omega : pc < f.code.length))]
      have : 0 < size (instrItems P o k f pc f.code[pc]) := by
        simp only [instrItems, charge, size, List.map_append, List.map_cons, List.cons_append, sum_append,
          List.sum_cons, Item.size, List.length_append, bytes_length, List.length_cons]
        omega
      omega

/-- The first piece of the charge: note the position, and test the steps left. -/
def note (o : Options) (pc : Nat) : List Byte :=
  (if o.record then bytes [65, 186] ++ n32 pc else []) ++ bytes [69, 133, 201]

theorem x_note {n pc : Nat} {r : List Byte} (h9 : s.regs .r9 = BitVec.ofNat 64 n) (hn : n < 2 ^ 31)
    (hp : pc < 2 ^ 32)
    (h : Here E s.rip ((note o pc) ++ r))
    (hq : ∀ regs fl, (∀ q, q ≠ .r10 → regs q = s.regs q) →
      (o.record = true → regs .r10 = BitVec.ofNat 64 pc) → evalCond fl .e = some (decide (n = 0)) →
      Here E (s.rip + (note o pc).length) r →
      Reaches E Q { s with
        regs := regs, flags := fl
        rip := s.rip + (note o pc).length }) : Reaches E Q s := by
  unfold note at h hq
  cases hr : o.record with
  | true =>
      simp only [hr, if_true, List.append_assoc] at h hq
      refine x_mov32x (d := .r10) (b := 186) hp (.inr (.inr ⟨rfl, rfl⟩)) h fun h => ?_
      refine x_test_r9 (n := n) h9 hn h fun fl hfl h => ?_
      exact hq (upd s.regs .r10 (BitVec.ofNat 64 pc)) fl (fun q hq => if_neg hq) (fun _ => rfl) hfl h
  | false =>
      simp only [hr, if_neg Bool.false_ne_true, List.nil_append] at h hq
      refine x_test_r9 h9 hn h fun fl hfl h => ?_
      exact hq s.regs fl (fun _ _ => rfl) (fun e => by cases e) hfl h

theorem Setup.within (H : Setup P o E) {a : Nat} {l : List Byte} (h : Here E a l) :
    l.length = 0 ∨ a + l.length < 2 ^ 29 := by
  obtain ⟨h1, t, ht⟩ := h
  have := congrArg List.length ht
  have hc := H.taken.code
  rw [List.length_drop, List.length_append, H.image, elf, List.length_append, header_length] at this
  have := H.base
  omega

/-- One CCAM transition, from any related pair of states. -/
theorem step_sim (H : Setup P o E) (h : Rel P o E cs s) :
    Follows P o E (if cs.steps < o.budget then cs.steps + 1 else cs.steps) s
      (Ccam.step P (limits o) cs) := by
  obtain ⟨f, b, h, hr, hblank, hrip⟩ := h
  have hlt := (H.valid.funcs f (List.mem_of_getElem? h.func)).flow _ hr
  have hi : f.code[cs.top.pc]? = some f.code[cs.top.pc] := List.getElem?_eq_getElem hlt
  have hc := at_instr H.base H.image h.func hi
  have hnext := addr_succ (o := o) h.func hi
  have hlow := addr_lt H.base H.image H.taken.code h.func hlt
  have hpc := pc_le_addr (o := o) h.func (Nat.le_of_lt hlt)
  have htl := trap_lt H.base H.image H.taken.code h.func codeFuel
  have hbud := H.taken.budget
  have hused := h.used
  rw [← hrip] at hc hnext hlow hpc
  have hbody := hc.right
  simp only [At, instrItems, charge, jcc, place, List.cons_append, List.nil_append] at hc
  have hc : Here E s.rip (note o cs.top.pc ++ (bytes [15, 132] ++
      (rel32 (s.rip + (note o cs.top.pc).length + 2 + 4) (addr P o (.trap cs.top.fn codeFuel)) ++
        (bytes [65, 255, 201] ++ place (addr P o) (s.rip + (note o cs.top.pc).length + 9)
          (body P o cs.top.fn f f.code[cs.top.pc]))))) := hc
  generalize hi' : f.code[cs.top.pc] = i at *
  have hsz : size (instrItems P o cs.top.fn f cs.top.pc i) =
    (note o cs.top.pc).length + 9 +
      size (body P o cs.top.fn f i) := by
    rw [instrItems, size_append]; rfl
  have hsz' : size (charge o cs.top.fn cs.top.pc) =
    (note o cs.top.pc).length + 9 := rfl
  have hl9 : (note o cs.top.pc).length ≤ 9 := by unfold note; split <;> simp [bytes_length, n32_length]
  -- the charge, up to the jump
  have hcharge : ∀ Q, (∀ regs fl, (∀ q, q ≠ .r10 → regs q = s.regs q) →
      (o.record = true → regs .r10 = BitVec.ofNat 64 cs.top.pc) →
      Reaches E Q { s with
        regs := regs, flags := fl
        rip := if decide (o.budget - cs.steps = 0) then addr P o (.trap cs.top.fn codeFuel)
          else s.rip + (note o cs.top.pc).length + 6 }) → Reaches E Q s := by
    intro Q hq
    refine x_note h.fuel (by omega) (by omega) hc fun regs fl h1 h2 h3 hc => ?_
    exact x_jcc (.inr (.inr (.inl ⟨rfl, rfl⟩))) hc rfl (by dsimp only; omega) (by omega) h3
      fun _ => hq regs fl h1 h2
  have hinv : ∀ (regs : Reg → Word) fl rip, (∀ q, q ≠ .r10 → regs q = s.regs q) →
      Inv P o E f b cs { s with regs := regs, flags := fl, rip := rip } := fun regs fl rip h1 =>
    h.keep (h1 _ (by decide)) (h1 _ (by decide)) (h1 _ (by decide)) rfl rfl
  unfold Ccam.step
  by_cases hs : cs.steps < o.budget
  case neg =>
    simp only [show ¬ cs.steps < (limits o).maxSteps from hs, hs, if_false]
    refine hcharge _ fun regs fl h1 h2 => ?_
    simp only [show o.budget - cs.steps = 0 by omega, decide_true, if_true]
    exact Inv.trap H (hinv regs fl _ h1) 2 h2 (.inr (.inr (.inl ⟨rfl, rfl⟩))) rfl
  simp only [show cs.steps < (limits o).maxSteps from hs, hs, if_true, h.func, hi]
  simp only [show ¬ o.budget - cs.steps = 0 by omega, decide_false, Bool.false_eq_true, if_false] at hcharge
  have hdec : Here E (s.rip + (note o cs.top.pc).length + 6)
      (bytes [65, 255, 201] ++ place (addr P o) (s.rip + (note o cs.top.pc).length + 9) (body P o cs.top.fn f i)) :=
    hc.drop.drop.drop
  have hbl : s.rip + (note o cs.top.pc).length + 9 < 2 ^ 29 := by
    have := H.within hdec
    simp only [List.length_append, bytes_length, List.length_cons, List.length_nil] at this
    omega
  -- after the charge
  have hall : ∀ Q, (∀ regs fl, (∀ q, q ≠ .r10 → q ≠ .r9 → regs q = s.regs q) →
      (o.record = true → regs .r10 = BitVec.ofNat 64 cs.top.pc) →
      regs .r9 = BitVec.ofNat 64 (o.budget - (cs.steps + 1)) →
      Reaches E Q { s with
        regs := regs, flags := fl
        rip := s.rip + (note o cs.top.pc).length + 9 }) → Reaches E Q s := by
    intro Q hq
    refine hcharge Q fun regs fl h1 h2 => ?_
    refine x_dec (d := .r9) (n := o.budget - cs.steps) ((h1 _ (by decide)).trans h.fuel) (by omega)
      (by omega) (.inl ⟨rfl, rfl⟩) hdec fun fl _ => ?_
    exact hq _ fl (fun q e1 e2 => (if_neg e2).trans (h1 q e1)) (fun e => (if_neg (by decide)).trans (h2 e))
      ((if_pos rfl).trans (by rw [Nat.sub_sub]))
  have hexec : ∀ regs fl, (∀ q, q ≠ .r10 → q ≠ .r9 → regs q = s.regs q) →
      (o.record = true → regs .r10 = BitVec.ofNat 64 cs.top.pc) →
      regs .r9 = BitVec.ofNat 64 (o.budget - (cs.steps + 1)) →
      FollowsE P o E (cs.steps + 1) cs.top.fn cs.top.pc { s with
        regs := regs, flags := fl
        rip := s.rip + (note o cs.top.pc).length + 9 } (Ccam.exec P (limits o) f { cs with steps := cs.steps + 1 } i) := by
    intro regs fl h1 h2 h3
    refine exec_sim (b := b) (cs := { cs with steps := cs.steps + 1 }) H ⟨?_, hi, hr, hblank, h2, ?_, ?_⟩ ?_
    · exact ⟨h.func, (h1 _ (by decide) (by decide)).trans h.sp, h.regs, h.wt, h.stk, h.live, h.floor,
        h.entry, h.calls, hs, h3, fun e => (h1 _ (by decide) (by decide)).trans (h.depth e), h.fresh⟩
    · exact hbl
    · show s.rip + (note o cs.top.pc).length + 9 + size (body P o cs.top.fn f i) = _
      rw [hnext, hsz]; omega
    · rw [hsz', ← Nat.add_assoc] at hbody
      exact hbody
  revert hexec
  cases Ccam.exec P (limits o) f { cs with steps := cs.steps + 1 } i with
  | error t => intro hx; exact hall _ hx
  | ok n => intro hx; cases n <;> exact hall _ hx

theorem run_sim (H : Setup P o E) {out : Outcome} {k : Nat} :
    ∀ {n : Nat} {cs : Ccam.State} {s : State}, Rel P o E cs s →
      runSteps P (limits o) n cs = some (out, k) → Reaches E (EndsAs P o E out k) s := by
  intro n
  induction n with
  | zero => intro cs s _ h; simp [runSteps] at h
  | succ n ih =>
      intro cs s hr h
      have hs := step_sim H hr
      unfold runSteps at h
      cases hstep : Ccam.step P (limits o) cs with
      | done o' =>
          rw [hstep] at h hs
          simp only [Option.some.injEq, Prod.mk.injEq] at h
          obtain ⟨rfl, rfl⟩ := h
          exact hs
      | cont cs' =>
          rw [hstep] at h hs
          exact Reaches.bind hs fun t ht => ih ht h

/-! ### The start -/

theorem field_le64 (w : Word) (r : List Byte) : field 8 0 (le64 w ++ r) = w.toNat := by
  simp only [field, le64, List.drop_zero, List.cons_append, List.nil_append, List.take_succ_cons,
    List.take_zero, List.foldr_cons, List.foldr_nil, BitVec.extractLsb'_toNat, Nat.shiftRight_eq_div_pow]
  have h := w.isLt
  generalize w.toNat = x at *
  have e : ∀ k, x / 2 ^ (8 * (k + 1)) = x / 2 ^ (8 * k) / 2 ^ 8 := fun k => by
    rw [Nat.div_div_eq_div_mul, ← Nat.pow_add]; rfl
  have e0 : x / 2 ^ 0 = x := Nat.div_one x
  have l : x / 2 ^ 56 % 2 ^ 8 = x / 2 ^ 56 :=
    Nat.mod_eq_of_lt (Nat.div_lt_of_lt_mul (by rw [← Nat.pow_add]; exact h))
  rw [l, Nat.mul_zero, Nat.add_zero, show x / 2 ^ 56 = _ from e 6, Nat.mod_add_div,
    show x / 2 ^ (8 * 6) = _ from e 5, Nat.mod_add_div, show x / 2 ^ (8 * 5) = _ from e 4, Nat.mod_add_div,
    show x / 2 ^ (8 * 4) = _ from e 3, Nat.mod_add_div, show x / 2 ^ (8 * 3) = _ from e 2, Nat.mod_add_div,
    show x / 2 ^ (8 * 2) = _ from e 1, Nat.mod_add_div, show x / 2 ^ (8 * 1) = _ from e 0, Nat.mod_add_div,
    e0]

theorem field_left {n k : Nat} {a b : List Byte} (h : k + n ≤ a.length) :
    field n k (a ++ b) = field n k a := by
  unfold field
  rw [List.drop_append_of_le_length (by omega), List.take_append_of_le_length (by
    rw [List.length_drop]; omega)]

theorem field_right {n k : Nat} {a b : List Byte} (h : a.length ≤ k) :
    field n k (a ++ b) = field n (k - a.length) b := by
  unfold field
  rw [List.drop_append_eq_append_drop, List.drop_of_length_le h, List.nil_append]

/-- The header before the two sizes, and after them. -/
def headerA : List Byte :=
  bytes [127, 69, 76, 70, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0] ++ le16 2 ++ le16 62 ++ n32 1 ++
    le64n (4194304 + 176) ++ le64n 64 ++ le64n 0 ++ n32 0 ++ le16 64 ++ le16 56 ++ le16 2 ++
    le16 0 ++ le16 0 ++ le16 0 ++
    n32 1 ++ n32 5 ++ le64n 0 ++ le64n 4194304 ++ le64n 4194304

def headerB : List Byte :=
  le64n 4096 ++ n32 1685382481 ++ n32 6 ++ le64n 0 ++ le64n 0 ++ le64n 0 ++ le64n 0 ++ le64n 0 ++
    le64n 16

theorem header_split (n : Nat) (c : List Byte) : header n ++ c =
    headerA ++ (le64 (BitVec.ofNat 64 (176 + n)) ++ (le64 (BitVec.ofNat 64 (176 + n)) ++ (headerB ++ c))) := by
  simp only [header, headerA, headerB, le64n, List.append_assoc]

theorem headerA_length : headerA.length = 96 := by
  simp only [headerA, List.length_append, le64n, le16, le64_length, n32_length, bytes_length,
    List.length_cons, List.length_nil]

theorem headerB_length : headerB.length = 64 := by
  simp only [headerB, List.length_append, le64n, le64_length, n32_length]

/-- The kernel accepts the file, and starts it at its first instruction. -/
theorem load_header {n : Nat} {c : List Byte} (hc : c.length = n) (h0 : 0 < n) (hn : n < 2 ^ 31) :
    loadElf (header n ++ c) = some (4194304, origin) := by
  have hl : (header n ++ c).length = 176 + n := by rw [List.length_append, header_length, hc]
  have hw : (BitVec.ofNat 64 (176 + n)).toNat = 176 + n := toNat_ofNat (by omega)
  rw [header_split] at hl ⊢
  have hB : ∀ {w : Word} {r : List Byte} {n k : Nat},
      field n (112 + k) (headerA ++ (le64 w ++ (le64 w ++ r))) = field n k r := by
    intro w r n k
    rw [field_right (by rw [headerA_length]; omega), headerA_length, field_right (by
      rw [le64_length]; omega), le64_length, field_right (by rw [le64_length]; omega), le64_length]
    congr 1; omega
  generalize BitVec.ofNat 64 (176 + n) = w at *
  have hA : ∀ {r : List Byte} {n k : Nat}, k + n ≤ 96 → field n k (headerA ++ r) = field n k headerA :=
    fun h => field_left (by rw [headerA_length]; exact h)
  have hC : ∀ {n k : Nat}, k + n ≤ 64 → field n (112 + k) (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) =
      field n k headerB := fun h => hB.trans (field_left (by rw [headerB_length]; exact h))
  have s1 : field 8 96 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 176 + n := by
    rw [field_right (by rw [headerA_length]; omega), headerA_length, field_le64, hw]
  have s2 : field 8 104 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 176 + n := by
    rw [field_right (by rw [headerA_length]; omega), headerA_length, field_right (by
      rw [le64_length]; omega), le64_length, field_le64, hw]
  have f0 : (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))).take 7 =
      [0x7F#8, 0x45#8, 0x4C#8, 0x46#8, 2#8, 1#8, 1#8] := by
    rw [List.take_append_of_le_length (by rw [headerA_length]; omega)]; decide
  have f1 : field 2 16 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 2 :=
    (hA (by omega)).trans (by decide)
  have f2 : field 2 18 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 62 :=
    (hA (by omega)).trans (by decide)
  have f3 : field 4 20 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 1 :=
    (hA (by omega)).trans (by decide)
  have f4 : field 8 24 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 4194480 :=
    (hA (by omega)).trans (by decide)
  have f5 : field 8 32 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 64 :=
    (hA (by omega)).trans (by decide)
  have f6 : field 2 52 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 64 :=
    (hA (by omega)).trans (by decide)
  have f7 : field 2 54 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 56 :=
    (hA (by omega)).trans (by decide)
  have f8 : field 2 56 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 2 :=
    (hA (by omega)).trans (by decide)
  have f9 : field 4 64 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 1 :=
    (hA (by omega)).trans (by decide)
  have f10 : field 4 68 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 5 :=
    (hA (by omega)).trans (by decide)
  have f11 : field 8 72 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 0 :=
    (hA (by omega)).trans (by decide)
  have f12 : field 8 80 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 4194304 :=
    (hA (by omega)).trans (by decide)
  have f13 : field 8 112 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 4096 :=
    (hC (k := 0) (by omega)).trans (by decide)
  have f14 : field 4 120 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 0x6474E551 :=
    (hC (k := 8) (by omega)).trans (by decide)
  have f15 : field 4 124 (headerA ++ (le64 w ++ (le64 w ++ (headerB ++ c)))) = 6 :=
    (hC (k := 12) (by omega)).trans (by decide)
  have ho : origin = 4194480 := rfl
  unfold loadElf
  simp only [segment, hl, Nat.reduceAdd, s1, s2, f0, f1, f2, f3, f4, f5, f6, f7, f8, f9, f10, f11, f12, f13, f14, f15]
  rw [ho, if_pos]
  simp only [true_and, and_true]
  omega

theorem code_pos : 0 < (code P o).length := by
  rw [code, place_length, items, size_append]
  simp only [startItems, adjust, size, List.map_cons, List.sum_cons, Item.size, List.length_append,
    bytes_length, List.length_cons]
  omega

/-- The bytes a process needs free below the stack pointer it starts with. -/
def room : Nat := 3184

theorem setup (hP : Valid P) (hT : Taken P o) (hs : Started (elf P o) room E s) :
    Setup P o E ∧ s.rip = origin := by
  have h := hs.load
  rw [elf, load_header rfl code_pos (by have := hT.code; omega)] at h
  simp only [Option.some.injEq, Prod.mk.injEq] at h
  exact ⟨⟨hP, hT, h.1.symm, hs.image, hs.small, hs.image ▸ hs.apart⟩, h.2.symm⟩

theorem start_rel (H : Setup P o E) (hs : Started (elf P o) room E s) (hrip : s.rip = origin) :
    Reaches E (Rel P o E (Ccam.init P)) s := by
  obtain ⟨f, hf, hp0, hret⟩ := H.valid.entry
  have hflow := (H.valid.funcs f (List.mem_of_getElem? hf)).flow 0 .entry
  have hent := addr_lt H.base H.image H.taken.code hf hflow
  have hc := at_start H.base H.image
  have hlo := hs.low
  have hhi := hs.high
  have hsm := H.small
  have hsl := H.slots
  have hbud := H.taken.budget
  have hF : frameBytes P = slots P * 8 := rfl
  have ho : origin = 4194480 := rfl
  unfold room at hlo
  rw [← hrip] at hc
  generalize ha : (s.regs .rsp).toNat = a at *
  have hsp : s.regs .rsp = BitVec.ofNat 64 a := by rw [← ha]; simp
  have hsub : s.regs .rsp - BitVec.ofNat 64 (slots P * 8) = BitVec.ofNat 64 (a - frameBytes P) := by
    have : slots P * 8 ≤ a := by split at hsl <;> omega
    rw [hsp, ofNat_sub this, hF]
  -- the relation, once the frame is there
  have rel : ∀ (t : State) (b : Nat), t.regs .rsp = BitVec.ofNat 64 b →
      t.regs .r9 = BitVec.ofNat 64 o.budget → (calls P = true → t.regs .r8 = 1) → t.out = [] →
      b + frameBytes P + 8 * off P ≤ E.hi → Floor P E 1 b →
      t.rip = addr P o (.instr P.entry 0) → Rel P o E (Ccam.init P) t := by
    intro t b h1 h2 h3 h4 h5 h6 h7
    refine ⟨f, b, ⟨hf, h1, ?_, ?_, ⟨h5, hret⟩, by show 0 + 1 ≤ 16; decide, h6, by simp [Ccam.init], fun h => absurd rfl h,
      Nat.zero_le _, h2, h3, h4⟩, .entry, ?_, h7⟩
    · intro r v hv; simp [Ccam.init] at hv
    · intro r v hv; simp [Ccam.init] at hv
    · intro r _ _ _; exact ⟨by omega, .entry⟩
  cases hcalls : calls P with
  | true =>
      rw [hcalls, if_pos rfl] at hsl
      simp only [At, startItems, hcalls, if_true, call, place, List.cons_append, List.nil_append,
        List.append_assoc] at hc
      refine x_adjust (by omega) hc fun fl hc => ?_
      simp only [if_true]
      refine x_mov32x (n := o.budget) (d := .r9) (b := 185) (by omega) (.inr (.inl ⟨rfl, rfl⟩)) hc fun hc => ?_
      refine x_mov32x (n := 1) (d := .r8) (b := 184) (by omega) (.inl ⟨rfl, rfl⟩) hc fun hc => ?_
      have hsp8 : s.regs .rsp - BitVec.ofNat 64 (slots P * 8) - 8 = BitVec.ofNat 64 (a - frameBytes P - 8) := by
        rw [hsub]; exact ofNat_sub8 (by omega)
      refine x_call (a := a - frameBytes P - 8) hc rfl (by dsimp only; omega) (by omega) ?_
        ⟨by omega, by omega⟩ fun _ => .here ?_
      · show (s.regs .rsp - BitVec.ofNat 64 (slots P * 8) - 8).toNat = _
        rw [hsp8]; exact toNat_ofNat (by omega)
      · refine rel _ (a - frameBytes P - 8) hsp8 rfl (fun _ => rfl) hs.fresh ?_ ?_ rfl
        · have := off_le (P := P); omega
        · unfold Floor; rw [hcalls, if_pos rfl]; omega
  | false =>
      rw [hcalls, if_neg (by simp)] at hsl
      simp only [At, startItems, hcalls, if_neg Bool.false_ne_true, place, List.append_nil,
        List.append_assoc] at hc
      refine x_adjust (by omega) hc fun fl hc => ?_
      simp only [if_true]
      refine x_mov32x (r := []) (n := o.budget) (d := .r9) (b := 185) (by omega) (.inr (.inl ⟨rfl, rfl⟩)) (by simpa using hc)
        fun hc => .here ?_
      refine rel _ (a - frameBytes P) hsub rfl (by simp [hcalls]) hs.fresh ?_ ?_ ?_
      · simp only [off, hcalls]; simp; omega
      · unfold Floor; rw [hcalls]; simp; omega
      · have h0 : P.entry = 0 := by
          have := lt_of_get hf
          simp only [calls, decide_eq_false_iff_not] at hcalls
          omega
        rw [h0] at hf ⊢
        rw [addr_instr hf]
        show s.rip + 7 + 6 = _
        simp only [instrPos, funcPos, List.take_zero, List.flatMap_nil, startItems, hcalls]
        rw [hrip]; rfl

/-! ### The theorems -/

/-- **The file is correct.** If CCAM runs `P` to outcome `out` in `k` steps, the process ends, and
shows `out` and `k`. -/
theorem elf_correct (hP : Valid P) (hT : Taken P o) (hs : Started (elf P o) room E s)
    {out : Outcome} {k : Nat} (h : Ends P (limits o) out k) :
    ∃ n st w, run E n s = some (.exit st w) ∧ Shows P o E.answer out k st w := by
  obtain ⟨H, hrip⟩ := setup hP hT hs
  obtain ⟨m, hm⟩ := h
  have := (start_rel H hs hrip).bind fun t ht => run_sim H ht hm
  obtain ⟨n, x, h1, st, w, rfl, h2⟩ := this.run
    (r := fun x => ∃ st w, x = .exit st w ∧ Shows P o E.answer out k st w)
    fun t ⟨st, w, h1, h2⟩ => ⟨1, _, by simp [run, h1], st, w, rfl, h2⟩
  exact ⟨n, st, w, h1, h2⟩

/-- Every program has an outcome under the limits. -/
theorem ends_total (P : Program) (o : Options) : ∃ out k, Ends P (limits o) out k := by
  obtain ⟨out, n, h⟩ := Ccam.runs_total P (limits o)
  rw [← runSteps_run] at h
  obtain ⟨⟨a, k⟩, h1, rfl⟩ := Option.map_eq_some'.mp h
  exact ⟨a, k, n, h1⟩

/-- **Refinement.** However the process ends, it shows CCAM's outcome. In particular it never
faults. -/
theorem elf_refines (hP : Valid P) (hT : Taken P o) (hs : Started (elf P o) room E s) {n : Nat}
    {r : Result} (hr : run E n s = some r) :
    ∃ out k st w, r = .exit st w ∧ Ends P (limits o) out k ∧ Shows P o E.answer out k st w := by
  obtain ⟨out, k, h⟩ := ends_total P o
  obtain ⟨m, st, w, h1, h2⟩ := elf_correct hP hT hs h
  refine ⟨out, k, st, w, ?_, h, h2⟩
  have a := run_mono h1 n
  have b := run_mono hr m
  rw [Nat.add_comm] at b
  rw [a] at b
  exact (Option.some.inj b).symm

/-- The process always ends. -/
theorem elf_terminates (hP : Valid P) (hT : Taken P o) (hs : Started (elf P o) room E s) :
    ∃ n st w, run E n s = some (.exit st w) := by
  obtain ⟨out, k, h⟩ := ends_total P o
  obtain ⟨n, st, w, h1, _⟩ := elf_correct hP hT hs h
  exact ⟨n, st, w, h1⟩

/-- It never faults. -/
theorem elf_never_faults (hP : Valid P) (hT : Taken P o) (hs : Started (elf P o) room E s) (n : Nat) :
    run E n s ≠ some .fault := by
  intro h
  obtain ⟨_, _, _, _, h, _⟩ := elf_refines hP hT hs h
  cases h

end CapstanVerification.Compiler.Direct
