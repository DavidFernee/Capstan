import CapstanVerification.Source.EmitCall

/-!
`ccam_x64_emit_function` writes the lines of the function it is given: the frame, the cleared flags, the parameters and
the instructions.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Ccam (InRange)

theorem clearFlags_snoc (n : Nat) : ∀ m r : Nat, clearFlags n r (m + 1) = clearFlags n r m ++ [.mov (flagSlot n (r + m)) (.imm 0)]
  | 0, _ => rfl
  | m + 1, r => by
    rw [clearFlags, clearFlags_snoc n m (r + 1), clearFlags, List.cons_append, show r + 1 + m = r + (m + 1) by omega]

theorem storeParams_snoc (n : Nat) : ∀ m r : Nat, storeParams n r (m + 1) =
    storeParams n r m ++ (.mov rax (.reg (argReg (r + m))) :: finish n (r + m))
  | 0, _ => by simp [storeParams]
  | m + 1, r => by
    rw [storeParams, storeParams_snoc n m (r + 1), storeParams, show r + 1 + m = r + (m + 1) by omega]; simp

theorem frameText {n : Nat} (h : n ≤ 4096) : toString (BitVec.toInt (BitVec.ofNat 64 (16 * n))) = toString (16 * n) := by
  rw [show (BitVec.ofNat 64 (16 * n)) = BitVec.ofInt 64 ((16 * n : Nat) : Int) from (BitVec.ofInt_natCast ..).symm,
    constText ⟨by omega, by omega⟩]; rfl

/-- The lines of the first `i` instructions. -/
def codeL (n k : Nat) (c : List CInstr) (i : Nat) : List Line :=
  (c.zipIdx.take i).flatMap fun (x, pc) => instrL n k pc x

theorem codeL_succ (n k : Nat) {c : List CInstr} {i : Nat} {x : CInstr} (h : c[i]? = some x) :
    codeL n k c (i + 1) = codeL n k c i ++ instrL n k i x := by
  simp [codeL, List.take_succ, List.getElem?_zipIdx, h]

section
variable {h0 h : Heap} {o fl k : Nat} {f : RawFunc} {L : List String}

attribute [local irreducible] Ok in
theorem emit_function_ok {as : List Nat} {fs : List RawFunc} (O : Out h0 o L h) (P : ProgIs h0 fl as fs)
    (hk : fs[k]? = some f) (D : HeadOk f) (B : BodyOk fs f) (hp : ∀ r ∈ f.code, r.op ≠ 18 ∧ InRange r.value) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_function" [.ref o, .ref fl, .int k] h) fun x =>
      ∃ b, x.1 = .bool b ∧ (b = true → f.params ≤ 6 ∧ Out h0 o (L ++ (funcL k (decodeFunc f)).map Line.text) x.2) := by
  refine ok_call_more (g := ccam_x64_emit_function) 4 rfl rfl (fun n hn => ?_) _
  have hn0 : 0 < n := by omega
  have hn1 : 1 ≤ n := by omega
  have hn2 : 2 ≤ n := by omega
  have hs : f.types.length ≤ 4096 := B.single.sizes.1
  have ho := O.lt
  have hk1 := (List.getElem?_eq_some_iff.1 hk).1
  have hk2 := P.length
  obtain ⟨f', q, hf', F0⟩ := P.at (i := k) ⟨by omega, by omega⟩
  rw [Int.toNat_ofNat] at hf' F0
  rw [hk] at hf'; cases hf'
  generalize ha : as.getD k 0 = a at F0
  have hx : ∀ L', getIndex (W h o L') (.ref fl) (.int k) = .ok (.ref a) := fun L' => by
    rw [index_map .ref 0 (((W_grows O.grows O.new L').list P.list)), if_pos ⟨by omega, by omega⟩, Int.toNat_ofNat, ha]
  have F : ∀ L', FuncIs (W h o L') a q f := fun L' => F0.grow (W_grows O.grows O.new L')
  rw [W_of O.lines]
  simp only [ccam_x64_emit_function]
  have hb : ((f.types.length : Int) * 16 + 15).tdiv 16 * 16 = ((16 * f.types.length : Nat) : Int) := by
    rw [Int.tdiv_eq_ediv_of_nonneg (by omega)]; omega
  run_ok [hx, (F _).tl, (F _).params, (F _).types, List.length_map, g_x64_max_arguments hn0, func_label_run hn1, line_run ho hn1,
    binop, prim, hb, natText]
  refine ⟨fun _ => ⟨false, rfl, fun h => by cases h⟩, fun h6 _ _ _ _ => ⟨fun hz => ?some, fun hz => ?none⟩⟩
  case' some =>
    generalize hL1 : L ++ [_] ++ [_] ++ [_] ++ [_] ++ [_] = L1
    replace hL1 : L1 = L ++ (Line.type k :: .label (.func k) :: (([.push .rbp, .mov (.reg .rbp) (.reg .rsp)] ++
      (if 0 < 16 * f.types.length then [.alu .sub (.reg .rsp) (.imm (BitVec.ofNat 64 (16 * f.types.length)))] else [])
        : List XInstr).map Line.code)).map Line.text := by
      rw [← hL1, if_pos (by omega)]
      lines_eq [frameText hs]
  case' none =>
    generalize hL1 : L ++ [_] ++ [_] ++ [_] ++ [_] = L1
    replace hL1 : L1 = L ++ (Line.type k :: .label (.func k) :: (([.push .rbp, .mov (.reg .rbp) (.reg .rsp)] ++
      (if 0 < 16 * f.types.length then [.alu .sub (.reg .rsp) (.imm (BitVec.ofNat 64 (16 * f.types.length)))] else [])
        : List XInstr).map Line.code)).map Line.text := by
      rw [← hL1, if_neg (by omega)]
      lines_eq []
  all_goals
    clear hz
    have hpn : f.params = (f.params.toNat : Int) := (Int.toNat_of_nonneg D.params.1).symm
    have hpl := D.params.2
    generalize f.params.toNat = m at hpn
    run_ok [W_append ho, W_length, new_read ho, new_set ho, List.nil_append, List.cons_append]
    have O2 := O.alloc [.list (regNames.map .str)]
    have G2 : ∀ L', Grows h0 (W (h ++ [.list (regNames.map .str)]) o L') := W_grows O2.grows O2.new
    have ho2 := O2.lt
    have hN : ∀ L', listOf (W (h ++ [.list (regNames.map .str)]) o L')[h.length]? = .ok (regNames.map .str) :=
      fun L' => new_read ho _ L'
    simp only [regNames, List.map_cons, List.map_nil] at O2 G2 ho2 hN
    generalize h ++ [_] = H at O2 G2 ho2 hN ⊢
    generalize h.length = ar at hN ⊢
    have F2 : ∀ L', FuncIs (W H o L') a q f := fun L' => F0.grow (G2 L')
    let env : Env := [("argument_registers", .ref ar), ("frame_bytes", .int (16 * f.types.length : Nat)), ("fn", .ref a),
      ("output", .ref o), ("functions", .ref fl), ("function_index", .int k)]
    refine ok_loop (fun e h' => ∃ i : Nat, i ≤ f.types.length ∧ e = ("r", .int i) :: env ∧
      h' = W H o (L1 ++ ((clearFlags f.types.length 0 i).map Line.code).map Line.text)) ?_ _ _ _
      ⟨0, by omega, rfl, by simp [clearFlags]⟩
    rintro _ _ ⟨i, hi, rfl, rfl⟩
    simp only [env]
    run_ok [(F2 _).tl, (F2 _).types, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
    refine ⟨fun h1 => ?_, fun h1 => ?_⟩
    · obtain rfl : i = f.types.length := by omega
      generalize hL2 : L1 ++ List.map Line.text _ = L2
      refine ok_loop (fun e h' => ∃ i : Nat, i ≤ m ∧ e = ("p", .int i) :: env ∧
        h' = W H o (L2 ++ ((storeParams f.types.length 0 i).map Line.code).map Line.text)) ?_ _ _ _
        ⟨0, by omega, rfl, by simp [storeParams]⟩
      rintro _ _ ⟨i, hi, rfl, rfl⟩
      simp only [env]
      run_ok [(F2 _).params, hpn, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
      refine ⟨fun h1 => ?_, fun h1 => ?_⟩
      · obtain rfl : i = m := by omega
        generalize hL3 : L2 ++ List.map Line.text _ = L3
        have hc : (decodeFunc f).code.length = f.code.length := by simp [decodeFunc]
        refine ok_loop (fun e h' => ∃ i : Nat, i ≤ f.code.length ∧ e = ("i", .int i) :: env ∧
          Out h0 o (L3 ++ (codeL f.types.length k (decodeFunc f).code i).map Line.text) h') ?_ _ _ _
          ⟨0, by omega, rfl, O2.write (by simp [codeL])⟩
        rintro _ h' ⟨j, hj, rfl, O3⟩
        simp only [env]
        have F3 := F0.grow O3.grows
        have hl3 := F3.code.length
        run_ok [F3.il, F3.code.list, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
        refine ⟨fun h1 => ⟨true, rfl, fun _ => ⟨by omega, ?_⟩⟩, fun h1 => ?_⟩
        · obtain rfl : j = f.code.length := by omega
          have : L3 ++ (codeL f.types.length k (decodeFunc f).code f.code.length).map Line.text =
              L ++ (funcL k (decodeFunc f)).map Line.text := by
            have h7 : (decodeFunc f).regTypes.length = f.types.length := by simp [decodeFunc]
            have h8 : (decodeFunc f).paramCount = i := by simp [decodeFunc, hpn]
            rw [← hL3, ← hL2, hL1, codeL, List.take_of_length_le (by simp [hc])]
            simp only [funcL, prologue, h7, h8, List.map_append, List.map_cons, List.append_assoc, List.cons_append]
          exact this ▸ O3
        · have h2 : j < f.code.length := by omega
          have h3 := List.getElem?_eq_getElem h2
          have B4 := hp _ (List.getElem_mem h2)
          have h5 : (decodeFunc f).code[j]? = some (decodeInstr f.sites j f.code[j]) := by
            simp only [decodeFunc, List.getElem?_mapIdx, h3, Option.map_some']
          rw [ok_seq]
          refine (emit_instruction_ok ⟨O3, F0, h3, hs⟩ P B B4.1 B4.2 n).mono ?_
          rintro ⟨_, h9⟩ ⟨b, rfl, hb9⟩
          cases b with
          | false => run_ok []; exact ⟨false, rfl, fun h => by cases h⟩
          | true =>
            run_ok []
            refine fun _ => ⟨j + 1, by omega, rfl, ?_⟩
            rw [codeL_succ _ _ h5, List.map_append, ← List.append_assoc]
            exact hb9 rfl
      · have hi4 : i < 4096 := by omega
        have e2 : ∀ L', getIndex (W H o L') (.ref ar) (.int i) = .ok (.str (regText (argReg i))) := fun L' => by
          rw [index_map (l := regNames) .str "" (hN L'), if_pos ⟨by omega, by simp [regNames]; omega⟩, Int.toNat_ofNat,
            regNames_at (by omega)]
        run_ok [e2, (F2 _).tl, (F2 _).types, List.length_map, mark_run ho2 hn2 hi4 hs, line_run ho2 hn1, slot_run hn1 hi4, binop]
        refine fun _ => ⟨i + 1, by omega, rfl, ?_⟩
        rw [storeParams_snoc]
        lines_eq [Nat.zero_add]
    · have hi4 : i < 4096 := by omega
      run_ok [(F2 _).tl, (F2 _).types, List.length_map, init_slot_run hn1 hi4 hs, line_run ho2 hn1, binop]
      refine fun _ => ⟨i + 1, by omega, rfl, ?_⟩
      rw [clearFlags_snoc]
      lines_eq [Nat.zero_add]
end

end CapstanVerification.Source
