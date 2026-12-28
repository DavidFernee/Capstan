import CapstanVerification.Source.Always
import CapstanVerification.Source.Reason
import CapstanVerification.Source.Copy
import CapstanVerification.Source.Flow

/-!
The validator's small functions always return: the copies, the registers and the check of a trap reason.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

macro "in64" : tactic => `(tactic| ((try unfold intMin at *); (try unfold intMax at *); omega))

theorem copy_bytes_tot {h : Heap} {a : Nat} {xs : List Val} (ha : listOf h[a]? = .ok xs) (hs : xs.length < 9223372036854775807)
    (n : Nat) (hn : xs.length + 1 < n) :
    Tot (callN program n "ccam_copy_byte_data" [.ref a] h) fun x => x = (.ref h.length, h ++ [.list xs]) := by
  refine tot_call (g := ccam_copy_byte_data) rfl rfl (xs.length + 1) (fun n hn => ?_) n hn
  simp only [ccam_copy_byte_data]
  run_tot []
  have hl := lt_of_holds (listOf_ok ha)
  refine tot_loop (fun k e h' => ∃ i : Nat, e = [("i", .int i), ("copied", .ref h.length), ("source", .ref a)] ∧ i ≤ xs.length ∧
    k = xs.length - i ∧ h' = h ++ [.list (xs.take i)]) ?_ _ xs.length _ _ (by omega) ⟨0, rfl, by omega, by omega, by simp⟩
  rintro k _ _ ⟨i, rfl, hi, rfl, rfl⟩
  have ha' : listOf (h ++ [Obj.list (xs.take i)])[a]? = .ok xs := by rw [holds_append (listOf_ok ha)]; rfl
  run_tot [ha']
  refine ⟨fun h1 => ?_, fun h1 => ?_⟩
  · rw [show xs.take i = xs from List.take_of_length_le (by omega)]
  · have h2 : i < xs.length := by omega
    have hd := holds_new h (Obj.list (xs.take i)) []
    run_tot [index_vals ha', hd]
    refine ⟨fun _ => ⟨by in64, _, ?_, i + 1, by simp, by omega, rfl, ?_⟩, by omega⟩
    · omega
    · have : xs[i]? = some xs[i] := List.getElem?_eq_getElem h2
      rw [Int.toNat_ofNat, List.take_succ, List.getD_eq_getElem?_getD, this]; simp

theorem copy_instruction_tot {h : Heap} {a : Nat} {r : RawInstr} (H : InstrIs h a r)
    (hs : r.bytes.length < 9223372036854775807) (n : Nat) (hn : r.bytes.length + 2 < n) :
    ∃ x, callN program n "ccam_copy_instruction" [.ref a] h = .ok x := by
  refine returns_of fun Q hQ => ?_
  refine tot_call (g := ccam_copy_instruction) rfl rfl (r.bytes.length + 2) (fun n hn => ?_) n hn
  simp only [ccam_copy_instruction]
  obtain ⟨b, h1, h2⟩ := H.bytes
  run_tot [H.op, H.dst, H.lhs, H.rhs, H.src, H.target, H.ifTrue, H.ifFalse, H.value, H.bool, H.reason, h1, tot_seq]
  refine (copy_bytes_tot h2 (by simpa using hs) n (by simp; omega)).mono ?_
  rintro _ rfl
  run_tot []
  exact hQ _

theorem registers_tot {ts : List Int} {tl : Nat} {h : Heap} (ht : listOf h[tl]? = .ok (ts.map .int))
    (hs : ts.length ≤ 4096) (n : Nat) (hn : 4098 < n) :
    ∃ x, callN program n "ccam_registers_create" [.ref tl] h = .ok x := by
  refine returns_of fun Q hQ => ?_
  refine tot_call (g := ccam_registers_create) rfl rfl 4098 (fun n hn => ?_) n hn
  have hn0 : 0 < n := by omega
  simp only [ccam_registers_create]
  run_tot []
  refine tot_loop (fun k e h' => h' = h ∧ ∃ i : Nat, e = [("i", .int i), ("types", .ref tl)] ∧ i ≤ ts.length ∧ k = ts.length - i)
    ?_ _ ts.length _ _ (by omega) ⟨rfl, 0, rfl, by omega, by omega⟩
  rintro k _ h ⟨rfl, i, rfl, hi, rfl⟩
  run_tot [ht, List.length_map]
  refine ⟨fun h1 => ?_, fun h1 => ?_⟩
  · refine tot_loop (fun k e h' => Grows h h' ∧ (∃ l, h'[h.length]? = some (.list l)) ∧ ∃ i : Nat,
      e = [("i", .int i), ("registers", .ref h.length), ("types", .ref tl)] ∧ i ≤ ts.length ∧ k = ts.length - i) ?_ _ ts.length _ _
      (by omega) ⟨grows_append _ _, ⟨_, holds_new _ _ _⟩, 0, rfl, by omega, by omega⟩
    rintro k _ h' ⟨G, ⟨l, hl⟩, i, rfl, hi, rfl⟩
    have ht' := G.list ht
    run_tot [ht', List.length_map]
    refine ⟨fun _ => hQ _, fun h1 => ?_⟩
    run_tot [index_map .int 0 ht', holds_append hl]
    exact ⟨fun _ => ⟨by in64, _, by omega, (G.put _).set (Nat.le_refl _) _, ⟨_, holds_set (holds_append hl _) _⟩, i + 1, by simp, by omega, rfl⟩, by omega⟩
  · run_tot [index_map .int 0 ht, g_type_int hn0, g_type_bool hn0]
    have next : (intMin ≤ (i : Int) + 1 ∧ (i : Int) + 1 ≤ intMax) ∧ ∃ k', k' < ts.length - i ∧ ∃ i_1 : Nat,
        [("i", Val.int ((i : Int) + 1)), ("types", .ref tl)] = [("i", .int i_1), ("types", .ref tl)] ∧
          i_1 ≤ ts.length ∧ k' = ts.length - i_1 := ⟨by in64, _, by omega, i + 1, by simp, by omega, rfl⟩
    exact ⟨fun _ => ⟨fun _ => ⟨fun _ => hQ _, fun _ => next⟩, fun _ => next⟩, by omega⟩

/-- The loop that looks for a character ends. -/
theorem search_tot {glob call fuel} {v flag : String} {hi : Int} (rest : Bool → Env) (ch : String)
    {L : Nat} (hl : ∀ b, (rest b).length = L)
    (hv : ∀ b, get (rest b) v = some (.str ch)) (hs : ∀ b, set (rest b) flag (.bool true) = some (rest true))
    (n1 : ¬"code" = v) (n2 : ¬"code" = flag) {lo : Int} (h0 : 0 ≤ lo) (h1 : hi ≤ 255) {b0 : Bool} {h : Heap}
    {Q : Flow × Env × Heap → Prop} {env : Env} (he : env = ("code", .int lo) :: rest b0)
    (H : ∀ c b, Q (.next, ("code", .int c) :: rest b, h)) (n : Nat) (hn : 257 < n) :
    Tot (loopN glob call fuel (.bin .le (.var "code") (.int hi))
      [.ite (.bin .eq (.var v) (.prim .charStr [.var "code"])) [.assign (.var flag) (.bool true)] []]
      [.update (.var "code") .add (.int 1)] n env h) Q := by
  refine tot_loop (fun k e h' => h' = h ∧ ∃ (c : Int) (b : Bool), e = ("code", .int c) :: rest b ∧ lo ≤ c ∧
    k = (256 - c).toNat) ?_ _ (256 - lo).toNat _ _ (by omega) ⟨rfl, _, _, he, by omega, rfl⟩
  rintro k _ _ ⟨rfl, c, b, rfl, hc, rfl⟩
  run_tot []
  refine ⟨fun _ => H c b, fun hc2 => ?_⟩
  run_tot [char_str_run, hv, hs, n1, n2, hl]
  exact ⟨fun _ => ⟨fun _ => ⟨by in64, _, by omega, _, _, rfl, by omega, rfl⟩,
    fun _ => ⟨by in64, _, by omega, _, _, rfl, by omega, rfl⟩⟩, by omega⟩

theorem reason_tot (s : String) (h : Heap) (n : Nat) (hn : 300 < n) :
    ∃ x, callN program n "ccam_valid_trap_reason" [.str s] h = .ok x := by
  refine returns_of fun Q hQ => ?_
  refine tot_call (g := ccam_valid_trap_reason) rfl rfl 300 (fun n hn => ?_) n hn
  simp only [ccam_valid_trap_reason]
  by_cases h0 : (s.length : Int) = 0
  · run_tot [h0, decide_true]
    exact hQ _
  by_cases h64 : 64 < (s.length : Int)
  · run_tot [h0, h64, decide_true, decide_false]
    exact hQ _
  run_tot [h0, h64, decide_false, slice_run]
  refine ⟨fun _ => ?_, by omega⟩
  generalize (⟨(s.toList.drop (0 : Int).toNat).take _⟩ : String) = c0
  refine search_tot (L := 4) (fun b => [("first", .str c0),
    ("first_ok", .bool b), ("n", .int s.length), ("reason", .str s)]) c0 (fun _ => rfl) (fun _ => rfl) (fun _ => rfl)
    (by decide) (by decide) (by omega) (by omega) rfl (fun _ b => ?_) _ (by omega)
  cases b with
  | false => run_tot []; exact hQ _
  | true =>
  run_tot []
  refine tot_loop (fun k e h' => h' = h ∧ ∃ (i : Int), e = [("i", .int i), ("first", .str c0),
    ("first_ok", .bool true), ("n", .int s.length), ("reason", .str s)] ∧ 1 ≤ i ∧ k = (65 - i).toNat)
    ?_ _ 64 _ _ (by omega) ⟨rfl, _, rfl, by omega, rfl⟩
  rintro k _ _ ⟨rfl, i, rfl, hp, rfl⟩
  run_tot []
  refine ⟨fun hi => hQ _, fun hi => ?_⟩
  run_tot [slice_run]
  refine ⟨by in64, fun _ => ?_, by omega⟩
  generalize (⟨(s.toList.drop i.toNat).take _⟩ : String) = c
  refine search_tot (L := 7) (fun b => [("allowed", .bool b), ("ch", .str c), ("i", .int i), ("first", .str c0),
    ("first_ok", .bool true), ("n", .int s.length), ("reason", .str s)]) c (fun _ => rfl) (fun _ => rfl) (fun _ => rfl)
    (by decide) (by decide) (by omega) (by omega) rfl (fun _ b1 => ?_) _ (by omega)
  run_tot []
  refine search_tot (L := 7) (fun b => [("allowed", .bool b), ("ch", .str c), ("i", .int i), ("first", .str c0),
    ("first_ok", .bool true), ("n", .int s.length), ("reason", .str s)]) c (fun _ => rfl) (fun _ => rfl) (fun _ => rfl)
    (by decide) (by decide) (by omega) (by omega) rfl (fun _ b2 => ?_) _ (by omega)
  have next : (intMin ≤ i + 1 ∧ i + 1 ≤ intMax) ∧ ∃ k', k' < (65 - i).toNat ∧ ∃ i_1,
      [("i", Val.int (i + 1)), ("first", .str c0), ("first_ok", .bool true), ("n", .int s.length), ("reason", .str s)] =
      [("i", Val.int i_1), ("first", .str c0), ("first_ok", .bool true), ("n", .int s.length), ("reason", .str s)] ∧
      1 ≤ i_1 ∧ k' = (65 - i_1).toNat := ⟨by in64, _, by omega, i + 1, rfl, by omega, rfl⟩
  run_tot []
  refine ⟨fun h => next, fun _ => ?_⟩
  cases b2 with
  | false => run_tot []; exact hQ _
  | true => run_tot []; exact next

end CapstanVerification.Source
