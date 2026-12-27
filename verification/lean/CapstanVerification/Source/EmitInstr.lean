import CapstanVerification.Source.Text
import CapstanVerification.Source.Decode

/-!
`ccam_x64_emit_instruction` writes the lines of the instruction it is given.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Ccam (InRange)

theorem ok_call_more {f : String} {g : Func} {vs : List Val} {h : Heap} {Q : Val × Heap → Prop} (k : Nat)
    (hf : program.func f = some g) (hl : g.params.length = vs.length)
    (H : ∀ n, k ≤ n → Ok (execs (globVal program n) (callN program n) n g.body (g.params.zip vs) h) (Returned Q))
    (n : Nat) : Ok (callN program n f vs h) Q := by
  refine ok_more (k + 1) (fun n hn => ?_) n
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rw [callN_eq program n f g vs h hf hl, ok_result]; exact H n (by omega)

/-- `h` is the older heap `h0`, more objects, and the lines `L` in the list at `o`. -/
structure Out (h0 : Heap) (o : Nat) (L : List String) (h : Heap) : Prop where
  grows : Grows h0 h
  new : h0.length ≤ o
  lines : h[o]? = some (.list (L.map .str))

theorem Out.lt {h0 h : Heap} {o : Nat} {L : List String} (H : Out h0 o L h) : o < h.length := lt_of_holds H.lines

theorem Out.write {h0 h : Heap} {o : Nat} {L L1 L2 : List String} (H : Out h0 o L h) (e : L1 = L2) :
    Out h0 o L2 (W h o L1) := e ▸ ⟨W_grows H.grows H.new _, H.new, W_at H.lt _⟩

/-- The emitter's answer: `false`, or the lines written. -/
def Emits (h0 : Heap) (o : Nat) (L : List String) (x : Val × Heap) : Prop :=
  ∃ b, x.1 = .bool b ∧ (b = true → Out h0 o L x.2)

theorem HasTy.nat {ts : List Int} {i e : Int} (H : HasTy ts i e) : ∃ d : Nat, i = d ∧ d < ts.length := by
  have h1 := H.1; have := (List.getElem?_eq_some_iff.1 H.2).1
  exact ⟨i.toNat, by omega, this⟩

theorem constText {x : Int} (h : InRange x) : toString (BitVec.toInt (BitVec.ofInt 64 x)) = toString x := by
  rw [BitVec.toInt_ofInt]
  have := h.1; have := h.2
  rw [Int.bmod_eq_self_of_le (by omega) (by omega)]

syntax "lines_eq" "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic
macro_rules
  | `(tactic| lines_eq [$ls,*]) => `(tactic| (simp only [instrL, bodyL, chargeL, checkL, finishL, finish, divGuardL,
      loadArgsL, storeResultL, storeResult, List.append_assoc, List.map_append, List.map_cons, List.map_nil,
      List.cons_append, List.nil_append, $ls,*]; try text_simp [$ls,*]))

/-- What each case of the instruction's proof starts from. -/
structure Instr' (h0 h : Heap) (o a : Nat) (q : Places) (f : RawFunc) (r : RawInstr) (L : List String) (pc : Nat) : Prop where
  out : Out h0 o L h
  func : FuncIs h0 a q f
  here : f.code[pc]? = some r
  small : f.types.length ≤ 4096

section
variable {h0 h : Heap} {o fl a k pc : Nat} {q : Places} {f : RawFunc} {r : RawInstr} {L : List String}

theorem Instr'.fn (I : Instr' h0 h o a q f r L pc) (L' : List String) : FuncIs (W h o L') a q f :=
  I.func.grow (W_grows I.out.grows I.out.new L')

theorem Instr'.ins (I : Instr' h0 h o a q f r L pc) (L' : List String) : InstrIs (W h o L') (q.as.getD pc 0) r := by
  have C := (I.fn L').code
  have h1 := (List.getElem?_eq_some_iff.1 I.here).1
  have h2 := C.length
  obtain ⟨r', hr', I'⟩ := C.at (i := pc) (by omega)
  rw [Int.toNat_ofNat] at hr' I'
  rw [I.here] at hr'; cases hr'; exact I'

theorem Instr'.index (I : Instr' h0 h o a q f r L pc) (L' : List String) :
    getIndex (W h o L') (.ref q.il) (.int pc) = .ok (.ref (q.as.getD pc 0)) := by
  have h1 := (List.getElem?_eq_some_iff.1 I.here).1
  have h2 := (I.fn L').code.length
  rw [index_map .ref 0 (I.fn L').code.list, if_pos (by omega), Int.toNat_ofNat]

syntax "emit_run" ident "[" Lean.Parser.Tactic.simpLemma,* "]" : tactic
set_option hygiene false in
macro_rules
  | `(tactic| emit_run $I [$ls,*]) => `(tactic| (
      refine ok_call_more (g := ccam_x64_emit_instruction) 4 rfl rfl (fun n hn => ?_) _
      have hn0 : 0 < n := by omega
      have hn1 : 1 ≤ n := by omega
      have hn2 : 2 ≤ n := by omega
      have ho := ($I).out.lt
      rw [W_of ($I).out.lines]
      simp only [ccam_x64_emit_instruction]
      run_ok [(($I).fn _).il, (($I).fn _).tl, (($I).fn _).types, List.length_map, ($I).index, (($I).ins _).op, (($I).ins _).dst, (($I).ins _).lhs, (($I).ins _).rhs,
        (($I).ins _).src, (($I).ins _).target, (($I).ins _).ifTrue, (($I).ins _).ifFalse, (($I).ins _).value, (($I).ins _).bool,
        instr_label_run hn1, line_run ho hn1, slot_run hn1, check_run ho hn2, mark_run ho hn2, binop, prim,
        g_op_emit_bytes hn0, g_op_const_i hn0, g_op_const_b hn0, g_op_move hn0, g_op_add_i hn0, g_op_sub_i hn0, g_op_mul_i hn0,
        g_op_div_i hn0, g_op_rem_i hn0, g_op_eq_i hn0, g_op_lt_i hn0, g_op_not_b hn0, g_op_jump hn0, g_op_branch hn0, g_op_ret hn0,
        g_op_ret_void hn0, g_op_trap hn0, g_op_call hn0, $ls,*]))

theorem emit_constI (I : Instr' h0 h o a q f r L pc) (op : r.op = 1) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) (hv : InRange r.value) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.constI d r.value)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  emit_run I [op, hs, hd, cd]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq [constText hv]

theorem emit_constB (I : Instr' h0 h o a q f r L pc) (op : r.op = 2) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.constB d r.bool)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  cases hb : r.bool <;> emit_run I [op, hs, hd, cd, hb]
  all_goals
    refine ⟨true, rfl, fun _ => I.out.write ?_⟩
    lines_eq [boolWord]
    rfl

theorem emit_move (I : Instr' h0 h o a q f r L pc) (op : r.op = 16) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) {e : Nat} (he : r.src = e) (be : e < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.move d e)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  have ce : e < 4096 := by omega
  emit_run I [op, hs, hd, cd, he, ce]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq []

theorem emit_add (I : Instr' h0 h o a q f r L pc) (op : r.op = 3) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) {u : Nat} (hu : r.rhs = u) (bu : u < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.arith .add d l u)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  have cl : l < 4096 := by omega
  have cu : u < 4096 := by omega
  emit_run I [op, hs, hd, cd, hl, cl, hu, cu]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq [aluOf]

theorem emit_sub (I : Instr' h0 h o a q f r L pc) (op : r.op = 4) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) {u : Nat} (hu : r.rhs = u) (bu : u < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.arith .sub d l u)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  have cl : l < 4096 := by omega
  have cu : u < 4096 := by omega
  emit_run I [op, hs, hd, cd, hl, cl, hu, cu]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq [aluOf]

theorem emit_mul (I : Instr' h0 h o a q f r L pc) (op : r.op = 5) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) {u : Nat} (hu : r.rhs = u) (bu : u < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.arith .mul d l u)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  have cl : l < 4096 := by omega
  have cu : u < 4096 := by omega
  emit_run I [op, hs, hd, cd, hl, cl, hu, cu]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq [aluOf]

theorem emit_div (I : Instr' h0 h o a q f r L pc) (op : r.op = 6) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) {u : Nat} (hu : r.rhs = u) (bu : u < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.arith .div d l u)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  have cl : l < 4096 := by omega
  have cu : u < 4096 := by omega
  emit_run I [op, hs, hd, cd, hl, cl, hu, cu]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq [aluOf]

theorem emit_rem (I : Instr' h0 h o a q f r L pc) (op : r.op = 7) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) {u : Nat} (hu : r.rhs = u) (bu : u < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.arith .rem d l u)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  have cl : l < 4096 := by omega
  have cu : u < 4096 := by omega
  emit_run I [op, hs, hd, cd, hl, cl, hu, cu]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq [aluOf]

theorem emit_eq (I : Instr' h0 h o a q f r L pc) (op : r.op = 8) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) {u : Nat} (hu : r.rhs = u) (bu : u < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.cmp .eq d l u)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  have cl : l < 4096 := by omega
  have cu : u < 4096 := by omega
  emit_run I [op, hs, hd, cd, hl, cl, hu, cu]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq [condOf]

theorem emit_lt (I : Instr' h0 h o a q f r L pc) (op : r.op = 9) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) {u : Nat} (hu : r.rhs = u) (bu : u < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.cmp .lt d l u)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  have cl : l < 4096 := by omega
  have cu : u < 4096 := by omega
  emit_run I [op, hs, hd, cd, hl, cl, hu, cu]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq [condOf]

theorem emit_not (I : Instr' h0 h o a q f r L pc) (op : r.op = 10) {d : Nat} (hd : r.dst = d) (bd : d < f.types.length) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.notB d l)).map Line.text)) := by
  have hs := I.small
  have cd : d < 4096 := by omega
  have cl : l < 4096 := by omega
  emit_run I [op, hs, hd, cd, hl, cl]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq []

theorem emit_jump (I : Instr' h0 h o a q f r L pc) (op : r.op = 11) {t : Nat} (ht : r.target = t) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.jump t)).map Line.text)) := by
  emit_run I [op, ht]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq []

theorem emit_branch (I : Instr' h0 h o a q f r L pc) (op : r.op = 12) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) {t e : Nat} (ht : r.ifTrue = t) (he : r.ifFalse = e) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.branch l t e)).map Line.text)) := by
  have hs := I.small
  have cl : l < 4096 := by omega
  emit_run I [op, hs, hl, cl, ht, he]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq []

theorem emit_ret (I : Instr' h0 h o a q f r L pc) (op : r.op = 13) {l : Nat} (hl : r.lhs = l) (bl : l < f.types.length) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.ret l)).map Line.text)) := by
  have hs := I.small
  have cl : l < 4096 := by omega
  emit_run I [op, hs, hl, cl]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq []

theorem emit_retVoid (I : Instr' h0 h o a q f r L pc) (op : r.op = 14)  (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.retVoid)).map Line.text)) := by
  have hs := I.small
  emit_run I [op, hs]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq []

theorem emit_trap (I : Instr' h0 h o a q f r L pc) (op : r.op = 15)  (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (.trap r.reason)).map Line.text)) := by
  have hs := I.small
  emit_run I [op, hs]
  refine ⟨true, rfl, fun _ => I.out.write ?_⟩
  lines_eq []

end

end CapstanVerification.Source
