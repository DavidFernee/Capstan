import CapstanVerification.Source.Validate

/-!
The program that the evaluator's records stand for, and the main fact about the validator: when
`ccam_validate_multi_function` accepts the records, that program is `Valid`.

`decode` only reads the records; it checks nothing. The theorem has two conditions. No instruction is `EMIT_BYTES` (18),
which `CCAM-IO.md` adds and CCAM v0.1 does not have. The integer constants are 64-bit integers, as every
`int` in Capstan is; `Val.int` in this meaning of the language does not say so by itself.
-/

namespace CapstanVerification.Source

open CapstanVerification (Ty)
open Evaluator Compiler.Ccam

/-! ### Reading the records -/

def tyOf (t : Int) : Ty := if t = 2 then .bool else .int

def retOf (t : Int) : Option Ty := if t = 1 then some .int else if t = 2 then some .bool else none

def decodeSite (s : RawSite) : Instr :=
  .call (if s.has then some s.dst.toNat else none) s.callee.toNat (s.args.map Int.toNat)

/-- The instruction `r` at `pc`; a call is found among the call sites. -/
def decodeInstr (sites : List RawSite) (pc : Nat) (r : RawInstr) : Instr :=
  if r.op = 1 then .constI r.dst.toNat r.value
  else if r.op = 2 then .constB r.dst.toNat r.bool
  else if r.op = 3 then .arith .add r.dst.toNat r.lhs.toNat r.rhs.toNat
  else if r.op = 4 then .arith .sub r.dst.toNat r.lhs.toNat r.rhs.toNat
  else if r.op = 5 then .arith .mul r.dst.toNat r.lhs.toNat r.rhs.toNat
  else if r.op = 6 then .arith .div r.dst.toNat r.lhs.toNat r.rhs.toNat
  else if r.op = 7 then .arith .rem r.dst.toNat r.lhs.toNat r.rhs.toNat
  else if r.op = 8 then .cmp .eq r.dst.toNat r.lhs.toNat r.rhs.toNat
  else if r.op = 9 then .cmp .lt r.dst.toNat r.lhs.toNat r.rhs.toNat
  else if r.op = 10 then .notB r.dst.toNat r.lhs.toNat
  else if r.op = 11 then .jump r.target.toNat
  else if r.op = 12 then .branch r.lhs.toNat r.ifTrue.toNat r.ifFalse.toNat
  else if r.op = 13 then .ret r.lhs.toNat
  else if r.op = 14 then .retVoid
  else if r.op = 16 then .move r.dst.toNat r.src.toNat
  else if r.op = 17 then
    match sites.find? fun s : RawSite => decide (s.pc = (pc : Int)) with
    | some s => decodeSite s
    | none => .trap r.reason
  else .trap r.reason

def decodeFunc (f : RawFunc) : Compiler.Ccam.Func where
  name := f.name
  regTypes := f.types.map tyOf
  paramCount := f.params.toNat
  retType := retOf f.ret
  code := f.code.mapIdx (decodeInstr f.sites)

def decode (fs : List RawFunc) (entry : Int) : Compiler.Ccam.Program where
  funcs := fs.map decodeFunc
  entry := entry.toNat

/-- What the records of a CCAM v0.1 program in a running Capstan program satisfy without a check. -/
def Plain (fs : List RawFunc) : Prop := ∀ f ∈ fs, ∀ r ∈ f.code, r.op ≠ 18 ∧ InRange r.value

/-! ### What the checks mean for the program -/

theorem HasTy.get {ts : List Int} {i e : Int} (H : HasTy ts i e) : (ts.map tyOf)[i.toNat]? = some (tyOf e) := by
  rw [List.getElem?_map, H.2]; rfl

theorem call_ok {fs : List RawFunc} {f : RawFunc} {entry : Int} {s : RawSite} (H : SiteGood fs f s)
    (heads : ∀ f ∈ fs, HeadOk f) : InstrOk (decode fs entry) (decodeFunc f) (decodeSite s) := by
  obtain ⟨g, hg, ha, hT, h1, h2⟩ := H.callee.2
  have hG := heads g (List.mem_of_getElem? hg)
  refine ⟨decodeFunc g, by simp [decode, hg], ?_, ?_⟩
  · by_cases h3 : g.ret = 3
    · simp [h1 h3, DstOk, decodeFunc, h3, retOf]
    · obtain ⟨h4, h5⟩ := h2 h3
      have h5 := h5.get
      rcases hG.ret with h | h | h
      · simpa [h4, DstOk, decodeFunc, h, retOf, tyOf] using h5
      · simpa [h4, DstOk, decodeFunc, h, retOf, tyOf] using h5
      · exact absurd h h3
  · have hl : s.args.length = g.params.toNat := by omega
    have := hG.params
    apply List.ext_getElem?
    intro k
    simp only [decodeFunc, List.map_map, List.getElem?_map]
    cases hk : s.args[k]? with
    | none =>
      have := List.getElem?_eq_none_iff.1 hk
      rw [List.getElem?_eq_none (by simp; omega)]; rfl
    | some a =>
      obtain ⟨t, h3, h4⟩ := hT k a hk
      have := (List.getElem?_eq_some_iff.1 hk).1
      rw [List.getElem?_take_of_lt (by omega), List.getElem?_map, h4]
      simpa using h3.get

theorem instr_ok {fs : List RawFunc} {f : RawFunc} {entry : Int} (hp : Plain fs) (hf : f ∈ fs) (heads : ∀ f ∈ fs, HeadOk f)
    (B : BodyOk fs f) {pc : Nat} {r : RawInstr} (hr : f.code[pc]? = some r) :
    InstrOk (decode fs entry) (decodeFunc f) (decodeInstr f.sites pc r) := by
  have hm := List.mem_of_getElem? hr
  obtain ⟨h18, hv⟩ := hp f hf r hm
  by_cases h17 : r.op = 17
  · obtain ⟨s, hs, hpc⟩ := B.sites.all pc r hr h17
    have hfind : ∃ s', f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s' := by
      rw [← Option.isSome_iff_exists, List.find?_isSome]; exact ⟨s, hs, by simpa using hpc⟩
    obtain ⟨s', hs'⟩ := hfind
    simp only [decodeInstr, h17, Int.reduceEq, if_false, if_true, hs']
    exact call_ok (B.sites.good s' (List.mem_of_find?_eq_some hs')) heads
  · have G := B.single.instrs r.static (List.mem_map_of_mem hm)
    rw [RawInstr.static, if_neg h17, List.length_map] at G
    have tgt : ∀ t : Int, 0 ≤ t → t < f.code.length → t.toNat < (decodeFunc f).code.length := fun t h1 h2 => by
      simp only [decodeFunc, List.length_mapIdx]; omega
    rcases G with h | ⟨h, h1⟩ | ⟨h, h1⟩ | ⟨h, t, h1, h2⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2⟩ | ⟨h, h1, h2⟩ |
      ⟨h, h1, h2, h3⟩ | ⟨h, t, h1, h2, h3, h4⟩ | ⟨h, h1⟩ | ⟨h, h1⟩
    · exact absurd h h18
    · simp only [decodeInstr, h]; exact ⟨h1.get, hv⟩
    · simp only [decodeInstr, h]; exact h1.get
    · simp only [decodeInstr, h]; exact ⟨_, h2.get, h1.get⟩
    · rcases h with h | h | h | h | h <;> simp only [decodeInstr, h] <;> exact ⟨h1.get, h2.get, h3.get⟩
    · rcases h with h | h <;> simp only [decodeInstr, h] <;> exact ⟨h1.get, h2.get, h3.get⟩
    · simp only [decodeInstr, h]; exact ⟨h1.get, h2.get⟩
    · simp only [decodeInstr, h]; exact tgt _ h1 h2
    · simp only [decodeInstr, h]; exact ⟨h1.get, tgt _ h2.1 h2.2, tgt _ h3.1 h3.2⟩
    · simp only [decodeInstr, h]
      refine ⟨tyOf t, ?_, h1.get⟩
      rcases B.single.ret with e | e | e
      · simp [decodeFunc, retOf, e, h2 e, tyOf]
      · simp [decodeFunc, retOf, e, h3 e, tyOf]
      · exact absurd e h4
    · simp only [decodeInstr, h]; simp [InstrOk, decodeFunc, retOf, h1]
    · simp only [decodeInstr, h]; exact h1

theorem site_next (pc : Nat) (reason : String) : ∀ o : Option RawSite,
    ∀ n ∈ succs pc (match o with | some s => decodeSite s | none => .trap reason), n = pc + 1
  | none => fun _ h => nomatch h
  | some _ => fun _ h => List.mem_singleton.1 h

/-- Where the program can go, the records can go. -/
theorem succs_raw {sites : List RawSite} {pc : Nat} {r : RawInstr} {n : Nat} (h : n ∈ succs pc (decodeInstr sites pc r))
    (hv : ∀ s ∈ rawSuccs pc r, 0 ≤ s) : (n : Int) ∈ rawSuccs pc r := by
  by_cases h1 : r.op = 11
  · simp [decodeInstr, rawSuccs, h1, succs] at h hv ⊢; omega
  by_cases h2 : r.op = 12
  · simp [decodeInstr, rawSuccs, h2, succs] at h hv ⊢; omega
  by_cases h3 : (r.op = 13 ∨ r.op = 14) ∨ r.op = 15
  · rcases h3 with (h3 | h3) | h3 <;> simp [decodeInstr, h3, succs] at h
  simp only [rawSuccs, if_neg h1, if_neg h2, if_neg h3]
  have next : n = pc + 1 → (n : Int) ∈ [(pc : Int) + 1] := by rintro rfl; simp
  apply next
  refine (?_ : ∀ n ∈ succs pc (decodeInstr sites pc r), n = pc + 1) n h
  clear h hv next
  have ite : ∀ {p : Prop} [Decidable p] {a b : Instr}, (p → ∀ n ∈ succs pc a, n = pc + 1) → (¬p → ∀ n ∈ succs pc b, n = pc + 1) →
      ∀ n ∈ succs pc (if p then a else b), n = pc + 1 := by
    intro p _ a b ha hb; by_cases hp : p
    · rw [if_pos hp]; exact ha hp
    · rw [if_neg hp]; exact hb hp
  unfold decodeInstr
  repeat' refine ite (fun _ => ?_) (fun _ => ?_)
  all_goals first | omega | exact fun _ h => List.mem_singleton.1 h | exact site_next _ _ _ | (intro _ h; cases h)

theorem reach_marked {f : RawFunc} {M : List Bool} (h0 : Marked M 0) (hd : ∀ p, Marked M p → Done f.code M p) {pc : Nat}
    (h : Reach (decodeFunc f) pc) : Marked M pc := by
  induction h with
  | entry => exact h0
  | @next pc i pc' _ hi hs ih =>
    obtain ⟨-, r, hr, hm⟩ := hd _ ih
    rw [Int.toNat_ofNat] at hr
    have : i = decodeInstr f.sites pc r := by simpa [decodeFunc, hr] using hi.symm
    subst this
    exact hm _ (succs_raw hs fun s hs => (hm s hs).1)

theorem decode_valid {fs : List RawFunc} {entry : Int} (hp : Plain fs) (H : ProgOk fs entry) : Valid (decode fs entry) where
  names := by
    refine ⟨?_, fun f hf => ?_⟩
    · refine List.pairwise_iff_getElem.2 fun j k hj hk hjk e => ?_
      simp only [decode, List.length_map] at hj hk
      have := H.names j k _ _ (List.getElem?_eq_getElem hj) (List.getElem?_eq_getElem hk)
        (by simpa [decode, decodeFunc] using e)
      omega
    · obtain ⟨g, hg, rfl⟩ := List.mem_map.1 hf
      exact (H.heads g hg).name
  funcs := fun f hf => by
    obtain ⟨g, hg, rfl⟩ := List.mem_map.1 hf
    have := (H.heads g hg).params
    refine ⟨by simp only [decodeFunc, List.length_map]; omega, fun pc i hi => ?_, fun pc hr => ?_⟩
    · obtain ⟨r, hr, rfl⟩ : ∃ r, g.code[pc]? = some r ∧ decodeInstr g.sites pc r = i := by
        simpa [decodeFunc] using hi
      exact instr_ok hp hg H.heads (H.bodies g hg) hr
    · obtain ⟨M, hl, h0, hd⟩ := (H.bodies g hg).flow
      have := (List.getElem?_eq_some_iff.1 (reach_marked h0 hd hr).2).1
      simp only [decodeFunc, List.length_mapIdx]; omega
  entry := by
    obtain ⟨-, f, hf, h1, h2⟩ := H.entry
    refine ⟨decodeFunc f, by simp [decode, hf], by simp [decodeFunc, h1], ?_⟩
    rcases h2 with h | h <;> simp [decodeFunc, h, retOf]

/-- The validator accepts only programs that are `Valid`: whatever bound `n` on calls and iterations the
run is given, if it returns a result, that result is a `CCAMValidationResult`, and if it says `ok`, the
program that the records stand for is `Valid`. The records are as they were. -/
theorem validator_sound {h : Heap} {fl : Nat} {fas : List Nat} {fs : List RawFunc} {entry : Int}
    (P : ProgIs h fl fas fs) (hp : Plain fs) {n : Nat} {v : Val} {h' : Heap}
    (run : callN program n "ccam_validate_multi_function" [.ref fl, .int entry] h = .ok (v, h')) :
    ProgIs h' fl fas fs ∧ ∃ a ok e, v = .ref a ∧ h'[a]? = some (verdictObj ok e) ∧
      (ok = true → Valid (decode fs entry)) := by
  obtain ⟨a, ok, e, h1, G, h2, h3⟩ := multi_ok (entry := entry) P n _ run
  exact ⟨P.grow G, a, ok, e, h1, h2, fun h => decode_valid hp (h3 h)⟩

end CapstanVerification.Source
