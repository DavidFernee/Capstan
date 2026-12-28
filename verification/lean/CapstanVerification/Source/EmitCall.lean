import CapstanVerification.Source.EmitInstr

/-!
The call instruction: finding its call site, and loading the arguments into registers.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Ccam (InRange)

theorem find_site_ok {h : Heap} {a pc : Nat} {q : Places} {f : RawFunc} {s : RawSite} (I : FuncIs h a q f)
    (hs : f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s) (n : Nat) :
    Ok (callN program n "ccam_x64_find_call_site" [.ref a, .int pc] h) fun x =>
      x.2 = h ∧ ∃ b, x.1 = .ref b ∧ ∀ h', FuncIs h' a q f → SiteIs h' b s := by
  refine ok_call (g := ccam_x64_find_call_site) rfl rfl (fun n => ?_) n
  simp only [ccam_x64_find_call_site]
  run_ok []
  refine ok_loop (fun e h' => h' = h ∧ ∃ i : Nat, e = [("i", .int i), ("fn", .ref a), ("instruction_index", .int pc)] ∧
    ∀ (j : Nat) s, j < i → f.sites[j]? = some s → s.pc ≠ pc) ?_ _ _ _ ⟨rfl, 0, rfl, by omega⟩
  rintro _ h' ⟨e, i, rfl, hi⟩
  cases e
  run_ok [I.sl, I.sites, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
  refine ⟨fun h1 => ?_, fun h1 => ?_⟩
  · exfalso
    obtain ⟨j, hj⟩ := List.getElem?_of_mem (List.mem_of_find?_eq_some hs)
    have hp := List.find?_some hs
    have := (List.getElem?_eq_some_iff.1 hj).1
    have := I.count
    exact hi j s (by omega) hj (by simpa using hp)
  · have h2 : i < q.ss.length := by omega
    obtain ⟨t, ht, S⟩ := I.siteAt h2
    have hx := index_map .ref 0 I.sites i
    rw [if_pos (by omega), Int.toNat_ofNat] at hx
    run_ok [I.sl, hx, S.pc]
    refine ⟨fun h3 => ?_, fun h3 => ?_⟩
    · refine ⟨_, rfl, ?_⟩
      have : f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some t := by
        obtain ⟨hl, he⟩ := List.getElem?_eq_some_iff.1 ht
        rw [List.find?_eq_some_iff_getElem]
        refine ⟨by simpa using h3, i, hl, he, fun j hj => ?_⟩
        simpa using hi j _ hj (List.getElem?_eq_getElem (by omega))
      rw [this] at hs; cases hs
      exact fun h' I' => I'.site i _ _ (by simp [h2]) ht
    · refine fun _ => ⟨i + 1, rfl, fun j s' hj hs' => ?_⟩
      rcases Nat.lt_succ_iff_lt_or_eq.1 hj with h4 | rfl
      · exact hi j s' h4 hs'
      · rw [ht] at hs'; cases hs'; exact h3

theorem W_append {H : Heap} {o : Nat} (ho : o < H.length) (L : List String) (l : Heap) :
    W H o L ++ l = W (H ++ l) o L := by simp [W, List.set_append_left, ho]

section
variable {h : Heap} {o : Nat} (ho : o < h.length)
include ho

theorem new_read (xs : List Val) (L : List String) : listOf (W (h ++ [.list xs]) o L)[h.length]? = .ok xs := by
  rw [W_ne (by omega)]; simp [listOf]

theorem new_set (x y : Obj) (L : List String) : (W (h ++ [x]) o L).set h.length y = W (h ++ [y]) o L := by
  rw [W, List.set_comm _ _ (by omega)]; simp [W]
end

def regNames : List String := ["%rdi", "%rsi", "%rdx", "%rcx", "%r8", "%r9"]

theorem regNames_at {i : Nat} (hi : i < 6) : regNames.getD i "" = regText (argReg i) := by
  match i, hi with
  | 0, _ | 1, _ | 2, _ | 3, _ | 4, _ | 5, _ => rfl

theorem loadArgsL_snoc (n : Nat) (a : Nat) : ∀ (as : List Nat) (k : Nat), loadArgsL n k (as ++ [a]) =
    loadArgsL n k as ++ (checkL n a ++ [.code (.mov (.reg (argReg (k + as.length))) (valSlot a))])
  | [], k => by simp [loadArgsL]
  | b :: as, k => by
    simp only [List.cons_append, loadArgsL, loadArgsL_snoc n a as (k + 1), List.append_assoc, List.length_cons,
      show k + 1 + as.length = k + (as.length + 1) by omega]

theorem g_x64_max_arguments {n : Nat} (hn : 0 < n) : globVal program n "CCAM_X64_MAX_ARGUMENTS" = .ok (.int 6) :=
  glob_int rfl hn

theorem Out.alloc {h0 h : Heap} {o : Nat} {L : List String} (H : Out h0 o L h) (l : Heap) : Out h0 o L (h ++ l) :=
  ⟨H.grows.put l, H.new, holds_append H.lines l⟩

section
variable {h0 h : Heap} {o fl a k pc : Nat} {q : Places} {f : RawFunc} {r : RawInstr} {L : List String}

attribute [local irreducible] Ok in
theorem emit_call {as : List Nat} {fs : List RawFunc} {s : RawSite} (I : Instr' h0 h o a q f r L pc) (op : r.op = 17)
    (P : ProgIs h0 fl as fs) (G : SiteGood fs f s)
    (hs : f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s)
    (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (decodeSite s)).map Line.text)) := by
  have hsm := I.small
  emit_run I [op]
  generalize hL1 : L ++ [(Lab.instr k pc).text ++ ":" ++ "\n"] ++ ["    movq cap_steps(%rip), %rax" ++ "\n"] ++
    ["    cmpq cap_max_steps(%rip), %rax" ++ "\n"] ++ ["    jae .Lcap_trap_step_limit" ++ "\n"] ++
    ["    addq $1, %rax" ++ "\n"] ++ ["    movq %rax, cap_steps(%rip)" ++ "\n"] = L1
  rw [ok_seq]
  refine (find_site_ok (I.fn _) hs _).mono ?_
  rintro ⟨_, _⟩ ⟨rfl, b, rfl, S⟩
  have S0 := S h0 I.func
  have G1 : ∀ L', Grows h0 (W h o L') := W_grows I.out.grows I.out.new
  obtain ⟨al, hal, hA⟩ := S0.args
  have hfl := (G1 L1).list P.list
  run_ok [(S0.grow (G1 _)).pc, (S0.grow (G1 _)).callee, (G1 _).field hal, (G1 _).list hA, hfl, List.length_map, g_x64_max_arguments hn0]
  have hF : ∀ st, Emits h0 o (L ++ List.map Line.text (instrL f.types.length k pc (decodeSite s))) (.bool false, st) :=
    fun _ => ⟨false, rfl, fun h => by cases h⟩
  refine ⟨fun _ => hF _, fun _ => ⟨fun _ => hF _, fun _ => ?_⟩⟩
  run_ok [W_append I.out.lt, W_length, new_read I.out.lt, new_set I.out.lt, List.length_map, List.nil_append, List.cons_append]
  refine ⟨fun _ => hF _, fun _ => ⟨fun _ => hF _, fun h6 => ?_⟩⟩
  have O2 := I.out.alloc [.list (regNames.map .str)]
  have G2 : ∀ L', Grows h0 (W (h ++ [.list (regNames.map .str)]) o L') := W_grows O2.grows O2.new
  have ho2 := O2.lt
  have hN : ∀ L', listOf (W (h ++ [.list (regNames.map .str)]) o L')[h.length]? = .ok (regNames.map .str) :=
    fun L' => new_read I.out.lt _ L'
  simp only [regNames, List.map_cons, List.map_nil] at O2 G2 ho2 hN
  generalize h ++ [_] = H at O2 G2 ho2 hN ⊢
  generalize h.length = ar at hN ⊢
  refine ok_loop (fun e h' => ∃ i : Nat, i ≤ s.args.length ∧ e = [("a", .int i), ("argument_registers", .ref ar), ("site", .ref b),
    ("here", .str (Lab.instr k pc).text), ("instruction", .ref (q.as.getD pc 0)),
    ("output", .ref o), ("functions", .ref fl), ("fn", .ref a), ("function_index", .int k),
    ("instruction_index", .int pc)] ∧
    h' = W H o (L1 ++ (loadArgsL f.types.length 0 ((s.args.map Int.toNat).take i)).map Line.text)) ?_ _ _ _
    ⟨0, by omega, rfl, by simp [loadArgsL]⟩
  rintro _ _ ⟨i, hi, rfl, rfl⟩
  run_ok [(G2 _).field hal, (G2 _).list hA, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
  obtain ⟨g, hg, hga, hT, hv, hd⟩ := G.callee.2
  have hcal : s.callee = (s.callee.toNat : Int) := by omega
  refine ⟨fun h1 => ?_, fun h1 => ?_⟩
  · have hi : i = s.args.length := by omega
    subst hi
    have e3 : ∀ L', fieldOf (W H o L')[b]? "callee_index" = .ok (.int s.callee.toNat) := fun L' => by
      rw [← hcal]; exact (G2 L').field S0.callee
    have e4 : (s.args.map Int.toNat).take s.args.length = s.args.map Int.toNat := List.take_of_length_le (by simp)
    have F2 : ∀ L', FuncIs (W H o L') a q f := fun L' => I.func.grow (G2 L')
    cases hh : s.has with
    | false =>
      run_ok [line_run ho2 hn1, func_label_run hn1, e3, (S0.grow (G2 _)).has, hh, binop]
      refine ⟨true, rfl, fun _ => O2.write ?_⟩
      rw [e4, ← hL1]
      lines_eq [decodeSite, hh, storeResultL, storeResult]
      try rfl
    | true =>
      have : ¬g.ret = 3 := fun e => by rw [hv e] at hh; cases hh
      obtain ⟨d, hd1, hd2⟩ := (hd this).2.nat
      have hd4 : d < 4096 := by omega
      have e5 : ∀ L', fieldOf (W H o L')[b]? "destination_register" = .ok (.int d) := fun L' => by
        rw [← hd1]; exact (G2 L').field S0.dst
      run_ok [line_run ho2 hn1, func_label_run hn1, e3, (S0.grow (G2 _)).has, hh, binop, e5, slot_run hn1 hd4,
        mark_run ho2 hn2 hd4 hsm, (F2 _).tl, (F2 _).types, List.length_map]
      refine ⟨true, rfl, fun _ => O2.write ?_⟩
      rw [e4, ← hL1]
      lines_eq [decodeSite, hh, if_true, hd1, Int.toNat_ofNat, storeResultL, storeResult]
      try rfl
  · have h2 : i < s.args.length := by omega
    obtain ⟨t, ht, -⟩ := hT i _ (List.getElem?_eq_getElem h2)
    obtain ⟨x, hx, hxl⟩ := ht.nat
    have hx4 : x < 4096 := by omega
    have e1 : ∀ L', getIndex (W H o L') (.ref al) (.int i) = .ok (.int x) := fun L' => by
      rw [index_map .int 0 ((G2 L').list hA), if_pos (by omega), Int.toNat_ofNat, List.getD_eq_getElem?_getD,
        List.getElem?_eq_getElem h2, ← hx]; rfl
    have e2 : ∀ L', getIndex (W H o L') (.ref ar) (.int i) = .ok (.str (regText (argReg i))) := fun L' => by
      rw [index_map (l := regNames) .str "" (hN L'), if_pos ⟨by omega, by simp [regNames]; omega⟩, Int.toNat_ofNat, regNames_at (by omega)]
    have F2 : ∀ L', FuncIs (W H o L') a q f := fun L' => I.func.grow (G2 L')
    run_ok [(G2 _).field hal, e1, e2, (F2 _).tl, (F2 _).types, List.length_map, check_run ho2 hn2 hx4 hsm, line_run ho2 hn1, slot_run hn1 hx4, binop]
    refine fun _ => ⟨i + 1, by omega, rfl, ?_⟩
    have : (s.args.map Int.toNat).take (i + 1) = (s.args.map Int.toNat).take i ++ [x] := by
      rw [List.take_succ, List.getElem?_map, List.getElem?_eq_getElem h2, hx]; rfl
    rw [this, loadArgsL_snoc]
    simp only [List.length_take, List.length_map, Nat.min_eq_left (Nat.le_of_lt h2), Nat.zero_add, List.map_append,
      List.map_cons, List.map_nil, List.append_assoc]
    text_simp []

/-- **One instruction.** If the emitter says it has emitted the instruction, it wrote the lines of the instruction that
the record stands for. -/
theorem emit_instruction_ok {as : List Nat} {fs : List RawFunc} (I : Instr' h0 h o a q f r L pc)
    (P : ProgIs h0 fl as fs) (B : BodyOk fs f) (h18 : r.op ≠ 18) (hv : InRange r.value) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_instruction" [.ref o, .ref fl, .ref a, .int k, .int pc] h)
      (Emits h0 o (L ++ (instrL f.types.length k pc (decodeInstr f.sites pc r)).map Line.text)) := by
  have hm := List.mem_of_getElem? I.here
  by_cases h17 : r.op = 17
  · obtain ⟨s, hs, hpc⟩ := B.sites.all pc r I.here h17
    have hfind : ∃ s', f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s' := by
      rw [← Option.isSome_iff_exists, List.find?_isSome]; exact ⟨s, hs, by simpa using hpc⟩
    obtain ⟨s', hs'⟩ := hfind
    simp only [decodeInstr, h17, Int.reduceEq, if_false, if_true, hs']
    exact emit_call I h17 P (B.sites.good s' (List.mem_of_find?_eq_some hs')) hs' n
  · have G := B.single.instrs r.static (List.mem_map_of_mem hm)
    rw [RawInstr.static, if_neg h17, List.length_map] at G
    rcases G with h | ⟨h, h1⟩ | ⟨h, h1⟩ | ⟨h, t, h1, h2⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2⟩ | ⟨h, h1, h2⟩ |
      ⟨h, h1, h2, h3⟩ | ⟨h, t, h1, h2, h3, h4⟩ | ⟨h, h1⟩ | ⟨h, h1⟩
    · exact absurd h h18
    · obtain ⟨d, e1, b1⟩ := h1.nat
      simp only [decodeInstr, h, e1]; exact emit_constI I h e1 b1 hv n
    · obtain ⟨d, e1, b1⟩ := h1.nat
      simp only [decodeInstr, h, e1]; exact emit_constB I h e1 b1 n
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨e, e2, b2⟩ := h2.nat
      simp only [decodeInstr, h, e1, e2]
      first | exact emit_move I h e1 b1 e2 b2 n | exact emit_move I h e2 b2 e1 b1 n
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨l, e2, b2⟩ := h2.nat
      obtain ⟨u, e3, b3⟩ := h3.nat
      rcases h with h | h | h | h | h <;> simp only [decodeInstr, h, e1, e2, e3]
      · exact emit_add I h e1 b1 e2 b2 e3 b3 n
      · exact emit_sub I h e1 b1 e2 b2 e3 b3 n
      · exact emit_mul I h e1 b1 e2 b2 e3 b3 n
      · exact emit_div I h e1 b1 e2 b2 e3 b3 n
      · exact emit_rem I h e1 b1 e2 b2 e3 b3 n
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨l, e2, b2⟩ := h2.nat
      obtain ⟨u, e3, b3⟩ := h3.nat
      rcases h with h | h <;> simp only [decodeInstr, h, e1, e2, e3]
      · exact emit_eq I h e1 b1 e2 b2 e3 b3 n
      · exact emit_lt I h e1 b1 e2 b2 e3 b3 n
    · obtain ⟨d, e1, b1⟩ := h1.nat
      obtain ⟨l, e2, b2⟩ := h2.nat
      simp only [decodeInstr, h, e1, e2]; exact emit_not I h e1 b1 e2 b2 n
    · have e : r.target = (r.target.toNat : Int) := by omega
      simp only [decodeInstr, h]; exact emit_jump I h e n
    · obtain ⟨l, e1, b1⟩ := h1.nat
      simp only [decodeInstr, h, e1]
      exact emit_branch I h e1 b1 (Int.toNat_of_nonneg h2.1).symm (Int.toNat_of_nonneg h3.1).symm n
    · obtain ⟨l, e1, b1⟩ := h1.nat
      simp only [decodeInstr, h, e1]; exact emit_ret I h e1 b1 n
    · simp only [decodeInstr, h]; exact emit_retVoid I h n
    · simp only [decodeInstr, h]; exact emit_trap I h n
end

end CapstanVerification.Source
