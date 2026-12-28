import CapstanVerification.Source.DirectState

/-!
The direct backend's own source, second part: the functions that only write bytes. Each is proved to write
what the definition of the same name in `Compiler/Direct/Emit.lean` says.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator
open Compiler
open Compiler.Direct (Byte bytes le16 le32 le64 n32 le64n)

/-- `f(list, …)` adds the bytes `bs` to its list. -/
abbrev Writes (f : String) (c : Nat) (vs : List Val) (bs : List Byte) : Prop :=
  ∀ h n, (∃ xs, h[c]? = some (.list xs)) → Ok (callN program n f (.ref c :: vs) h) fun r => Adds c bs h r.2

attribute [local irreducible] execs exec Ok callN

/-- One statement that pushes a constant, or writes a field with a constant. -/
macro "push" S:term : tactic => `(tactic| first
  | refine Sink.lit $S (by decide) rfl (by assumption) fun _ _ => ?_
  | refine Sink.lit4 $S (by decide) rfl (by assumption) fun _ _ => ?_
  | refine Sink.lit2 $S (by decide) rfl (by assumption) fun _ _ => ?_
  | refine Sink.lit8 $S rfl (by assumption) fun _ _ => ?_)

/-- The end of a block. -/
macro "fin" : tactic => `(tactic| simp only [execs_nil, ok_ok, left_eq, goes_next, goes_ret, returned_next, returned_ret,
  List.length_cons, List.length_nil, List.zip_cons_cons, List.zip_nil_right, Nat.sub_self, Nat.add_sub_cancel_left,
  List.drop_zero, List.drop_succ_cons, Nat.reduceAdd, Nat.reduceSub])

theorem exit_syscall_ok (c : Nat) : Writes "ccam_direct_exit_syscall" c [] Direct.exitCall := by
  intro h n hc
  refine ok_call (g := ccam_direct_exit_syscall) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_exit_syscall]
  have S := Sink.of hc
  have A := Adds.refl c h
  repeat push S
  fin
  exact Adds.eq (by assumption) (by simp [Direct.exitCall, bytes])

theorem exit_ok (c st : Nat) (hs : st < 256) : Writes "ccam_direct_exit" c [.int st] (Direct.exit st) := by
  intro h n hc
  refine ok_call (g := ccam_direct_exit) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_exit]
  have S := Sink.of hc
  have A := Adds.refl c h
  push S
  refine S.f4 st rfl (by run_source []) (by omega) (by assumption) fun _ _ => ?_
  refine S.call _ (exit_syscall_ok c) (by assumption) (by run_source []) fun _ _ => ?_
  fin
  exact Adds.eq (by assumption) (by simp [Direct.exit, bytes])

theorem slot_ok (c : Nat) (load : Bool) (r s : Nat) (hr : r ≤ 1) (hs : s < 65536) :
    Writes "ccam_direct_slot" c [.bool load, .int r, .int s] (Direct.slot load r s) := by
  intro h n hc
  refine ok_call (g := ccam_direct_slot) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_slot]
  have S := Sink.of hc
  have A := Adds.refl c h
  push S
  refine step_ite (t := load) (by run_source []) ?_
  have hl : ∀ {Q : Flow × Env × Heap → Prop} {env : Env} {h1 : Heap} {bs}, get env "code" = some (.ref c) → Adds c bs h h1 →
      (∀ h2, Adds c (bs ++ [BitVec.ofNat 8 (if load then 139 else 137)]) h h2 → Q (.next, env, h2)) →
      Ok (execs (globVal program n) (callN program n) n (if load then [.expr (.push (.var "code") (.int 139))]
        else [.expr (.push (.var "code") (.int 137))]) env h1) Q := fun hx A H => by
    cases load
    all_goals
      refine S.lit (by decide) hx A fun _ A => ?_
      rw [execs_nil, ok_ok]
      exact H _ A
  refine hl rfl (by assumption) fun _ _ => ?_
  fin
  refine S.num (132 + r * 8) rfl ?_ (by omega) (by assumption) fun _ _ => ?_
  · rw [show ((132 + r * 8 : Nat) : Int) = 132 + (r : Int) * 8 by omega]
    run_source [fits (x := (r : Int) * 8) (by omega) (by omega), fits (x := 132 + (r : Int) * 8) (by omega) (by omega)]
  push S
  refine S.f4 (s * 8) rfl ?_ (by omega) (by assumption) fun _ _ => ?_
  · rw [show ((s * 8 : Nat) : Int) = (s : Int) * 8 by omega]
    run_source [fits (x := (s : Int) * 8) (by omega) (by omega)]
  fin
  exact Adds.eq (by assumption) (by simp [Direct.slot, bytes])

theorem stack_adjust_ok (c : Nat) (reserve : Bool) (k : Nat) (hk : k < 4294967296) :
    Writes "ccam_direct_stack_adjust" c [.bool reserve, .int k] (Direct.adjust reserve k) := by
  intro h n hc
  refine ok_call (g := ccam_direct_stack_adjust) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_stack_adjust]
  have S := Sink.of hc
  have A := Adds.refl c h
  push S
  push S
  refine step_ite (t := reserve) (by run_source []) ?_
  cases reserve
  all_goals
    simp only [if_true, if_false, Bool.false_eq_true]
    push S
    fin
    refine S.f4 k rfl (by run_source []) (by omega) (by assumption) fun _ _ => ?_
    fin
    exact Adds.eq (by assumption) (by simp [Direct.adjust, bytes])

theorem write_result_ok (c k st : Nat) (hk : k < 4294967296) (hs : st < 256) :
    Writes "ccam_direct_write_result" c [.int k, .int st] (Direct.writeResult k st) := by
  intro h n hc
  refine ok_call (g := ccam_direct_write_result) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_write_result]
  have S := Sink.of hc
  have A := Adds.refl c h
  repeat push S
  refine S.f4 k rfl (by run_source []) (by omega) (by assumption) fun _ _ => ?_
  repeat push S
  refine step_ite (t := decide (k ≤ 127)) (by run_source [show ((k : Int) ≤ 127) = (k ≤ 127) from propext (by omega)]) ?_
  by_cases h1 : k ≤ 127
  case' pos =>
    simp only [h1, decide_true, if_true]
    push S
    push S
    refine S.num k rfl (by run_source []) (by omega) (by assumption) fun _ _ => ?_
  case' neg =>
    simp only [h1, decide_false, if_false, Bool.false_eq_true]
    push S
    refine S.f4 k rfl (by run_source []) (by omega) (by assumption) fun _ _ => ?_
  all_goals
    fin
    push S
    refine S.f4 st rfl (by run_source []) (by omega) (by assumption) fun _ _ => ?_
    repeat push S
    refine S.call _ (exit_syscall_ok c) (by assumption) (by run_source []) fun _ _ => ?_
    fin
    exact Adds.eq (by assumption) (by simp [Direct.writeResult, bytes, h1])

/-! ### `movabs` -/

theorem and255 (a : Int) : (BitVec.ofInt 64 a &&& BitVec.ofInt 64 255).toInt = a % 256 := by
  have h : (BitVec.ofInt 64 a &&& BitVec.ofInt 64 255).toNat = (a % 256).toNat := by
    rw [BitVec.toNat_and, show (BitVec.ofInt 64 255).toNat = 2 ^ 8 - 1 from rfl, Nat.and_two_pow_sub_one_eq_mod, BitVec.toNat_ofInt]
    omega
  rw [BitVec.toInt_eq_toNat_of_lt (by omega), h]; omega

theorem shift8 (a : Int) : (a - a % 256).tdiv 256 = a / 256 := by
  rw [show a - a % 256 = 256 * (a / 256) by omega, Int.mul_tdiv_cancel_left _ (by decide)]

theorem div_step (v : Int) {i : Nat} (hi : i < 8) : v / 256 ^ (i + 1) = v / 256 ^ i / 256 := by
  match i, hi with
  | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ | 6, _ | 7, _ => simp only [Int.reducePow, Nat.reduceAdd, Int.pow_zero]; omega

/-- The low `i` bytes of a number, which may be negative. -/
def lowInt (v : Int) (i : Nat) : List Byte := (List.range i).map fun j => BitVec.ofInt 8 (v / 256 ^ j)

theorem lowInt8 (v : Int) : lowInt v 8 = le64 (BitVec.ofInt 64 v) := by
  simp only [lowInt, List.range_succ, List.range_zero, le64, List.nil_append, List.map_append, List.map_cons, List.map_nil,
    List.cons_append, List.cons.injEq, and_true]
  refine ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩ <;> apply BitVec.eq_of_toNat_eq <;>
    simp only [BitVec.toNat_ofInt, BitVec.extractLsb'_toNat, Nat.shiftRight_eq_div_pow] <;> omega

theorem movabs_ok (c r : Nat) (v : Int) (hr : r ≤ 2) :
    Writes "ccam_direct_movabs" c [.int r, .int v] (Direct.movabs r (BitVec.ofInt 64 v)) := by
  intro h n hc
  refine ok_call (g := ccam_direct_movabs) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_movabs]
  have S := Sink.of hc
  have A := Adds.refl c h
  push S
  refine S.num (184 + r) rfl ?_ (by omega) (by assumption) fun h1 A1 => ?_
  · rw [show ((184 + r : Nat) : Int) = 184 + (r : Int) by omega]
    run_source [fits (x := 184 + (r : Int)) (by omega) (by omega)]
  refine step_block (step_decl (by simp only [evalE]; rfl) ?_)
  rw [execs_cons, exec_loop, ok_andThen]
  refine ok_loop (fun e h' => ∃ i : Nat, i ≤ 8 ∧ e = [("i", .int i), ("code", .ref c), ("reg", .int r), ("value", .int (v / 256 ^ i))] ∧
    Adds c ([] ++ [BitVec.ofNat 8 72] ++ [BitVec.ofNat 8 (184 + r)] ++ lowInt v i) h h') ?_ _ _ _
    ⟨0, by omega, by simp [List.zip], by simpa [lowInt] using A1⟩
  rintro _ h2 ⟨i, hi, rfl, A2⟩
  run_ok [Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
  refine ⟨fun h3 => ?_, fun h3 => ?_⟩
  · obtain rfl : i = 8 := by omega
    exact A2.eq (by rw [lowInt8]; simp [Direct.movabs, bytes])
  · obtain ⟨xs, hx⟩ := S.list A2
    run_ok [hx, and255, shift8, Int.reduceEq]
    refine fun _ _ _ => ⟨i + 1, by omega, ?_, ?_⟩
    · rw [div_step v (by omega)]; rfl
    · have hb : Val.int (v / 256 ^ i % 256) = byteVal (BitVec.ofInt 8 (v / 256 ^ i)) := by
        simp only [byteVal, BitVec.toNat_ofInt]; congr 1; omega
      have := A2.trans (.push hx (BitVec.ofInt 8 (v / 256 ^ i)))
      rw [hb]
      exact this.eq (by simp [lowInt, List.range_succ])

/-! ### The result record -/

/-- Every character stands for one byte, as in every Capstan string. -/
def Latin (s : String) : Prop := ∀ c ∈ s.toList, c.toNat < 256

instance (s : String) : Decidable (Latin s) := inferInstanceAs (Decidable (∀ c ∈ s.toList, c.toNat < 256))

theorem str_at {glob call} {env : Env} {h : Heap} {x : String} {s : String} (hs : Latin s) (hx : get env x = some (.str s))
    (n1 : ¬"i" = x) {i : Nat} (hi : i < (Direct.strBytes s).length) :
    evalE glob call (("i", .int i) :: env) (.prim .at [.var x, .var "i"]) h = .ok (byteVal (Direct.strBytes s)[i], h) := by
  have h1 : i < s.toList.length := by simpa [Direct.strBytes] using hi
  have h2 := hs _ (List.getElem_mem h1)
  run_source [hx, n1, prim, List.getElem?_eq_getElem h1, Int.toNat_ofNat]
  rw [if_pos ⟨by omega, by have : s.length = s.toList.length := rfl; omega⟩]
  simp only [byteVal, Direct.strBytes, List.getElem_map, BitVec.toNat_ofNat]
  rw [Nat.mod_eq_of_lt (by omega)]

/-- What `ccam_direct_record` fills in. -/
def fillOf (kind : Nat) : List Byte :=
  if kind = 0 then bytes [72, 137, 68, 36, 16] else if kind = 2 then bytes [68, 137, 84, 36, 36] else []

/-- The variables of `ccam_direct_record` after its template's head. -/
def recordEnv (c a budget kind trap fn f p : Nat) (name detail : String) : Env :=
  [("pc", .int p), ("function", .int f), ("magic", .str "CCAMRES"), ("record", .ref a), ("code", .ref c), ("budget", .int budget),
    ("kind", .int kind), ("trap", .int trap), ("function_index", .int fn), ("name", .str name), ("detail", .str detail)]

/-- The code that copies the template `t`, fills it in and writes it. -/
def recordCode (budget kind : Nat) (t : List Byte) : List Byte :=
  bytes [72, 141, 53] ++ n32 5 ++ bytes [233] ++ n32 t.length ++ t ++
    bytes [72, 129, 236] ++ n32 t.length ++ bytes [72, 137, 231] ++ bytes [185] ++ n32 t.length ++
    bytes [252] ++ bytes [243, 164] ++ fillOf kind ++ bytes [186] ++ n32 budget ++ bytes [68, 41, 202] ++
    bytes [72, 137, 84, 36, 24] ++ Direct.writeResult t.length 76

theorem record_code_ok {c a budget kind trap fn f p : Nat} {name detail : String} (hb : budget < 2 ^ 32) (hk : kind ≤ 2)
    {t : List Byte} (hl : t.length < 2 ^ 32) {h : Heap} (hc : ∃ xs, h[c]? = some (.list xs))
    (ha : h[a]? = some (.list (t.map byteVal))) (n1 : a ≠ c) (n : Nat) :
    Ok (execs (globVal program n) (callN program n) n (ccam_direct_record.body.drop 18)
      (recordEnv c a budget kind trap fn f p name detail) h) (Returned fun r => Adds c (recordCode budget kind t) h r.2) := by
  simp only [ccam_direct_record, List.drop, recordEnv]
  have S := Sink.of hc
  have A := Adds.refl c h
  have ht : ∀ {bs h'}, Adds c bs h h' → listOf h'[a]? = .ok (t.map byteVal) := fun A => A.listOf n1 (by rw [ha]; rfl)
  repeat push S
  refine S.f4 t.length rfl (by run_source [ht (by assumption), List.length_map]) hl (by assumption) fun _ _ => ?_
  refine S.copy t rfl (by decide) (by assumption) (fun i bs h A => by run_source [ht A, List.length_map])
    (fun i bs h A hi => by run_source [index_vals (ht A)]; simp [hi, ok_bind]) fun _ _ => ?_
  repeat push S
  refine S.f4 t.length rfl (by run_source [ht (by assumption), List.length_map]) hl (by assumption) fun _ _ => ?_
  repeat push S
  refine S.f4 t.length rfl (by run_source [ht (by assumption), List.length_map]) hl (by assumption) fun _ _ => ?_
  repeat push S
  obtain rfl | rfl | rfl : kind = 0 ∨ kind = 1 ∨ kind = 2 := by omega
  case' inl =>
    refine step_ite (t := true) rfl ?_
    simp only [if_true]
    repeat push S
  case' inr.inl =>
    refine step_ite (t := false) rfl ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_ite (t := false) rfl ?_
    simp only [if_false, Bool.false_eq_true]
  case' inr.inr =>
    refine step_ite (t := false) rfl ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_ite (t := true) rfl ?_
    simp only [if_true]
    repeat push S
  all_goals
    fin
    push S
    refine S.f4 budget rfl (by run_source []) hb (by assumption) fun _ _ => ?_
    repeat push S
    refine S.call _ (write_result_ok c t.length 76 hl (by decide)) (by assumption)
      (by run_source [ht (by assumption), List.length_map]; rfl) fun _ _ => ?_
    fin
    refine Adds.eq (by assumption) ?_
    simp [recordCode, fillOf, bytes]

/-- `ccam_direct_record` from where its template gets the kind. -/
theorem record_template_ok {c budget kind trap fn f p : Nat} {name detail : String} (hb : budget < 2 ^ 32) (hk : kind ≤ 2)
    (ht : trap < 2 ^ 32) (hf : f < 2 ^ 32) (hp : p < 2 ^ 32) (h1 : Latin name) (h2 : Latin detail) (l1 : name.length ≤ 2 ^ 30)
    (l2 : detail.length ≤ 2 ^ 30) {h h' : Heap} (hc : ∃ xs, h[c]? = some (.list xs))
    (A0 : Adds h.length ([] ++ Direct.strBytes "CCAMRES" ++ [0#8] ++ le16 1) (h ++ [.list []]) h') (n : Nat) :
    Ok (execs (globVal program n) (callN program n) n (ccam_direct_record.body.drop 8)
      (recordEnv c h.length budget kind trap fn f p name detail) h')
      (Returned fun r => Adds c (recordCode budget kind (Direct.record kind trap 0 0 f p name detail)) h r.2) := by
  have hl : c < h.length := let ⟨_, e⟩ := hc; lt_of_holds e
  have S : Sink h.length fun bs h' => Adds h.length bs (h ++ [.list []]) h' := Sink.of ⟨_, holds_new _ _ _⟩
  have hn1 : (Direct.strBytes name).length = name.length := by simp [Direct.strBytes]; rfl
  have hn2 : (Direct.strBytes detail).length = detail.length := by simp [Direct.strBytes]; rfl
  simp only [ccam_direct_record, List.drop, recordEnv]
  refine S.f2 kind rfl (by run_source []) (by omega) A0 fun _ _ => ?_
  refine S.f4 trap rfl (by run_source []) ht (by assumption) fun _ _ => ?_
  push S
  push S
  refine S.f4 f rfl (by run_source []) hf (by assumption) fun _ _ => ?_
  refine S.f4 p rfl (by run_source []) hp (by assumption) fun _ _ => ?_
  refine S.f4 name.length rfl (by run_source []) (by omega) (by assumption) fun _ _ => ?_
  refine S.f4 detail.length rfl (by run_source []) (by omega) (by assumption) fun _ _ => ?_
  refine S.copy (Direct.strBytes name) rfl (by decide) (by assumption) (fun i bs h _ => by run_source [hn1])
    (fun i bs h _ hi => str_at h1 rfl (by decide) hi) fun _ _ => ?_
  refine S.copy (Direct.strBytes detail) rfl (by decide) (by assumption) (fun i bs h _ => by run_source [hn2])
    (fun i bs h _ hi => str_at h2 rfl (by decide) hi) fun hr Ar => ?_
  have G : Grows h hr := Ar.grows (grows_append _ _) (Nat.le_refl _)
  have e := Ar.code _ (holds_new _ _ _)
  replace e := e.trans (congrArg (fun l : List Byte => some (Obj.list (l.map byteVal)))
    (show _ = Direct.record kind trap 0 0 f p name detail by simp [Direct.record, Direct.strBytes, bytes, le64n]))
  have R := record_code_ok (trap := trap) (fn := fn) (f := f) (p := p) (name := name) (detail := detail) hb hk
    (t := Direct.record kind trap 0 0 f p name detail)
    (by simp [Direct.record, hn1, hn2, bytes, le16, n32, le32, le64]; omega) (let ⟨xs, e⟩ := hc; ⟨xs, G _ _ e⟩) e (by omega) n
  simp only [ccam_direct_record, List.drop, recordEnv] at R
  refine R.mono ?_
  rintro ⟨fl, e1, h3⟩ H
  cases fl <;> first | exact (Adds.of_grows G).trans H | trivial

theorem record_ok {c budget kind trap fn : Nat} {name detail : String} (hb : budget < 2 ^ 32) (hk : kind ≤ 2) (ht : trap < 2 ^ 32)
    (hf : fn < 2 ^ 32) (h1 : Latin name) (h2 : Latin detail) (l1 : name.length ≤ 2 ^ 30) (l2 : detail.length ≤ 2 ^ 30) :
    Writes "ccam_direct_record" c [.int budget, .int kind, .int trap, .int fn, .str name, .str detail]
      (recordCode budget kind (Direct.record kind trap 0 0 (if kind = 2 then fn else 4294967295)
        (if kind = 2 then 0 else 4294967295) name detail)) := by
  intro h n hc
  refine ok_call (g := ccam_direct_record) rfl rfl (fun n => ?_) n
  have T := fun f p hf hp h' A => record_template_ok (kind := kind) (trap := trap) (fn := fn) (f := f) (p := p) hb hk ht hf hp h1 h2
    l1 l2 (h' := h') hc A n
  simp only [ccam_direct_record, List.drop, recordEnv] at T
  simp only [ccam_direct_record]
  refine step_decl (by simp only [evalE]; rfl) ?_
  have S : Sink h.length fun bs h' => Adds h.length bs (h ++ [.list []]) h' := Sink.of ⟨_, holds_new _ _ _⟩
  have A := Adds.refl h.length (h ++ [.list []])
  refine step_decl (by simp only [evalE]; rfl) ?_
  refine S.copy (Direct.strBytes "CCAMRES") rfl (by decide) (by assumption) (fun i bs h _ => by run_source []; rfl)
    (fun i bs h _ hi => str_at (by decide) rfl (by decide) hi) fun _ _ => ?_
  push S
  push S
  refine step_decl (by simp only [evalE]; rfl) ?_
  refine step_decl (by simp only [evalE]; rfl) ?_
  by_cases h2 : kind = 2
  · subst h2
    refine step_ite (t := true) rfl ?_
    simp only [if_true]
    refine step_assign (by run_source []; rfl) rfl ?_
    refine step_assign (by simp only [evalE]; rfl) rfl ?_
    fin
    exact T fn 0 hf (by decide) _ (by assumption)
  · refine step_ite (t := false) (by run_source [show ((kind : Int) = 2) = False from eq_false (by omega), decide_false]) ?_
    simp only [if_false, Bool.false_eq_true, h2]
    fin
    exact T 4294967295 4294967295 (by decide) (by decide) _ (by assumption)

/-- An ending that `writeRecord` can write. -/
def KindOk : Direct.Kind → Prop
  | .trap code fn name detail => code < 2 ^ 32 ∧ fn < 2 ^ 32 ∧ Latin name ∧ Latin detail ∧ name.length ≤ 2 ^ 30 ∧ detail.length ≤ 2 ^ 30
  | _ => True

/-- The arguments that `ccam_direct_record` is given for an ending. -/
def kindArgs : Direct.Kind → List Val
  | .value => [.int 0, .int 0, .int 0, .str "", .str ""]
  | .void => [.int 1, .int 0, .int 0, .str "", .str ""]
  | .trap code fn name detail => [.int 2, .int code, .int fn, .str name, .str detail]

theorem write_record_ok {c budget : Nat} {k : Direct.Kind} (hb : budget < 2 ^ 32) (hk : KindOk k) :
    Writes "ccam_direct_record" c (.int budget :: kindArgs k) (Direct.writeRecord budget k) := by
  cases k with
  | value => exact record_ok (kind := 0) (trap := 0) (fn := 0) hb (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)
  | void => exact record_ok (kind := 1) (trap := 0) (fn := 0) hb (by decide) (by decide) (by decide) (by decide) (by decide) (by decide) (by decide)
  | trap code fn name detail =>
    obtain ⟨h1, h2, h3, h4, h5, h6⟩ := hk
    exact record_ok (kind := 2) hb (by decide) h1 h2 h3 h4 h5 h6

theorem terminal_trap_ok {c code fn status : Nat} {o : Direct.Options} {name : String} (hb : o.budget < 2 ^ 32)
    (hk : KindOk (.trap code fn name "")) (hs : status < 256) :
    Writes "ccam_direct_terminal_trap" c [.bool o.record, .int o.budget, .int code, .int fn, .str name, .int status]
      (Direct.trapEnd o code fn status name "") := by
  intro h n hc
  refine ok_call (g := ccam_direct_terminal_trap) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_terminal_trap]
  have S := Sink.of hc
  have A := Adds.refl c h
  refine step_ite (t := o.record) (by run_source []) ?_
  cases hr : o.record
  all_goals simp only [if_true, if_false, Bool.false_eq_true]
  · refine S.call _ (exit_ok c status hs) A (by run_source []) fun _ A => ?_
    fin
    simpa [Direct.trapEnd, hr] using A
  · refine S.call _ (write_record_ok hb hk) A (by run_source []; rfl) fun _ A => ?_
    fin
    simpa [Direct.trapEnd, hr] using A

end CapstanVerification.Source
