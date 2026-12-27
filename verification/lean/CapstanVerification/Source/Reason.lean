import CapstanVerification.Source.Check

/-!
The validator accepts a trap reason only if it has the form `[a-z][a-z0-9_]{0,63}`.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- The string holds one character, from `a` to `z`. -/
def Letter (s : String) : Prop := ∃ c : Char, s = ⟨[c]⟩ ∧ ('a' ≤ c ∧ c ≤ 'z')

def Digit (s : String) : Prop := ∃ c : Char, s = ⟨[c]⟩ ∧ ('0' ≤ c ∧ c ≤ '9')

theorem letter_of {k : Int} (h1 : 97 ≤ k) (h2 : k ≤ 122) : Letter ⟨[Char.ofNat k.toNat]⟩ := by
  have H : ∀ j : Fin 26, 'a' ≤ Char.ofNat (97 + j) ∧ Char.ofNat (97 + j) ≤ 'z' := by decide
  have := H ⟨(k - 97).toNat, by omega⟩
  simp only [show 97 + (k - 97).toNat = k.toNat by omega] at this
  exact ⟨_, rfl, this⟩

theorem digit_of {k : Int} (h1 : 48 ≤ k) (h2 : k ≤ 57) : Digit ⟨[Char.ofNat k.toNat]⟩ := by
  have H : ∀ j : Fin 10, '0' ≤ Char.ofNat (48 + j) ∧ Char.ofNat (48 + j) ≤ '9' := by decide
  have := H ⟨(k - 48).toNat, by omega⟩
  simp only [show 48 + (k - 48).toNat = k.toNat by omega] at this
  exact ⟨_, rfl, this⟩

theorem char_str_run (c : Int) (h : Heap) : prim .charStr [.int c] h =
    if 0 ≤ c ∧ c ≤ 255 then .ok (.str ⟨[Char.ofNat c.toNat]⟩, h) else .error .badByte := rfl

theorem slice_run (s : String) (a b : Int) (h : Heap) : prim .slice [.str s, .int a, .int b] h =
    if 0 ≤ a ∧ a ≤ b ∧ b ≤ s.length then
      .ok (.str ⟨(s.toList.drop a.toNat).take (b.toNat - a.toNat)⟩, h) else .error .bounds := rfl

/-- What the validator has seen of a reason after `i` characters. -/
structure Seen (s : String) (i : Int) : Prop where
  first : ∃ c cs, s.toList = c :: cs ∧ 'a' ≤ c ∧ c ≤ 'z'
  others : ∀ (k : Nat) c, 1 ≤ k → (k : Int) < i → s.toList[k]? = some c →
    ('a' ≤ c ∧ c ≤ 'z') ∨ ('0' ≤ c ∧ c ≤ '9') ∨ c = '_'
  pos : 1 ≤ i

theorem reason_of_seen {s : String} {i : Int} (hn : s.length ≤ 64) (H : Seen s i) (hi : s.length ≤ i) :
    reasonOk s = true := by
  obtain ⟨c, cs, e, hc⟩ := H.first
  have hl : s.length = cs.length + 1 := by rw [String.length, show s.data = c :: cs from e]; rfl
  unfold reasonOk
  rw [e]
  simp only [Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true, Bool.or_eq_true, beq_iff_eq]
  refine ⟨⟨hc, by omega⟩, fun d hd => ?_⟩
  obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hd
  have hk' := (List.getElem?_eq_some_iff.1 hk).1
  have := H.others (k + 1) d (by omega) (by omega) (by rw [e]; simpa using hk)
  simpa [or_assoc] using this

theorem slice_one {s : String} {i : Int} (h0 : 0 ≤ i) (h1 : i < s.length) :
    ∃ c, s.toList[i.toNat]? = some c ∧
      (⟨(s.toList.drop i.toNat).take ((i + 1).toNat - i.toNat)⟩ : String) = ⟨[c]⟩ := by
  have hi : i.toNat < s.toList.length := by simp only [String.length] at h1; show _ < s.data.length; omega
  refine ⟨s.toList[i.toNat], by simp [hi], ?_⟩
  rw [show (i + 1).toNat - i.toNat = 1 by omega, List.drop_eq_getElem_cons hi]; rfl

/-- A loop that looks for the character `ch` among those from `lo` to `hi`. -/
theorem search_ok {glob call fuel} {v flag : String} {hi : Int} (rest : Bool → Env) (ch : String)
    {L : Nat} (hl : ∀ b, (rest b).length = L)
    (hv : ∀ b, get (rest b) v = some (.str ch)) (hs : ∀ b, set (rest b) flag (.bool true) = some (rest true))
    (n1 : ¬"code" = v) (n2 : ¬"code" = flag) {lo : Int} {b0 : Bool} {h : Heap}
    {Q : Flow × Env × Heap → Prop} {env : Env} (he : env = ("code", .int lo) :: rest b0)
    (H : ∀ c b, (b = true → b0 = true ∨ ∃ k : Int, lo ≤ k ∧ k ≤ hi ∧ ch = ⟨[Char.ofNat k.toNat]⟩) →
      Q (.next, ("code", .int c) :: rest b, h)) (n : Nat) :
    Ok (loopN glob call fuel (.bin .le (.var "code") (.int hi))
      [.ite (.bin .eq (.var v) (.prim .charStr [.var "code"])) [.assign (.var flag) (.bool true)] []]
      [.update (.var "code") .add (.int 1)] n env h) Q := by
  refine ok_loop (fun e h' => h' = h ∧ ∃ (c : Int) (b : Bool), e = ("code", .int c) :: rest b ∧ lo ≤ c ∧
    (b = true → b0 = true ∨ ∃ k : Int, lo ≤ k ∧ k ≤ hi ∧ ch = ⟨[Char.ofNat k.toNat]⟩)) ?_ _ _ _
    ⟨rfl, _, _, he, by omega, fun h => .inl h⟩
  rintro _ _ ⟨rfl, c, b, rfl, hc, hb⟩
  run_ok [Val.bool.injEq, decide_eq_false_iff_not]
  refine ⟨fun _ => H c b hb, fun hc2 => ?_⟩
  run_ok [char_str_run, hv, hs, n1, n2, hl]
  intro _
  refine ⟨fun e => ?_, fun _ => ?_⟩
  · exact fun _ => ⟨_, _, rfl, by omega, fun _ => .inr ⟨c, hc, hc2, e⟩⟩
  · exact fun _ => ⟨_, _, rfl, by omega, hb⟩

theorem reason_ok (s : String) (h : Heap) (n : Nat) :
    Ok (callN program n "ccam_valid_trap_reason" [.str s] h) fun x =>
      x.2 = h ∧ ∃ b, x.1 = .bool b ∧ (b = true → reasonOk s = true) := by
  refine ok_call (g := ccam_valid_trap_reason) rfl rfl (fun n => ?_) n
  simp only [ccam_valid_trap_reason]
  by_cases h0 : (s.length : Int) = 0
  · run_ok [h0, decide_true]
    exact ⟨_, rfl, nofun⟩
  by_cases h64 : 64 < (s.length : Int)
  · run_ok [h0, h64, decide_true, decide_false]
    exact ⟨_, rfl, nofun⟩
  run_ok [h0, h64, decide_false, slice_run]
  intro hs
  obtain ⟨c0, hc0, e0⟩ := slice_one (s := s) (i := 0) (by omega) (by omega)
  simp only [Int.reduceAdd] at e0
  rw [e0]
  refine search_ok (L := 4) (fun b => [("first", .str ⟨[c0]⟩),
    ("first_ok", .bool b), ("n", .int s.length), ("reason", .str s)]) ⟨[c0]⟩ (fun _ => rfl) (fun _ => rfl) (fun _ => rfl)
    (by decide) (by decide) rfl (fun _ b hb => ?_) _
  cases b with
  | false => run_ok []; exact ⟨_, rfl, nofun⟩
  | true =>
  run_ok []
  have hL : 'a' ≤ c0 ∧ c0 ≤ 'z' := by
    obtain h | ⟨k, h1, h2, e⟩ := hb rfl
    · cases h
    · obtain ⟨c, e', hc⟩ := letter_of h1 h2
      obtain rfl : c0 = c := by simpa using e.trans e'
      exact hc
  have hS : Seen s 1 := ⟨by
    cases e : s.toList with
    | nil => rw [e] at hc0; simp at hc0
    | cons c cs => rw [e] at hc0; obtain rfl : c = c0 := by simpa using hc0
                   exact ⟨_, _, rfl, hL⟩, fun k c h1 h2 => by omega, by omega⟩
  refine ok_loop (fun e h' => h' = h ∧ ∃ (i : Int), e = [("i", .int i), ("first", .str ⟨[c0]⟩),
    ("first_ok", .bool true), ("n", .int s.length), ("reason", .str s)] ∧ Seen s i)
    ?_ _ _ _ ⟨rfl, _, rfl, hS⟩
  rintro _ _ ⟨rfl, i, rfl, hS⟩
  run_ok [Val.bool.injEq, decide_eq_false_iff_not]
  refine ⟨fun hi => ⟨_, rfl, fun _ => reason_of_seen (by omega) hS (by omega)⟩, fun hi => ?_⟩
  run_ok [slice_run]
  intro _ _
  have hp := hS.pos
  obtain ⟨c, hc, e⟩ := slice_one (s := s) (i := i) (by omega) hi
  rw [e]
  refine search_ok (L := 7) (fun b => [("allowed", .bool b), ("ch", .str ⟨[c]⟩), ("i", .int i), ("first", .str ⟨[c0]⟩),
    ("first_ok", .bool true), ("n", .int s.length), ("reason", .str s)]) ⟨[c]⟩ (fun _ => rfl) (fun _ => rfl) (fun _ => rfl)
    (by decide) (by decide) rfl (fun _ b1 hb1 => ?_) _
  run_ok []
  refine search_ok (L := 7) (fun b => [("allowed", .bool b), ("ch", .str ⟨[c]⟩), ("i", .int i), ("first", .str ⟨[c0]⟩),
    ("first_ok", .bool true), ("n", .int s.length), ("reason", .str s)]) ⟨[c]⟩ (fun _ => rfl) (fun _ => rfl) (fun _ => rfl)
    (by decide) (by decide) rfl (fun _ b2 hb2 => ?_) _
  have next : (('a' ≤ c ∧ c ≤ 'z') ∨ ('0' ≤ c ∧ c ≤ '9') ∨ c = '_') → Seen s (i + 1) := fun H =>
    ⟨hS.first, fun k d h1 h2 hd => by
      by_cases hk : (k : Int) < i
      · exact hS.others k d h1 hk hd
      · obtain rfl : k = i.toNat := by omega
        obtain rfl : c = d := by rw [hc] at hd; exact Option.some.inj hd
        exact H, by omega⟩
  have key : b2 = true → (('a' ≤ c ∧ c ≤ 'z') ∨ ('0' ≤ c ∧ c ≤ '9') ∨ c = '_') := fun h => by
    obtain h | ⟨k, h1, h2, e⟩ := hb2 h
    · obtain h | ⟨k, h1, h2, e⟩ := hb1 h
      · cases h
      · obtain ⟨d, e', hd⟩ := letter_of h1 h2
        obtain rfl : c = d := by simpa using e.trans e'
        exact .inl hd
    · obtain ⟨d, e', hd⟩ := digit_of h1 h2
      obtain rfl : c = d := by simpa using e.trans e'
      exact .inr (.inl hd)
  run_ok []
  refine ⟨fun h => ?_, fun _ => ?_⟩
  · have hc : c = '_' := by
      have : [c] = ['_'] := congrArg String.data h
      exact List.head_eq_of_cons_eq this
    exact fun _ => ⟨_, rfl, next (.inr (.inr hc))⟩
  · cases b2 with
    | false => run_ok []; exact ⟨_, rfl, nofun⟩
    | true => run_ok []; exact fun _ => ⟨_, rfl, next (key rfl)⟩

end CapstanVerification.Source
