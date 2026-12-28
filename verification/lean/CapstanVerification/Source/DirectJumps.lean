import CapstanVerification.Source.DirectParts

/-!
The direct backend's own source, third part: code with jumps.

The source writes four zero bytes where a distance will go and notes the place and the label's number in the
list of fixups. A piece of such code is a list of `Tok`s, each a byte or a distance to a label. `Em` says that the list of
bytes, the list of fixups and the list of symbols hold a given piece of code.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator
open Compiler
open Compiler.Direct (Byte bytes le16 le32 le64 n32 le64n)

inductive Tok where
  | byte (b : Byte)
  /-- Four bytes: the distance to the label with this number. -/
  | rel (id : Nat)

/-- The bytes before the distances are filled in. -/
def zeroed : List Tok → List Byte
  | [] => []
  | .byte b :: r => b :: zeroed r
  | .rel _ :: r => n32 0 ++ zeroed r

/-- The places of the distances, for code at `pos`. -/
def fixes : Nat → List Tok → List (Nat × Nat)
  | _, [] => []
  | pos, .byte _ :: r => fixes (pos + 1) r
  | pos, .rel id :: r => (pos, id) :: fixes (pos + 4) r

theorem zeroed_append : ∀ a b : List Tok, zeroed (a ++ b) = zeroed a ++ zeroed b
  | [], _ => rfl
  | .byte x :: a, b => by simp [zeroed, zeroed_append a b]
  | .rel x :: a, b => by simp [zeroed, zeroed_append a b]

theorem fixes_append : ∀ (pos : Nat) (a b : List Tok), fixes pos (a ++ b) = fixes pos a ++ fixes (pos + (zeroed a).length) b
  | _, [], _ => rfl
  | pos, .byte x :: a, b => by
    simp only [List.cons_append, fixes, fixes_append (pos + 1) a b, zeroed, List.length_cons]; congr 2; omega
  | pos, .rel x :: a, b => by
    simp only [List.cons_append, fixes, fixes_append (pos + 4) a b, zeroed, List.length_append, show (n32 0).length = 4 from rfl]
    congr 3; omega

def toks (bs : List Byte) : List Tok := bs.map .byte

theorem toks_append (a b : List Byte) : toks (a ++ b) = toks a ++ toks b := List.map_append

theorem zeroed_toks : ∀ bs : List Byte, zeroed (toks bs) = bs
  | [] => rfl
  | b :: r => by simpa [toks, zeroed] using zeroed_toks r

theorem fixes_toks : ∀ (pos : Nat) (bs : List Byte), fixes pos (toks bs) = []
  | _, [] => rfl
  | pos, b :: r => by simpa [toks, fixes] using fixes_toks (pos + 1) r

def fixObj (f : Nat × Nat) : Obj := .struct "NativeFixup" [("field", .int f.1), ("symbol", .int f.2)]
def symObj (s : Nat × Nat) : Obj := .struct "NativeSymbol" [("id", .int s.1), ("offset", .int s.2)]

/-- The list at `p` holds references to the objects `l`, none of which is a list. -/
def Holds (h : Heap) (p : Nat) (l : List Obj) : Prop :=
  ∃ as : List Nat, h[p]? = some (.list (as.map .ref)) ∧ as.map (fun a => h[a]?) = l.map some

theorem Holds.keep {h h' : Heap} {p : Nat} {l : List Obj} (H : Holds h p l) (h1 : ∀ o : Obj, h[p]? = some o → h'[p]? = some o)
    (h2 : ∀ (a : Nat) (o : Obj), h[a]? = some o → o ∈ l → h'[a]? = some o) : Holds h' p l := by
  obtain ⟨as, e1, e2⟩ := H
  refine ⟨as, h1 _ e1, ?_⟩
  rw [← e2]
  refine List.map_congr_left fun a ha => ?_
  have : h[a]? ∈ l.map some := e2 ▸ List.mem_map_of_mem ha
  obtain ⟨o, ho, e⟩ := List.mem_map.1 this
  rw [← e]; exact h2 a o e.symm ho

/-- Where the lists of the backend are, and the heap from before. -/
structure Cells where
  h0 : Heap
  c : Nat
  x : Nat
  s : Nat
  new : h0.length ≤ c ∧ h0.length ≤ x ∧ h0.length ≤ s
  ne : c ≠ x ∧ c ≠ s ∧ x ≠ s

/-- The code `T` and the symbols `Y` have been written. -/
structure Em (C : Cells) (T : List Tok) (Y : List (Nat × Nat)) (h : Heap) : Prop where
  grows : Grows C.h0 h
  code : h[C.c]? = some (.list ((zeroed T).map byteVal))
  fix : Holds h C.x ((fixes 0 T).map fixObj)
  sym : Holds h C.s (Y.map symObj)

theorem Em.eq {C T T' Y h} (E : Em C T Y h) (e : T = T') : Em C T' Y h := e ▸ E

/-- Adding bytes changes no object that is not a list. -/
theorem Adds.struct {c bs h h'} (A : Adds c bs h h') {xs : List Val} (hc : h[c]? = some (.list xs)) {l : List Obj}
    (hl : ∀ o ∈ l, ∃ n fs, o = .struct n fs) (a : Nat) (o : Obj) (e : h[a]? = some o) (ho : o ∈ l) : h'[a]? = some o := by
  refine A.rest a _ (fun hac => ?_) e
  obtain ⟨n, fs, rfl⟩ := hl o ho
  rw [hac, hc] at e; cases e

theorem structs (f : Nat × Nat → Obj) (hf : ∀ p, ∃ n fs, f p = .struct n fs) (l : List (Nat × Nat)) :
    ∀ o ∈ l.map f, ∃ n fs, o = .struct n fs := fun o ho => by
  obtain ⟨p, -, rfl⟩ := List.mem_map.1 ho; exact hf p

theorem fix_structs (l : List (Nat × Nat)) : ∀ o ∈ l.map fixObj, ∃ n fs, o = .struct n fs := structs _ (fun _ => ⟨_, _, rfl⟩) l
theorem sym_structs (l : List (Nat × Nat)) : ∀ o ∈ l.map symObj, ∃ n fs, o = .struct n fs := structs _ (fun _ => ⟨_, _, rfl⟩) l

theorem Em.adds {C T Y h h' bs} (E : Em C T Y h) (A : Adds C.c bs h h') : Em C (T ++ toks bs) Y h' := by
  refine ⟨A.grows E.grows C.new.1, ?_, ?_, ?_⟩
  · rw [A.code _ E.code, zeroed_append, zeroed_toks, List.map_append]
  · rw [fixes_append, fixes_toks, List.append_nil]
    exact E.fix.keep (fun o => A.rest _ o (Ne.symm C.ne.1)) (A.struct E.code (fix_structs _))
  · exact E.sym.keep (fun o => A.rest _ o (Ne.symm C.ne.2.1)) (A.struct E.code (sym_structs _))

theorem Em.sink (C : Cells) (T Y) : Sink C.c fun bs h => Em C (T ++ toks bs) Y h where
  list E := ⟨_, E.code⟩
  add E A := by simpa [toks_append] using E.adds A

theorem Em.sink' {C T Y h} (_ : Em C T Y h) : Sink C.c fun bs h => Em C (T ++ toks bs) Y h := Em.sink C T Y

/-- To write to the code from here on. -/
theorem Em.start {C T Y h} (E : Em C T Y h) : Em C (T ++ toks []) Y h := by simpa [toks] using E

/-- An object pushed to a list of references. -/
theorem Holds.push {h : Heap} {p : Nat} {l : List Obj} (H : Holds h p l) {o : Obj} (hl : ∀ o ∈ l, ∃ n fs, o = .struct n fs) :
    ∃ xs, h[p]? = some (.list xs) ∧ Holds ((h ++ [o]).set p (.list (xs ++ [.ref h.length]))) p (l ++ [o]) := by
  obtain ⟨as, e1, e2⟩ := H
  have hp := lt_of_holds e1
  refine ⟨_, e1, as ++ [h.length], by rw [holds_set (holds_append e1 _)]; simp, ?_⟩
  rw [List.map_append, List.map_append]
  congr 1
  · rw [← e2]
    refine List.map_congr_left fun a ha => ?_
    have : h[a]? ∈ l.map some := e2 ▸ List.mem_map_of_mem ha
    obtain ⟨o', ho, e⟩ := List.mem_map.1 this
    obtain ⟨n, fs, rfl⟩ := hl o' ho
    rw [← e]
    refine holds_set_ne (holds_append e.symm _) fun hpa => ?_
    rw [← hpa, e1] at e; cases e
  · simp only [List.map_cons, List.map_nil]
    rw [holds_set_ne (holds_new _ _ _) (by omega)]

section
variable {n : Nat} {env : Env} {h : Heap} {rest : List Stmt} {Q : Flow × Env × Heap → Prop}
variable {C : Cells} {T : List Tok} {Y : List (Nat × Nat)}

/-- The two statements that write a distance: the fixup, then four zero bytes. -/
theorem step_fix {id : Nat} (E : Em C T Y h) (h1 : get env "code" = some (.ref C.c)) (h2 : get env "fixups" = some (.ref C.x))
    (h3 : get env "symbol" = some (.int id))
    (H : ∀ h', Em C (T ++ [.rel id]) Y h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n
      (.expr (.push (.var "fixups") (.new "NativeFixup" [("field", (.len (.var "code"))), ("symbol", (.var "symbol"))])) ::
        .expr (.call "native_elf_field" [(.var "code"), (.int 0), (.int 4)]) :: rest) env h) Q := by
  obtain ⟨xs, e1, H1⟩ := E.fix.push (o := fixObj ((zeroed T).length, id)) (fix_structs _)
  run_source [h1, h2, h3, E.code, List.length_map, holds_append e1]
  have G : Grows h _ := grows_append h [fixObj ((zeroed T).length, id)]
  have hc : ((h ++ [fixObj ((zeroed T).length, id)]).set C.x (.list (xs ++ [.ref h.length])))[C.c]? =
      some (.list ((zeroed T).map byteVal)) := holds_set_ne (G _ _ E.code) (Ne.symm C.ne.1)
  rw [ok_andThen, ok_seq]
  refine (elf_field_ok (x := 0) (w := 4) (by omega) ⟨_, hc⟩ n).mono ?_
  rintro ⟨v, h'⟩ A
  rw [ok_ok, goes_next]
  rw [lowBytes4] at A
  have keepS : ∀ {o : Obj}, h[C.s]? = some o → h'[C.s]? = some o := fun e =>
    A.rest _ _ (Ne.symm C.ne.2.1) (holds_set_ne (G _ _ e) C.ne.2.2)
  refine H _ ⟨A.grows ((E.grows.trans G).set C.new.2.1 _) C.new.1, ?_, ?_, ?_⟩
  · rw [A.code _ hc, zeroed_append]; simp [zeroed]
  · rw [fixes_append, List.map_append]
    simp only [fixes, List.map_cons, List.map_nil, Nat.zero_add]
    refine H1.keep (fun o => A.rest _ o (Ne.symm C.ne.1)) (A.struct hc fun o ho => ?_)
    rcases List.mem_append.1 ho with ho | ho
    · exact fix_structs _ o ho
    · exact ⟨_, _, List.mem_singleton.1 ho⟩
  · refine E.sym.keep (fun _ => keepS) fun a o e ho => ?_
    obtain ⟨m, fs, rfl⟩ := sym_structs _ o ho
    refine A.struct hc (sym_structs _) a _ (holds_set_ne (G _ _ e) fun hxa => ?_) ho
    rw [← hxa, e1] at e; cases e

end

attribute [local irreducible] execs exec Ok callN

/-- `f(code, fixups, …)` adds the code `t`. -/
abbrev Codes (f : String) (vs : List Val) (t : List Tok) : Prop :=
  ∀ (C : Cells) T Y h n, Em C T Y h → Ok (callN program n f (.ref C.c :: .ref C.x :: vs) h) fun r => Em C (T ++ t) Y r.2

theorem jump_ok (id : Nat) : Codes "ccam_direct_jump" [.int id] (toks (bytes [233]) ++ [.rel id]) := by
  intro C T Y h n E
  refine ok_call (g := ccam_direct_jump) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_jump]
  have S := Em.sink C T Y
  have E := E.start
  push S
  refine step_fix (by assumption) rfl rfl rfl fun _ _ => ?_
  fin
  exact Em.eq (by assumption) (by simp [bytes, toks])

theorem call_ok' (id : Nat) : Codes "ccam_direct_call" [.int id] (toks (bytes [232]) ++ [.rel id]) := by
  intro C T Y h n E
  refine ok_call (g := ccam_direct_call) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_call]
  have S := Em.sink C T Y
  have E := E.start
  push S
  refine step_fix (by assumption) rfl rfl rfl fun _ _ => ?_
  fin
  exact Em.eq (by assumption) (by simp [bytes, toks])

theorem fixup_ok (cond id : Nat) (hc : cond < 256) :
    Codes "ccam_direct_fixup" [.int cond, .int id] (toks (bytes [15, cond]) ++ [.rel id]) := by
  intro C T Y h n E
  refine ok_call (g := ccam_direct_fixup) rfl rfl (fun n => ?_) n
  simp only [ccam_direct_fixup]
  have S := Em.sink C T Y
  have E := E.start
  push S
  refine S.num cond rfl (by ev []) hc (by assumption) fun _ _ => ?_
  refine step_fix (by assumption) rfl rfl rfl fun _ _ => ?_
  fin
  exact Em.eq (by assumption) (by simp [bytes, toks])

section
variable {n : Nat} {env : Env} {h : Heap} {rest : List Stmt} {Q : Flow × Env × Heap → Prop}
variable {C : Cells} {T : List Tok} {Y : List (Nat × Nat)}

/-- `f(code, fixups, …);` -/
theorem step_code {f : String} {args : List Expr} {vs : List Val} {t : List Tok} (hf : Codes f vs t) (E : Em C T Y h)
    (ha : evalArgs (globVal program n) (callN program n) env args h = .ok (.ref C.c :: .ref C.x :: vs, h))
    (H : ∀ h', Em C (T ++ t) Y h' → Ok (execs (globVal program n) (callN program n) n rest env h') Q) :
    Ok (execs (globVal program n) (callN program n) n (.expr (.call f args) :: rest) env h) Q :=
  step_call ha (hf C T Y h n E) fun _ _ a => H _ a
end

/-- The code of `items`, with `id` the numbers of the labels. -/
def flat (id : Direct.Lab → Nat) : List Direct.Item → List Tok
  | [] => []
  | .raw bs :: r => toks bs ++ flat id r
  | .rel l :: r => .rel (id l) :: flat id r

theorem flat_append (id : Direct.Lab → Nat) : ∀ a b : List Direct.Item, flat id (a ++ b) = flat id a ++ flat id b
  | [], _ => rfl
  | .raw x :: a, b => by simp [flat, flat_append id a b]
  | .rel x :: a, b => by simp [flat, flat_append id a b]

theorem g_i64_min {n : Nat} (hn : 1 ≤ n) : globVal program n "CCAM_I64_MIN" = .ok (.int (-9223372036854775808)) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rfl

theorem division_ok (id : Direct.Lab → Nat) (k : Nat) (rem : Bool) : Codes "ccam_direct_division"
    [.bool rem, .int (id (.trap k Direct.codeOverflow)), .int (id (.trap k Direct.codeDivZero))]
    (flat id (Direct.division k rem)) := by
  intro C T Y h n E
  refine ok_call_more (g := ccam_direct_division) 1 rfl rfl (fun n hn => ?_) n
  simp only [ccam_direct_division]
  have S := Em.sink C T Y
  have E := E.start
  repeat push S
  refine step_code (fixup_ok 132 _ (by decide)) (by assumption) (by ev []) fun _ E => ?_
  have S := E.sink'
  have E := E.start
  repeat push S
  refine step_ite (t := rem) (by ev []) ?_
  cases rem
  all_goals simp only [if_true, if_false, Bool.false_eq_true]
  case' false =>
    repeat push S
    refine S.call _ (movabs_ok C.c 2 (-9223372036854775808) (by decide)) (by assumption) (by ev [g_i64_min hn]) fun _ _ => ?_
    repeat push S
    refine step_code (fixup_ok 132 _ (by decide)) (by assumption) (by ev []) fun _ E => ?_
    have S := E.sink'
    have E := E.start
    fin
    repeat push S
    refine step_ite (t := false) (by ev []) ?_
    simp only [if_false, Bool.false_eq_true]
  case' true =>
    repeat push S
    fin
    repeat push S
    refine step_ite (t := true) (by ev []) ?_
    simp only [if_true]
    repeat push S
  all_goals
    fin
    refine Em.eq (by assumption) ?_
    simp [Direct.division, Direct.jcc, flat, toks, bytes]

theorem g_alu_add {n : Nat} (hn : 0 < n) : globVal program n "NATIVE_ALU_ADD" = .ok (.int 0) := glob_int rfl hn
theorem g_alu_sub {n : Nat} (hn : 0 < n) : globVal program n "NATIVE_ALU_SUB" = .ok (.int 1) := glob_int rfl hn
theorem g_alu_cmp {n : Nat} (hn : 0 < n) : globVal program n "NATIVE_ALU_CMP" = .ok (.int 2) := glob_int rfl hn
theorem g_alu_xor {n : Nat} (hn : 0 < n) : globVal program n "NATIVE_ALU_XOR" = .ok (.int 3) := glob_int rfl hn

/-- `native_alu64(op, 0, 1)`: `add %rcx, %rax` or `sub %rcx, %rax`. -/
theorem alu64_ok (sub : Bool) (h : Heap) (n : Nat) :
    Ok (callN program n "native_alu64" [.int (if sub then 1 else 0), .int 0, .int 1] h) fun r => Grows h r.2 ∧
      ∃ a b, r.1 = .ref a ∧ h.length ≤ a ∧ h.length ≤ b ∧ fieldOf r.2[a]? "bytes" = .ok (.ref b) ∧
        listOf r.2[b]? = .ok ((bytes [72, if sub then 41 else 1, 200]).map byteVal) := by
  refine ok_call_more (g := native_alu64) 1 rfl rfl (fun n hn => ?_) n
  simp only [native_alu64]
  have f : ∀ x : Int, 0 ≤ x → x ≤ 10000000 → fit x = .ok (.int x) := fun _ => fits
  cases sub
  all_goals
    run_ok [g_alu_sub hn, g_alu_cmp hn, g_alu_xor hn, Int.reduceLT, Int.reduceTDiv, Int.reduceTMod, Int.reduceMul, Int.reduceAdd,
      holds_new, holds_set (holds_new h (.list []) []), f, Int.reduceLE, List.nil_append, List.cons_append]
    refine ⟨((grows_append h [.list []]).set (Nat.le_refl _) _).put _, _, h.length, rfl, by simp, Nat.le_refl _, by rw [holds_new]; rfl, ?_⟩
    rw [holds_append (holds_set (holds_new h (.list []) []) _)]; rfl

theorem arith_ok (id : Direct.Lab → Nat) (k : Nat) (op : Ccam.ArithOp) : Codes "ccam_direct_binary"
    [.int (arithCode op), .int (id (.trap k Direct.codeOverflow)), .int (id (.trap k Direct.codeDivZero))]
    (flat id (Direct.arith k op)) := by
  intro C T Y h n E
  refine ok_call_more (g := ccam_direct_binary) 1 rfl rfl (fun n hn => ?_) n
  simp only [ccam_direct_binary]
  have S := E.sink'
  have E := E.start
  have fin3 : ∀ {T' h'}, Em C T' Y h' → T' = T ++ flat id (Direct.arith k op) → Em C (T ++ flat id (Direct.arith k op)) Y h' :=
    fun E e => E.eq e
  cases op
  case' div =>
    refine step_ite (t := true) (by ev [arithCode, g_op_div_i hn, g_op_rem_i hn]) ?_
    simp only [if_true]
    refine step_code (division_ok id k false) E (by ev [arithCode, g_op_rem_i hn]) fun _ E => ?_
  case' rem =>
    refine step_ite (t := true) (by ev [arithCode, g_op_div_i hn, g_op_rem_i hn]) ?_
    simp only [if_true]
    refine step_code (division_ok id k true) E (by ev [arithCode, g_op_rem_i hn]) fun _ E => ?_
  case' mul =>
    refine step_ite (t := false) (by ev [arithCode, g_op_div_i hn, g_op_rem_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_ite (t := true) (by ev [arithCode, g_op_mul_i hn]) ?_
    simp only [if_true]
    repeat push S
    refine step_code (fixup_ok 128 _ (by decide)) (by assumption) (by ev []) fun _ E => ?_
  case' add =>
    refine step_ite (t := false) (by ev [arithCode, g_op_div_i hn, g_op_rem_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_ite (t := false) (by ev [arithCode, g_op_mul_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_ite (t := false) (by ev [arithCode, g_op_eq_i hn, g_op_lt_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_decl (by ev [g_alu_add hn]) ?_
    refine step_ite (t := false) (by ev [arithCode, g_op_sub_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    fin
    refine step_decl_call (by ev []) (alu64_ok false h n) ?_
  case' sub =>
    refine step_ite (t := false) (by ev [arithCode, g_op_div_i hn, g_op_rem_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_ite (t := false) (by ev [arithCode, g_op_mul_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_ite (t := false) (by ev [arithCode, g_op_eq_i hn, g_op_lt_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_decl (by ev [g_alu_add hn]) ?_
    refine step_ite (t := true) (by ev [arithCode, g_op_sub_i hn]) ?_
    simp only [if_true]
    refine step_assign (by ev [g_alu_sub hn]) rfl ?_
    fin
    refine step_decl_call (by ev []) (alu64_ok true h n) ?_
  case add | sub =>
    rintro _ h1 ⟨G, a, b, rfl, na, nb, ha, hb⟩
    simp only at G ha
    generalize hs : bytes _ = l at hb
    have hl := lt_of_holds E.code
    have E1 := S.add E (.of_grows G)
    have S1 : Sink C.c fun bs h' => Adds C.c bs h1 h' := Sink.of ⟨_, G _ _ E.code⟩
    refine S1.copy l rfl (by decide) (.refl _ _)
      (fun i bs h A => by run_source [A.field (by omega) ha, A.listOf (by omega) hb, List.length_map])
      (fun i bs h A hi => by run_source [A.field (by omega) ha, index_vals (A.listOf (by omega) hb)]; simp [hi, ok_bind]) fun h2 A => ?_
    refine step_code (fixup_ok 128 _ (by decide)) (S.add E1 A) (by ev []) fun _ E => ?_
    fin
    exact fin3 E (by subst hs; simp [Direct.arith, Direct.jcc, flat, toks, bytes])
  all_goals
    fin
    exact fin3 (by assumption) (by simp [Direct.arith, Direct.jcc, flat, toks, bytes])

theorem compare_ok (op : Ccam.CmpOp) (a b : Nat) (C : Cells) (T Y h n) (E : Em C T Y h) :
    Ok (callN program n "ccam_direct_binary" [.ref C.c, .ref C.x, .int (cmpCode op), .int a, .int b] h) fun r =>
      Em C (T ++ toks (Direct.compare op)) Y r.2 := by
  refine ok_call_more (g := ccam_direct_binary) 1 rfl rfl (fun n hn => ?_) n
  simp only [ccam_direct_binary]
  have S := E.sink'
  have E := E.start
  cases op
  all_goals
    refine step_ite (t := false) (by ev [cmpCode, g_op_div_i hn, g_op_rem_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_ite (t := false) (by ev [cmpCode, g_op_mul_i hn]) ?_
    simp only [if_false, Bool.false_eq_true]
    refine step_ite (t := true) (by ev [cmpCode, g_op_eq_i hn, g_op_lt_i hn]) ?_
    simp only [if_true]
    repeat push S
  case' eq => refine step_ite (t := true) (by ev [cmpCode, g_op_eq_i hn]) ?_
  case' lt => refine step_ite (t := false) (by ev [cmpCode, g_op_eq_i hn]) ?_
  all_goals
    simp only [if_true, if_false, Bool.false_eq_true]
    push S
    fin
    repeat push S
    fin
    exact Em.eq (by assumption) (by simp [Direct.compare, bytes, toks])

end CapstanVerification.Source
