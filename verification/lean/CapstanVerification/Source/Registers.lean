import CapstanVerification.Source.Arith

/-!
The evaluator's register file refines the model's (requirement R03.07).

In the evaluator a register file is a list of `CCAMRegister` objects, each with its declared type, a
flag that says whether it was written, and one field for each type of value.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

def tyCode : Ty → Int
  | .int => 1
  | .bool => 2

/-- A register of declared type `t` that holds `v`, or was never written. -/
def regObj (t : Ty) (v : Option CapstanVerification.Val) : Obj :=
  .struct "CCAMRegister"
    [("declared_type", .int (tyCode t)), ("initialized", .bool v.isSome),
     ("int_value", .int (match v with | some (.int x) => x | _ => 0)),
     ("bool_value", .bool (match v with | some (.bool b) => b | _ => false))]

/-- The list at `r` is the register file `regs` of a function whose registers have types `ts`; the
registers are the objects `as`. -/
structure RegsAt (h : Heap) (r : Nat) (as : List Nat) (ts : List Ty) (regs : RegFile) : Prop where
  list : h[r]? = some (.list (as.map .ref))
  length : as.length = ts.length
  holds : ∀ i a t, as[i]? = some a → ts[i]? = some t → h[a]? = some (regObj t (regs i))
  typed : ∀ i t v, ts[i]? = some t → regs i = some v → ValOk v t
  distinct : as.Nodup

/-- The `CCAMRegisterResult` for reading an integer. -/
def readIntResult : Except TrapCode Int → Obj
  | .ok x => .struct "CCAMRegisterResult"
      [("ok", .bool true), ("int_value", .int x), ("bool_value", .bool false), ("trap", .str "")]
  | .error t => .struct "CCAMRegisterResult"
      [("ok", .bool false), ("int_value", .int 0), ("bool_value", .bool false), ("trap", .str (trapText t))]

/-- The `CCAMRegisterResult` for reading a Boolean. -/
def readBoolResult : Except TrapCode Bool → Obj
  | .ok b => .struct "CCAMRegisterResult"
      [("ok", .bool true), ("int_value", .int 0), ("bool_value", .bool b), ("trap", .str "")]
  | .error t => .struct "CCAMRegisterResult"
      [("ok", .bool false), ("int_value", .int 0), ("bool_value", .bool false), ("trap", .str (trapText t))]

theorem type_int (n : Nat) : globVal program (n + 1) "CCAM_TYPE_INT" = .ok (.int 1) := by
  simp [globVal, program, const, const_CCAM_TYPE_INT, orStuck, evalE, bind, Except.bind]

theorem type_bool (n : Nat) : globVal program (n + 1) "CCAM_TYPE_BOOL" = .ok (.int 2) := by
  simp [globVal, program, const, const_CCAM_TYPE_BOOL, orStuck, evalE, bind, Except.bind]

theorem register_error_run (s : String) (n : Nat) (h : Heap) :
    callN program (n + 1) "ccam_register_error" [.str s] h = .ok (.ref h.length,
      h ++ [.struct "CCAMRegisterResult" [("ok", .bool false), ("int_value", .int 0),
        ("bool_value", .bool false), ("trap", .str s)]]) := by
  rw [callN_eq program n "ccam_register_error" ccam_register_error _ _ rfl rfl]
  simp only [ccam_register_error]
  run_source []

theorem register_int_run (x : Int) (n : Nat) (h : Heap) :
    callN program (n + 1) "ccam_register_int" [.int x] h = .ok (.ref h.length,
      h ++ [readIntResult (.ok x)]) := by
  rw [callN_eq program n "ccam_register_int" ccam_register_int _ _ rfl rfl]
  simp only [ccam_register_int, readIntResult]
  run_source []

theorem register_bool_run (b : Bool) (n : Nat) (h : Heap) :
    callN program (n + 1) "ccam_register_bool" [.bool b] h = .ok (.ref h.length,
      h ++ [readBoolResult (.ok b)]) := by
  rw [callN_eq program n "ccam_register_bool" ccam_register_bool _ _ rfl rfl]
  simp only [ccam_register_bool, readBoolResult]
  run_source []

/-- An index in the file: the list and the register it names. -/
theorem RegsAt.at {h r as ts regs} (H : RegsAt h r as ts regs) {i : Nat} (hi : i < ts.length) :
    ∃ a t, as[i]? = some a ∧ ts[i]? = some t ∧ h[a]? = some (regObj t (regs i)) ∧
      getIndex h (.ref r) (.int i) = .ok (.ref a) := by
  have hi' : i < as.length := H.length ▸ hi
  refine ⟨as[i], ts[i], by simp [hi'], by simp [hi], H.holds i _ _ (by simp [hi']) (by simp [hi]), ?_⟩
  simp only [getIndex, getList_ref, H.list, listOf_list, ok_bind, position, List.length_map]
  rw [if_pos ⟨by omega, by omega⟩]
  simp [ok_bind, orStuck, hi', bind, Except.bind]

/-- What a register of each type can hold. -/
theorem RegsAt.cases_at {h r as ts regs} (H : RegsAt h r as ts regs) {i : Nat} {t : Ty}
    (ht : ts[i]? = some t) : regs i = none ∨ (t = .int ∧ ∃ x, InRange x ∧ regs i = some (.int x)) ∨
      (t = .bool ∧ ∃ b, regs i = some (.bool b)) := by
  cases hv : regs i with
  | none => exact .inl rfl
  | some v =>
    have := H.typed i t v ht hv
    cases v <;> cases t <;> simp_all [ValOk]

theorem read_int_run {h r as regs} (f : Compiler.Ccam.Func)
    (H : RegsAt h r as f.regTypes regs) (i n : Nat) :
    callN program (n + 2) "ccam_register_read_int" [.ref r, .int i] h = .ok (.ref h.length,
      h ++ [readIntResult (Compiler.Ccam.readInt f regs i)]) := by
  rw [callN_eq program (n + 1) "ccam_register_read_int" ccam_register_read_int _ _ rfl rfl]
  simp only [ccam_register_read_int]
  have h0 : ¬((i : Int) < 0) := by omega
  by_cases hi : i < f.regTypes.length
  · obtain ⟨a, t, ha, ht, hh, hg⟩ := H.at hi
    have h1 : ¬((as.length : Int) ≤ i) := by have := H.length; omega
    rcases H.cases_at ht with hv | ⟨rfl, x, -, hv⟩ | ⟨rfl, b, hv⟩ <;>
    · run_source [H.list, List.length_map, h0, h1, hg, hh, regObj, type_int, register_error_run,
        register_int_run, hv]
      simp [Compiler.Ccam.readInt, readReg, hi, hv, readIntResult, trapText, tyCode]
  · have h1 : ((as.length : Int) ≤ i) := by have := H.length; omega
    run_source [H.list, List.length_map, h0, h1, register_error_run]
    simp [Compiler.Ccam.readInt, readReg, hi, readIntResult, trapText]

theorem read_bool_run {h r as regs} (f : Compiler.Ccam.Func)
    (H : RegsAt h r as f.regTypes regs) (i n : Nat) :
    callN program (n + 2) "ccam_register_read_bool" [.ref r, .int i] h = .ok (.ref h.length,
      h ++ [readBoolResult (Compiler.Ccam.readBool f regs i)]) := by
  rw [callN_eq program (n + 1) "ccam_register_read_bool" ccam_register_read_bool _ _ rfl rfl]
  simp only [ccam_register_read_bool]
  have h0 : ¬((i : Int) < 0) := by omega
  by_cases hi : i < f.regTypes.length
  · obtain ⟨a, t, ha, ht, hh, hg⟩ := H.at hi
    have h1 : ¬((as.length : Int) ≤ i) := by have := H.length; omega
    rcases H.cases_at ht with hv | ⟨rfl, x, -, hv⟩ | ⟨rfl, b, hv⟩ <;>
    · run_source [H.list, List.length_map, h0, h1, hg, hh, regObj, type_bool, register_error_run,
        register_bool_run, hv]
      simp [Compiler.Ccam.readBool, readReg, hi, hv, readBoolResult, trapText, tyCode]
  · have h1 : ((as.length : Int) ≤ i) := by have := H.length; omega
    run_source [H.list, List.length_map, h0, h1, register_error_run]
    simp [Compiler.Ccam.readBool, readReg, hi, readBoolResult, trapText]

/-- What a write returns: no text, or the name of the trap. -/
def writeText : Except TrapCode RegFile → String
  | .ok _ => ""
  | .error t => trapText t

/-- The heap after a write: the one register object, or nothing, has changed. -/
def writeHeap (h : Heap) (as : List Nat) (f : Compiler.Ccam.Func) (regs : RegFile) (i : Nat)
    (v : CapstanVerification.Val) : Heap :=
  match writeReg f regs i v, as[i]?, f.regTypes[i]? with
  | .ok _, some a, some t => h.set a (regObj t (some v))
  | _, _, _ => h

theorem write_int_run {h r as regs} (f : Compiler.Ccam.Func) (H : RegsAt h r as f.regTypes regs)
    (i n : Nat) (x : Int) (hx : InRange x) :
    callN program (n + 2) "ccam_register_write_int" [.ref r, .int i, .int x] h =
      .ok (.str (writeText (writeReg f regs i (.int x))), writeHeap h as f regs i (.int x)) := by
  rw [callN_eq program (n + 1) "ccam_register_write_int" ccam_register_write_int _ _ rfl rfl]
  simp only [ccam_register_write_int]
  have h0 : ¬((i : Int) < 0) := by omega
  by_cases hi : i < f.regTypes.length
  · obtain ⟨a, t, ha, ht, hh, hg⟩ := H.at hi
    have h1 : ¬((as.length : Int) ≤ i) := by have := H.length; omega
    rcases H.cases_at ht with hv | ⟨rfl, y, -, hv⟩ | ⟨rfl, b, hv⟩
    · cases t <;>
      · simp only [hv, regObj] at hh
        run_source [H.list, List.length_map, h0, h1, hg, hh, holds_set hh, type_int, tyCode]
        simp [writeReg, writeText, writeHeap, ht, ha, regObj, trapText, tyCode, ValOk, hx]
    all_goals
      simp only [hv, regObj] at hh
      run_source [H.list, List.length_map, h0, h1, hg, hh, holds_set hh, type_int, tyCode]
      simp [writeReg, writeText, writeHeap, ht, ha, regObj, trapText, tyCode, ValOk, hx]
  · have h1 : ((as.length : Int) ≤ i) := by have := H.length; omega
    have ht : f.regTypes[i]? = none := by simp; omega
    run_source [H.list, List.length_map, h0, h1]
    simp [writeReg, writeText, writeHeap, ht, trapText]

theorem write_bool_run {h r as regs} (f : Compiler.Ccam.Func) (H : RegsAt h r as f.regTypes regs)
    (i n : Nat) (b : Bool) :
    callN program (n + 2) "ccam_register_write_bool" [.ref r, .int i, .bool b] h =
      .ok (.str (writeText (writeReg f regs i (.bool b))), writeHeap h as f regs i (.bool b)) := by
  rw [callN_eq program (n + 1) "ccam_register_write_bool" ccam_register_write_bool _ _ rfl rfl]
  simp only [ccam_register_write_bool]
  have h0 : ¬((i : Int) < 0) := by omega
  by_cases hi : i < f.regTypes.length
  · obtain ⟨a, t, ha, ht, hh, hg⟩ := H.at hi
    have h1 : ¬((as.length : Int) ≤ i) := by have := H.length; omega
    rcases H.cases_at ht with hv | ⟨rfl, y, -, hv⟩ | ⟨rfl, c, hv⟩
    · cases t <;>
      · simp only [hv, regObj] at hh
        run_source [H.list, List.length_map, h0, h1, hg, hh, holds_set hh, type_bool, tyCode]
        simp [writeReg, writeText, writeHeap, ht, ha, regObj, trapText, tyCode, ValOk]
    all_goals
      simp only [hv, regObj] at hh
      run_source [H.list, List.length_map, h0, h1, hg, hh, holds_set hh, type_bool, tyCode]
      simp [writeReg, writeText, writeHeap, ht, ha, regObj, trapText, tyCode, ValOk]
  · have h1 : ((as.length : Int) ≤ i) := by have := H.length; omega
    have ht : f.regTypes[i]? = none := by simp; omega
    run_source [H.list, List.length_map, h0, h1]
    simp [writeReg, writeText, writeHeap, ht, trapText]

theorem nodup_inj {l : List Nat} (hl : l.Nodup) {i j : Nat} (hi : i < l.length) (hj : j < l.length)
    (e : l[i] = l[j]) : i = j := by
  rcases Nat.lt_trichotomy i j with h | h | h
  · exact absurd e (List.pairwise_iff_getElem.1 hl i j hi hj h)
  · exact h
  · exact absurd e.symm (List.pairwise_iff_getElem.1 hl j i hj hi h)

/-- After a write the file holds what the model's holds, provided its list is not itself one of the
register objects, which the kinds of the two objects rule out. -/
theorem RegsAt.write {h r as regs regs'} {f : Compiler.Ccam.Func} (H : RegsAt h r as f.regTypes regs)
    {i : Nat} {v : CapstanVerification.Val} (hw : writeReg f regs i v = .ok regs') :
    RegsAt (writeHeap h as f regs i v) r as f.regTypes regs' := by
  unfold writeReg at hw
  cases ht : f.regTypes[i]? with
  | none => simp [ht] at hw
  | some t =>
    simp only [ht] at hw
    split at hw
    case isFalse => simp at hw
    case isTrue hv =>
      obtain rfl := Except.ok.inj hw
      have hi : i < f.regTypes.length := (List.getElem?_eq_some_iff.1 ht).1
      obtain ⟨a, t', ha, ht', hh, -⟩ := H.at hi
      obtain rfl : t = t' := by simpa [ht] using ht'
      have hw' : writeHeap h as f regs i v = h.set a (regObj t (some v)) := by
        simp [writeHeap, writeReg, ht, ha, hv]
      rw [hw']
      refine ⟨holds_set_ne H.list fun e => ?_, H.length, fun j b u hb hu => ?_, fun j u w hu hj => ?_,
        H.distinct⟩
      · subst e; rw [H.list] at hh; simp [regObj] at hh
      · by_cases hj : j = i
        · subst hj
          obtain rfl : a = b := by simpa [ha] using hb
          obtain rfl : t = u := by simpa [ht] using hu
          simp [setReg, holds_set hh]
        · have hne : a ≠ b := by
            rintro rfl
            obtain ⟨hj', e1⟩ := List.getElem?_eq_some_iff.1 hb
            obtain ⟨hi', e2⟩ := List.getElem?_eq_some_iff.1 ha
            exact hj (nodup_inj H.distinct hj' hi' (e1.trans e2.symm))
          simp only [setReg, if_neg hj]
          exact holds_set_ne (H.holds j b u hb hu) hne
      · simp only [setReg] at hj
        split at hj
        · subst_vars
          obtain rfl : t = u := by simpa [ht] using hu
          obtain rfl := Option.some.inj hj
          exact hv
        · exact H.typed j u w hu hj

end CapstanVerification.Source
