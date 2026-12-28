import CapstanVerification.Source.Reason

/-!
An instruction as the validator meets it, before anything is known about it, and the functions that
copy instructions and make registers.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- The fields of a `CCAMInstruction` that no check has looked at. -/
structure RawInstr where
  op : Int
  dst : Int
  lhs : Int
  rhs : Int
  src : Int
  target : Int
  ifTrue : Int
  ifFalse : Int
  value : Int
  bool : Bool
  reason : String
  bytes : List Int

/-- The object at `a` is the instruction `r`. -/
structure InstrIs (h : Heap) (a : Nat) (r : RawInstr) : Prop where
  op : fieldOf h[a]? "op" = .ok (.int r.op)
  dst : fieldOf h[a]? "dst" = .ok (.int r.dst)
  lhs : fieldOf h[a]? "lhs" = .ok (.int r.lhs)
  rhs : fieldOf h[a]? "rhs" = .ok (.int r.rhs)
  src : fieldOf h[a]? "src" = .ok (.int r.src)
  target : fieldOf h[a]? "target" = .ok (.int r.target)
  ifTrue : fieldOf h[a]? "if_true" = .ok (.int r.ifTrue)
  ifFalse : fieldOf h[a]? "if_false" = .ok (.int r.ifFalse)
  value : fieldOf h[a]? "int_value" = .ok (.int r.value)
  bool : fieldOf h[a]? "bool_value" = .ok (.bool r.bool)
  reason : fieldOf h[a]? "reason" = .ok (.str r.reason)
  bytes : ∃ b, fieldOf h[a]? "byte_data" = .ok (.ref b) ∧ listOf h[b]? = .ok (r.bytes.map .int)

theorem InstrIs.grow {h h' a r} (G : Grows h h') (H : InstrIs h a r) : InstrIs h' a r where
  op := G.field H.op
  dst := G.field H.dst
  lhs := G.field H.lhs
  rhs := G.field H.rhs
  src := G.field H.src
  target := G.field H.target
  ifTrue := G.field H.ifTrue
  ifFalse := G.field H.ifFalse
  value := G.field H.value
  bool := G.field H.bool
  reason := G.field H.reason
  bytes := by obtain ⟨b, h1, h2⟩ := H.bytes; exact ⟨b, G.field h1, G.list h2⟩

/-- The list at `p` holds the instructions `rs`, which are the objects `as`. -/
structure RawCode (h : Heap) (p : Nat) (as : List Nat) (rs : List RawInstr) : Prop where
  list : listOf h[p]? = .ok (as.map .ref)
  length : as.length = rs.length
  holds : ∀ (k a : Nat) r, as[k]? = some a → rs[k]? = some r → InstrIs h a r

theorem RawCode.grow {h h' p as rs} (G : Grows h h') (H : RawCode h p as rs) : RawCode h' p as rs :=
  ⟨G.list H.list, H.length, fun k a r h1 h2 => (H.holds k a r h1 h2).grow G⟩

/-- The instruction at an index that the evaluator can read. -/
theorem RawCode.at {h p as rs} (H : RawCode h p as rs) {i : Int} (hi : 0 ≤ i ∧ i < as.length) :
    ∃ r, rs[i.toNat]? = some r ∧ InstrIs h (as.getD i.toNat 0) r := by
  have h1 : i.toNat < as.length := by omega
  have h2 : i.toNat < rs.length := H.length ▸ h1
  exact ⟨rs[i.toNat], by simp [h2], H.holds i.toNat _ _ (by simp [h1]) (by simp [h2])⟩

/-! ### Copying a list -/

theorem index_vals {h : Heap} {a : Nat} {xs : List Val} (hl : listOf h[a]? = .ok xs) (i : Int) :
    getIndex h (.ref a) (.int i) =
      if 0 ≤ i ∧ i < xs.length then .ok (xs.getD i.toNat .unit) else .error .bounds :=
  index_map id .unit (by simpa using hl) i

/-- The loop that pushes every element of the list `E` to the empty list `to`. -/
theorem copy_ok {glob call fuel} {E : Expr} {to : String} {rest : Env} {h : Heap} {a d : Nat}
    {xs : List Val} {env : Env} {Q : Flow × Env × Heap → Prop} (he : env = ("i", .int 0) :: rest)
    (hE : ∀ (i : Int) o, evalE glob call (("i", .int i) :: rest) E (h.set d o) = .ok (.ref a, h.set d o))
    (ha : listOf h[a]? = .ok xs) (hd : listOf h[d]? = .ok []) (had : d ≠ a)
    (ht : get rest to = some (.ref d)) (n1 : ¬"i" = to)
    (H : ∀ i : Int, Q (.next, ("i", .int i) :: rest, h.set d (.list xs))) (n : Nat) :
    Ok (loopN glob call fuel (.bin .lt (.var "i") (.len E))
      [.expr (.push (.var to) (.index E (.var "i")))] [.update (.var "i") .add (.int 1)] n env h) Q := by
  have hh := listOf_ok hd
  refine ok_loop (fun e h' => ∃ i : Nat, e = ("i", .int i) :: rest ∧ i ≤ xs.length ∧
    h' = h.set d (.list (xs.take i))) ?_ _ _ _ ⟨0, he, by omega, by simpa using (set_same hh).symm⟩
  rintro _ _ ⟨i, rfl, hi, rfl⟩
  have ha' : listOf (h.set d (.list (xs.take i)))[a]? = .ok xs := by
    rw [holds_set_ne (listOf_ok ha) had]; rfl
  run_ok [Val.bool.injEq, decide_eq_false_iff_not, hE, ha']
  refine ⟨fun h1 => ?_, fun h1 => ?_⟩
  · have := H i
    rwa [show xs.take i = xs from List.take_of_length_le (by omega)]
  · have h2 : i < xs.length := by omega
    run_ok [ht, n1, index_vals ha', holds_set hh]
    intro _ _
    refine ⟨i + 1, by simp, by omega, ?_⟩
    have : xs[i]? = some xs[i] := List.getElem?_eq_getElem h2
    rw [Int.toNat_ofNat, List.take_succ, List.getD_eq_getElem?_getD, this]; rfl

/-- A copy of a list in a list of its own. -/
theorem copy_bytes_ok {h : Heap} {a : Nat} {xs : List Val} (ha : listOf h[a]? = .ok xs) (n : Nat) :
    Ok (callN program n "ccam_copy_byte_data" [.ref a] h) fun x =>
      x = (.ref h.length, h ++ [.list xs]) := by
  refine ok_call (g := ccam_copy_byte_data) rfl rfl (fun n => ?_) n
  simp only [ccam_copy_byte_data]
  run_ok []
  have hl := lt_of_holds (listOf_ok ha)
  refine copy_ok (rest := [("copied", .ref h.length), ("source", .ref a)]) (a := a) (d := h.length) (xs := xs) rfl
    (fun i o => by run_source []) (by rw [holds_append (listOf_ok ha)]; rfl) (by simp only [holds_new]; rfl)
    (by omega) rfl (by decide) (fun i => ?_) _
  run_ok []
  simp

/-- The copy of an instruction: a new object with the same fields and bytes of its own. -/
def instrObj (r : RawInstr) (b : Nat) : Obj := .struct "CCAMInstruction"
  [("op", .int r.op), ("dst", .int r.dst), ("lhs", .int r.lhs), ("rhs", .int r.rhs),
   ("src", .int r.src), ("target", .int r.target), ("if_true", .int r.ifTrue),
   ("if_false", .int r.ifFalse), ("int_value", .int r.value), ("bool_value", .bool r.bool),
   ("reason", .str r.reason), ("byte_data", .ref b)]

theorem instrObj_is {h : Heap} {a b : Nat} {r : RawInstr} (ha : h[a]? = some (instrObj r b))
    (hb : h[b]? = some (.list (r.bytes.map .int))) : InstrIs h a r := by
  constructor
  case bytes => exact ⟨b, by rw [ha]; rfl, by rw [hb]; rfl⟩
  all_goals rw [ha]; rfl

theorem copy_instruction_ok {h : Heap} {a : Nat} {r : RawInstr} (H : InstrIs h a r) (n : Nat) :
    Ok (callN program n "ccam_copy_instruction" [.ref a] h) fun x =>
      x = (.ref (h.length + 1), h ++ [.list (r.bytes.map .int), instrObj r h.length]) := by
  refine ok_call (g := ccam_copy_instruction) rfl rfl (fun n => ?_) n
  simp only [ccam_copy_instruction]
  obtain ⟨b, h1, h2⟩ := H.bytes
  run_ok [H.op, H.dst, H.lhs, H.rhs, H.src, H.target, H.ifTrue, H.ifFalse, H.value, H.bool, H.reason, h1, ok_seq]
  refine (copy_bytes_ok h2 n).mono ?_
  rintro _ rfl
  run_ok []
  simp [instrObj]

/-! ### Registers -/

/-- If the evaluator makes registers for the types `ts`, every type is one of the two. -/
theorem registers_ok {ts : List Int} {tl : Nat} {h : Heap} (ht : listOf h[tl]? = .ok (ts.map .int)) (n : Nat) :
    Ok (callN program n "ccam_registers_create" [.ref tl] h) fun x => ∃ a b l e, x.1 = .ref a ∧ Grows h x.2 ∧
      x.2[a]? = some (.struct "CCAMRegisterFileResult" [("ok", .bool b), ("registers", .ref l), ("error", .str e)]) ∧
      (b = true → ∀ t ∈ ts, t = 1 ∨ t = 2) := by
  refine ok_call (g := ccam_registers_create) rfl rfl (fun n => ?_) n
  simp only [ccam_registers_create]
  run_ok []
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · simp only [loopN, iter, ok_error]
  refine ok_loop (fun e h' => h' = h ∧ ∃ i : Nat, e = [("i", .int i), ("types", .ref tl)] ∧
    ∀ (k : Nat) t, k < i → ts[k]? = some t → t = 1 ∨ t = 2) ?_ _ _ _ ⟨rfl, 0, rfl, by omega⟩
  rintro _ h ⟨rfl, i, rfl, hi⟩
  run_ok [Val.bool.injEq, decide_eq_false_iff_not, ht, List.length_map]
  refine ⟨fun h1 => ?_, fun h1 => ?_⟩
  · have hall : ∀ t ∈ ts, t = 1 ∨ t = 2 := fun t hm => by
      obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 hm
      have := (List.getElem?_eq_some_iff.1 hk).1
      exact hi k t (by omega) hk
    refine ok_loop (fun e h' => Grows h h' ∧ (∃ l, h'[h.length]? = some (.list l)) ∧ ∃ i : Nat,
      e = [("i", .int i), ("registers", .ref h.length), ("types", .ref tl)]) ?_ _ _ _
      ⟨grows_append _ _, ⟨_, holds_new _ _ _⟩, 0, rfl⟩
    rintro _ h' ⟨G, ⟨l, hl⟩, i, rfl⟩
    have ht' := G.list ht
    run_ok [Val.bool.injEq, decide_eq_false_iff_not, ht', List.length_map]
    refine ⟨fun h1 => ?_, fun h1 => ?_⟩
    · exact ⟨_, _, _, _, rfl, G.put _, holds_new _ _ _, fun _ => hall⟩
    · run_ok [index_map .int 0 ht', holds_append hl]
      intro _ _
      exact ⟨(G.put _).set (Nat.le_refl _) _, ⟨_, holds_set (holds_append hl _) _⟩, i + 1, by simp⟩
  · run_ok [index_map .int 0 ht, g_type_int hn, g_type_bool hn]
    intro h2
    have h3 : i < ts.length := by omega
    have next : (ts.getD i 0 = 1 ∨ ts.getD i 0 = 2) → ∀ (k : Nat) t, k < i + 1 → ts[k]? = some t → t = 1 ∨ t = 2 :=
      fun H k t hk ht => by
        by_cases hk : k < i
        · exact hi k t hk ht
        · obtain rfl : k = i := by omega
          rwa [List.getD_eq_getElem?_getD, ht] at H
    refine ⟨fun h4 => ⟨fun h5 => ?_, fun h5 _ => ?_⟩, fun h4 _ => ?_⟩
    · exact ⟨_, _, _, _, rfl, (grows_append _ _).trans (grows_append _ _), holds_new _ _ _, nofun⟩
    · exact ⟨i + 1, by simp, next (.inr (Decidable.not_not.1 h5))⟩
    · exact ⟨i + 1, by simp, next (.inl (Decidable.not_not.1 h4))⟩

end CapstanVerification.Source
