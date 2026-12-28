import CapstanVerification.Source.Copies

/-!
`ccam_call_machine_create` returns a machine only for a valid program, and that machine stands for the
model's first state.
-/

namespace CapstanVerification.Source

open CapstanVerification (Ty)
open Evaluator Compiler.Ccam

/-! ### The registers of the first frame -/

theorem registers_made {ts : List Ty} {tl : Nat} {h : Heap}
    (ht : listOf h[tl]? = .ok (ts.map fun t => .int (tyCode t))) (n : Nat) :
    Ok (callN program n "ccam_registers_create" [.ref tl] h) fun x =>
      ∃ a, x = (.ref a, newRegs h ts ts.length ++ [.struct "CCAMRegisterFileResult"
        [("ok", .bool true), ("registers", .ref h.length), ("error", .str "")]]) ∧ a = (newRegs h ts ts.length).length := by
  refine ok_call (g := ccam_registers_create) rfl rfl (fun n => ?_) n
  simp only [ccam_registers_create]
  run_ok []
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · simp only [loopN, iter, ok_error]
  have at' : ∀ {h'} (_ : listOf h'[tl]? = .ok (ts.map fun t => .int (tyCode t))) {i : Nat} (_ : i < ts.length),
      ∃ t, ts[i]? = some t ∧ getIndex h' (.ref tl) (.int i) = .ok (.int (tyCode t)) := @fun _ e _ hi =>
    ⟨_, List.getElem?_eq_getElem hi, types_at (listOf_ok e) (List.getElem?_eq_getElem hi)⟩
  refine ok_loop (fun e h' => h' = h ∧ ∃ i : Nat, e = [("i", .int i), ("types", .ref tl)]) ?_ _ _ _ ⟨rfl, 0, rfl⟩
  rintro _ h ⟨rfl, i, rfl⟩
  run_ok [Val.bool.injEq, decide_eq_false_iff_not, ht, List.length_map]
  refine ⟨fun _ => ?_, fun h1 => ?_⟩
  · refine ok_loop (fun e h' => ∃ i : Nat, i ≤ ts.length ∧ h' = newRegs h ts i ∧
      e = [("i", .int i), ("registers", .ref h.length), ("types", .ref tl)]) ?_ _ _ _ ⟨0, by omega, by simp [newRegs], rfl⟩
    rintro _ _ ⟨i, hi, rfl, rfl⟩
    have ht' : listOf (newRegs h ts i)[tl]? = .ok (ts.map fun t => .int (tyCode t)) := (grows_append _ _).list ht
    run_ok [Val.bool.injEq, decide_eq_false_iff_not, ht', List.length_map]
    refine ⟨fun h1 => ?_, fun h1 => ?_⟩
    · obtain rfl : i = ts.length := by omega
      exact ⟨_, rfl, rfl⟩
    · obtain ⟨t, e1, e2⟩ := at' ht' (i := i) (by omega)
      run_ok [e2, holds_append (newRegs_list h ts i)]
      refine fun _ => ⟨i + 1, by omega, ?_, rfl⟩
      rw [← newRegs_succ h ts i t e1, newRegs_length h ts i hi]
      rfl
  · obtain ⟨t, e1, e2⟩ := at' ht (i := i) (by omega)
    have := tyCode_ok t
    run_ok [e2, g_type_int hn, g_type_bool hn]
    exact ⟨fun h1 => ⟨fun h2 => absurd ⟨h1, h2⟩ this, fun _ _ => ⟨_, rfl⟩⟩, fun _ _ => ⟨_, rfl⟩⟩

/-! ### The table that finds the call sites -/

/-- The row of the function `f`: at a call instruction, the number of its call site. -/
def RowOk (f : RawFunc) (row : List Int) : Prop := row.length = f.code.length ∧
  ∀ (k : Nat) s, f.sites[k]? = some s → row[s.pc.toNat]? = some (k : Int)

/-! ### From the records to the model's program -/

theorem instr_fields_raw {sites : List RawSite} {pc : Nat} {r : RawInstr} {ts rt len} (b : Nat)
    (G : InstrGood ts rt len r.static) (h18 : r.op ≠ 18) (hs : r.op = 17 → ∃ s ∈ sites, s.pc = pc) :
    ∃ fs, instrObj r b = .struct "CCAMInstruction" fs ∧ InstrFields fs (decodeInstr sites pc r) := by
  refine ⟨_, rfl, ?_⟩
  by_cases h17 : r.op = 17
  · obtain ⟨s, hs, hpc⟩ := hs h17
    have hfind : ∃ s', sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) = some s' := by
      rw [← Option.isSome_iff_exists, List.find?_isSome]; exact ⟨s, hs, by simpa using hpc⟩
    obtain ⟨s', hs'⟩ := hfind
    simp only [decodeInstr, h17, Int.reduceEq, if_false, if_true, hs']
    simp [decodeSite, InstrFields, get]
  · rw [RawInstr.static, if_neg h17] at G
    have nn : ∀ {t e}, HasTy ts t e → ((t.toNat : Nat) : Int) = t := fun h => Int.toNat_of_nonneg h.1
    have n0 : ∀ {t : Int}, 0 ≤ t → ((t.toNat : Nat) : Int) = t := Int.toNat_of_nonneg
    rcases G with h | ⟨h, h1⟩ | ⟨h, h1⟩ | ⟨h, t, h1, h2⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2, h3⟩ | ⟨h, h1, h2⟩ | ⟨h, h1, h2⟩ |
      ⟨h, h1, h2, h3⟩ | ⟨h, t, h1, h2, h3, h4⟩ | ⟨h, h1⟩ | ⟨h, h1⟩
    · exact absurd h h18
    · simp [decodeInstr, InstrFields, get, h, nn h1]
    · simp [decodeInstr, InstrFields, get, h, nn h1]
    · simp [decodeInstr, InstrFields, get, h, nn h1, nn h2]
    · rcases h with h | h | h | h | h <;> simp [decodeInstr, InstrFields, get, h, nn h1, nn h2, nn h3]
    · rcases h with h | h <;> simp [decodeInstr, InstrFields, get, h, nn h1, nn h2, nn h3]
    · simp [decodeInstr, InstrFields, get, h, nn h1, nn h2]
    · simp [decodeInstr, InstrFields, get, h, n0 h1]
    · simp [decodeInstr, InstrFields, get, h, nn h1, n0 h2.1, n0 h3.1]
    · simp [decodeInstr, InstrFields, get, h, nn h1]
    · simp [decodeInstr, InstrFields, get, h]
    · simp [decodeInstr, InstrFields, get, h]

theorem type_codes {ts : List Int} (H : ∀ t ∈ ts, t = 1 ∨ t = 2) :
    ts.map Val.int = (ts.map tyOf).map fun t => .int (tyCode t) := by
  rw [List.map_map]
  refine List.map_congr_left fun t ht => ?_
  rcases H t ht with rfl | rfl <;> rfl

theorem call_op {sites : List RawSite} {pc : Nat} {r : RawInstr} {dst callee args}
    (h : decodeInstr sites pc r = .call dst callee args) : r.op = 17 := by
  by_cases h17 : r.op = 17
  · exact h17
  refine absurd h ?_
  have ite : ∀ {p : Prop} [Decidable p] {a b x : Instr}, a ≠ x → b ≠ x → (if p then a else b) ≠ x := by
    intro p _ a b x ha hb; by_cases hp : p
    · rw [if_pos hp]; exact ha
    · rw [if_neg hp]; exact hb
  unfold decodeInstr
  rw [if_neg h17]
  repeat' refine ite ?_ ?_
  all_goals exact nofun

/-- The function that a copy and its row stand for, in a heap whose next object will be the list of frames. -/
theorem func_at {fs : List RawFunc} {f : RawFunc} {h : Heap} {d a rt ci cs lk : Nat} {is ss : List Nat} {row : List Int}
    (hp : Plain fs) (hf : f ∈ fs) (B : BodyOk fs f) (C : FuncCopy d h a rt ci cs is ss f)
    (hr : h[lk]? = some (.list (row.map .int))) (R : RowOk f row)
    (small : (f.code.length : Int) ≤ intMax ∧ (f.types.length : Int) ≤ intMax) :
    FuncAt h h.length a lk rt ci cs f.params (row.map .int) (ss.map .ref) (decodeFunc f) where
  obj := by
    rw [C.obj]
    rcases B.single.ret with e | e | e <;> simp [decodeFunc, retOf, retCode, e]
  types := by rw [C.types, type_codes B.single.types]; rfl
  code := by
    refine ⟨is, C.code, by simp [decodeFunc, C.codeLength], fun k b i hb hi => ?_⟩
    obtain ⟨r, hr, rfl⟩ : ∃ r, f.code[k]? = some r ∧ decodeInstr f.sites k r = i := by simpa [decodeFunc] using hi
    obtain ⟨-, bb, e⟩ := C.instr k b r hb hr
    have hm := List.mem_of_getElem? hr
    obtain ⟨gs, h1, h2⟩ := instr_fields_raw bb (B.single.instrs r.static (List.mem_map_of_mem hm)) (hp f hf r hm).1
      (fun h => B.sites.all k r hr h)
    exact ⟨gs, e.trans (congrArg some h1), h2⟩
  sites := C.sites
  row := hr
  call := fun pc dst callee args hc => by
    obtain ⟨r, hr, hd⟩ : ∃ r, f.code[pc]? = some r ∧ decodeInstr f.sites pc r = .call dst callee args := by
      simpa [decodeFunc] using hc
    have h17 : r.op = 17 := call_op hd
    simp only [decodeInstr, h17, Int.reduceEq, if_false, if_true] at hd
    cases hs : f.sites.find? (fun s : RawSite => decide (s.pc = (pc : Int))) with
    | none => rw [hs] at hd; cases hd
    | some s =>
      rw [hs] at hd
      have hpc : s.pc = pc := by simpa using List.find?_some hs
      obtain ⟨k, hk⟩ := List.mem_iff_getElem?.1 (List.mem_of_find?_eq_some hs)
      obtain ⟨sa, hsa⟩ : ∃ sa, ss[k]? = some sa :=
        ⟨_, List.getElem?_eq_getElem (C.siteLength ▸ (List.getElem?_eq_some_iff.1 hk).1)⟩
      obtain ⟨-, ar, -, e1, e2⟩ := C.site k sa s hsa hk
      have good := B.sites.good s (List.mem_of_getElem? hk)
      obtain ⟨g, -, ha, hT, h1, h2⟩ := good.callee.2
      have e3 := R.2 k s hk
      rw [hpc, Int.toNat_ofNat] at e3
      refine ⟨k, sa, by simp [e3], by simp [hsa], s.pc, s.dst, ar, ?_, ?_, by have := lt_of_holds e2; omega, ?_⟩
      · simp only [decodeSite, Instr.call.injEq] at hd
        obtain ⟨hd1, hd2, -⟩ := hd
        rw [e1, ← hd1, ← hd2, Int.toNat_of_nonneg good.callee.1]
        cases s.has <;> rfl
      · simp only [decodeSite, Instr.call.injEq] at hd
        obtain ⟨hd1, -, -⟩ := hd
        rintro d rfl
        by_cases h3 : g.ret = 3
        · rw [h1 h3] at hd1; cases hd1
        · obtain ⟨h4, h5⟩ := h2 h3
          rw [h4] at hd1
          have := h5.1
          simp at hd1; omega
      · simp only [decodeSite, Instr.call.injEq] at hd
        obtain ⟨-, -, rfl⟩ := hd
        rw [e2, List.map_map]
        congr 2
        refine List.map_congr_left fun x hx => ?_
        obtain ⟨j, hj⟩ := List.mem_iff_getElem?.1 hx
        obtain ⟨t, h3, -⟩ := hT j x hj
        simp [Int.toNat_of_nonneg h3.1]
  others := by
    have := lt_of_holds C.types; have := lt_of_holds C.code; have := lt_of_holds C.sites; have := lt_of_holds hr
    omega
  small := by simpa [decodeFunc] using small

/-! ### The machine -/

theorem manager_made {h : Heap} (r c : Int) (n : Nat) :
    Ok (callN program n "ccam_mem_manager" [.int r, .int c] h) fun x => x = (.ref (h.length + 1),
      h ++ [.list [], .struct "CCAMMemManager" [("regions", .ref h.length), ("next_identity", .int 1),
        ("live_regions", .int 0), ("live_capacity", .int 0), ("max_regions", .int r), ("max_capacity", .int c)]]) := by
  refine ok_call (g := ccam_mem_manager) rfl rfl (fun n => ?_) n
  simp only [ccam_mem_manager]
  run_ok []
  simp

theorem empty_machine {h : Heap} (n : Nat) :
    Ok (callN program n "ccam_empty_call_machine" [] h) fun x => ∃ a, x.1 = .ref a ∧ Grows h x.2 := by
  refine ok_call (g := ccam_empty_call_machine) rfl rfl (fun n => ?_) n
  simp only [ccam_empty_call_machine]
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · run_ok [globVal, ok_seq]
  run_ok [glob_int (x := "CCAM_MEM_MAX_REGIONS") rfl hn, glob_int (x := "CCAM_MEM_MAX_BYTES") rfl hn, ok_seq]
  refine (manager_made 8 4096 n).mono ?_
  rintro _ rfl
  run_ok []
  refine ⟨_, rfl, ?_⟩
  repeat' first | exact Grows.refl _ | refine Grows.put ?_ _

/-- The machine at `m` is ready to run the model's program `P` under `lim`. -/
def Ready0 (h : Heap) (m : Nat) (P : Compiler.Ccam.Program) (lim : Limits) : Prop :=
  ∃ M A as rl next maxR maxC, Rep h m M P lim (init P) A as rl next maxR maxC

/-- What `ccam_call_machine_create` returns. -/
def Made (h0 : Heap) (fs : List RawFunc) (entry steps depth : Int) (x : Val × Heap) : Prop :=
  ∃ a ok m, x.1 = .ref a ∧ Grows h0 x.2 ∧ fieldOf x.2[a]? "ok" = .ok (.bool ok) ∧ fieldOf x.2[a]? "machine" = .ok (.ref m) ∧
    (ok = true → ProgOk fs entry ∧ (0 ≤ steps ∧ 1 ≤ depth) ∧
      Ready0 x.2 m (decode fs entry) { maxSteps := steps.toNat, maxDepth := depth.toNat })

theorem made_error {h0 h : Heap} (G : Grows h0 h) {fs entry steps depth} (m : Nat) (e : Val) :
    Made h0 fs entry steps depth (.ref h.length, h ++ [.struct "CCAMCallMachineCreateResult"
      [("ok", .bool false), ("machine", .ref m), ("error", e)]]) :=
  ⟨_, false, m, rfl, G.put _, by rw [holds_new]; rfl, by rw [holds_new]; rfl, nofun⟩

attribute [local irreducible] Ok in
theorem create_budget_ok {fl : Nat} {fas : List Nat} {fs : List RawFunc} {entry steps depth out : Int} {h : Heap}
    (P : ProgIs h fl fas fs) (hp : Plain fs) (n : Nat) :
    Ok (callN program n "ccam_call_machine_create_with_output_budget"
      [.ref fl, .int entry, .int steps, .int depth, .int out] h) (Made h fs entry steps depth) := by
  refine ok_call (g := ccam_call_machine_create_with_output_budget) rfl rfl (fun n => ?_) n
  simp only [ccam_call_machine_create_with_output_budget]
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · simp only [execs_cons, exec_ite, evalE, globVal, ok_andThen]
    run_ok [callN_zero, ok_seq]
  have fail : ∀ {h'} (G : Grows h h') (e : Val) (env : Env), Ok (do
      let x ← callN program n "ccam_empty_call_machine" [] h'
      Except.ok (Flow.ret (Val.ref (List.length x.snd)), env, x.snd ++ [Obj.struct "CCAMCallMachineCreateResult"
        [("ok", Val.bool false), ("machine", x.fst), ("error", e)]]))
      (fun x => ∃ v env, x = (.ret v, env, x.2.2) ∧ Made h fs entry steps depth (v, x.2.2)) := fun {h'} G e env => by
    rw [ok_seq]
    refine (empty_machine n).mono ?_
    rintro ⟨_, h1⟩ ⟨m, rfl, G1⟩
    rw [ok_ok]
    exact ⟨_, _, rfl, made_error (G.trans G1) m e⟩
  run_ok [g_max_output_bytes hn, or_one, g_max_steps hn, g_max_call_depth hn]
  refine ⟨fun _ => (fail (.refl h) _ _).mono ?_, fun _ => ⟨fun _ => (fail (.refl h) _ _).mono ?_, fun h1 =>
    ⟨fun _ => (fail (.refl h) _ _).mono ?_, fun h2 => ⟨fun _ => (fail (.refl h) _ _).mono ?_, fun h3 =>
    ⟨fun _ => (fail (.refl h) _ _).mono ?_, fun h4 => ?_⟩⟩⟩⟩⟩
  iterate 5 (rotate_left; rotate_right; (rintro ⟨_, _, h'⟩ ⟨v, env, h5, H⟩; cases h5; simpa only [goes_ret, left_eq, returned_ret] using H))
  have h1 : 0 ≤ steps ∧ steps ≤ 10000000 := by omega
  have h3 : 1 ≤ depth ∧ depth ≤ 256 := by omega
  rw [ok_seq]
  refine (multi_ok P n).mono ?_
  rintro ⟨_, h1⟩ ⟨va, vb, vs, rfl, G1, e1, S⟩
  simp only at G1 e1
  run_ok [e1, verdictObj]
  refine ⟨fun _ => ?_, fun hb => ?_⟩
  · rw [ok_seq]
    refine (empty_machine n).mono ?_
    rintro ⟨_, h2⟩ ⟨m, rfl, G2⟩
    have e2 := G2 _ _ e1
    run_ok [e2, verdictObj]
    exact made_error (G1.trans G2) m _
  have S := S (by simpa using hb)
  clear hb e1
  have P1 := P.grow G1
  let base : Env := [("validation", .ref va), ("functions", .ref fl), ("entry_function", .int entry),
    ("max_steps", .int steps), ("max_depth", .int depth), ("max_output_bytes", .int out)]
  refine copy_calls (rest := ("program", .ref h1.length) :: base) (h0 := h1) (a := fl) (as := fas)
    (Q := fun k H b => ∀ f, fs[k]? = some f → ∃ rt ci cs is ss, FuncCopy h1.length H b rt ci cs is ss f) rfl
    (fun i H' G' => by run_source [base]) P1.list rfl (by decide)
    (fun k b H' hk G' hl => ?_) (fun k b H' H'' K hQ f hf => ?_) (fun i h2 ps G2 e2 l2 Q2 => ?_) _
  · obtain ⟨f, hf⟩ : ∃ f, fs[k]? = some f := by
      have := (List.getElem?_eq_some_iff.1 hk).1
      exact ⟨_, List.getElem?_eq_getElem (P.length ▸ this)⟩
    obtain ⟨q, F⟩ := (P1.grow G').holds k b f hk hf
    refine (copy_function_ok hl F n).mono ?_
    rintro _ ⟨c, h4, h5, h6⟩
    exact ⟨c, h4, h5, fun f' hf' => by rw [hf] at hf'; cases hf'; exact h6⟩
  · obtain ⟨rt, ci, cs, is, ss, C⟩ := hQ f hf
    exact ⟨rt, ci, cs, is, ss, C.keep (Nat.le_refl _) K⟩
  have hl2 : ps.length = fs.length := l2.trans P.length
  obtain ⟨he, f, hf, hf1, hf2⟩ := S.entry
  have he' : 0 ≤ entry ∧ entry < ps.length := by have := (List.getElem?_eq_some_iff.1 hf).1; omega
  obtain ⟨pa, hpa⟩ : ∃ pa, ps[entry.toNat]? = some pa := ⟨_, List.getElem?_eq_getElem (by omega)⟩
  have hpa' : ps.getD entry.toNat 0 = pa := by rw [List.getD_eq_getElem?_getD, hpa]; rfl
  obtain ⟨rt, ci, cs, is, ss, C⟩ := Q2 _ _ hpa f hf
  have Bf := S.bodies f (List.mem_of_getElem? hf)
  have e2' : listOf h2[h1.length]? = .ok (ps.map .ref) := by rw [e2]; rfl
  run_ok [base, index_map .ref 0 e2', he', hpa', C.obj, ok_seq]
  refine (registers_made (ts := f.types.map tyOf) (by rw [C.types, type_codes Bf.single.types]; rfl) n).mono ?_
  rintro _ ⟨_, rfl, rfl⟩
  have G3 : Grows h2 (newRegs h2 (f.types.map tyOf) (f.types.map tyOf).length ++ [Obj.struct "CCAMRegisterFileResult"
        [("ok", .bool true), ("registers", .ref h2.length), ("error", .str "")]]) := Grows.put (grows_append _ _) _
  have e3 := holds_new (newRegs h2 (f.types.map tyOf) (f.types.map tyOf).length) (Obj.struct "CCAMRegisterFileResult"
        [("ok", .bool true), ("registers", .ref h2.length), ("error", .str "")]) []
  have R3 := newRegs_regsAt h2 (f.types.map tyOf) [Obj.struct "CCAMRegisterFileResult"
        [("ok", .bool true), ("registers", .ref h2.length), ("error", .str "")]]
  run_ok [e3]
  generalize (newRegs h2 (f.types.map tyOf) (f.types.map tyOf).length).length = ra at e3 ⊢
  generalize newRegs h2 (f.types.map tyOf) (f.types.map tyOf).length ++ [Obj.struct "CCAMRegisterFileResult"
        [("ok", .bool true), ("registers", .ref h2.length), ("error", .str "")]] = h3 at G3 e3 R3 ⊢
  let base3 : Env := ("call_site_lookup", .ref h3.length) :: ("registers", .ref ra) :: ("entry", .ref pa) ::
    ("program", .ref h1.length) :: base
  have hl3 : h2.length ≤ h3.length := G3.size
  refine ok_loop (fun e H => Grows h3 H ∧ ∃ (i : Nat) (las : List Nat), e = ("function_index", .int i) :: base3 ∧ i ≤ ps.length ∧
    las.length = i ∧ H[h3.length]? = some (.list (las.map .ref)) ∧ ∀ (k : Nat) f, k < i → fs[k]? = some f →
      ∃ (lk : Nat) (row : List Int), las[k]? = some lk ∧ h3.length < lk ∧ H[lk]? = some (.list (row.map .int)) ∧ RowOk f row) ?_ _ _ _
    ⟨grows_append _ _, 0, [], rfl, by omega, rfl, holds_new _ _ _, by omega⟩
  rintro _ h4 ⟨G4, i, las, rfl, hi, hla, e4, rows⟩
  have G24 := G3.trans G4
  have e2' := G24.list e2'
  run_ok [base3, base, Val.bool.injEq, decide_eq_false_iff_not, e2', List.length_map]
  refine ⟨fun h5 => ?_, fun h5 => ?_⟩
  rotate_left
  · have h6 : 0 ≤ (i : Int) ∧ (i : Int) < ps.length := by omega
    obtain ⟨g, hg⟩ : ∃ g, fs[i]? = some g := ⟨_, List.getElem?_eq_getElem (by omega)⟩
    obtain ⟨pb, hpb⟩ : ∃ pb, ps[i]? = some pb := ⟨_, List.getElem?_eq_getElem (by omega)⟩
    have hpb' : ps.getD i 0 = pb := by rw [List.getD_eq_getElem?_getD, hpb]; rfl
    obtain ⟨rt, ci, cs, is, ss, D⟩ := Q2 _ _ hpb g hg
    have D0 := D.keep (Nat.le_refl _) (G24.above _)
    have Bg := S.bodies g (List.mem_of_getElem? hg)
    have l4 := lt_of_holds e4
    run_ok [index_map .ref 0 e2', h6, Int.toNat_ofNat, hpb']
    let base4 : Env := ("indices", .ref h4.length) :: ("fn", .ref pb) :: ("function_index", .int i) :: base3
    refine ok_loop (fun e H => Grows h4 H ∧ ∃ j : Nat, e = ("pc", .int j) :: base4 ∧ j ≤ is.length ∧
      H[h4.length]? = some (.list ((List.replicate j (-1 : Int)).map .int))) ?_ _ _ _
      ⟨grows_append _ _, 0, rfl, by omega, holds_new _ _ _⟩
    rintro _ h5 ⟨G5, j, rfl, hj, e5⟩
    have D := D0.keep (Nat.le_refl _) (G5.above _)
    have co : listOf h5[ci]? = .ok (is.map .ref) := by rw [D.code]; rfl
    run_ok [base4, base3, base, Val.bool.injEq, decide_eq_false_iff_not, D.obj, co, List.length_map, e5]
    refine ⟨fun h7 => ?_, fun h7 => ?_⟩
    rotate_left
    · exact fun _ _ => ⟨G5.set (Nat.le_refl _) _, j + 1, rfl, by omega, by rw [holds_set e5]; simp [List.replicate_succ']⟩
    obtain rfl : j = is.length := by omega
    refine ok_loop (fun e H => Grows h4 H ∧ ∃ (j : Nat) (row : List Int), e = ("site_index", .int j) :: base4 ∧ j ≤ ss.length ∧
      H[h4.length]? = some (.list (row.map .int)) ∧ row.length = g.code.length ∧
      ∀ (k : Nat) s, k < j → g.sites[k]? = some s → row[s.pc.toNat]? = some (k : Int)) ?_ _ _ _
      ⟨G5, 0, _, rfl, by omega, e5, by simp [D.codeLength], by omega⟩
    clear e5 G5 D co h7 hj h5
    rintro _ h5 ⟨G5, j, row, rfl, hj, e5, hrow, hr⟩
    have D := D0.keep (Nat.le_refl _) (G5.above _)
    have co : listOf h5[cs]? = .ok (ss.map .ref) := by rw [D.sites]; rfl
    run_ok [base4, base3, base, Val.bool.injEq, decide_eq_false_iff_not, D.obj, co, List.length_map, G5 _ _ e4]
    refine ⟨fun h7 _ => ⟨(G4.trans G5).set (Nat.le_refl _) _, i + 1, las ++ [h4.length], rfl, by omega, by simp [hla], ?_,
      fun k g' hk hg' => ?_⟩, fun h7 => ?_⟩
    · rw [holds_set (G5 _ _ e4)]; simp
    · by_cases hk : k < i
      · obtain ⟨lk, row, r1, r2, r3, r4⟩ := rows k g' hk hg'
        exact ⟨lk, row, by rw [List.getElem?_append_left (by omega)]; exact r1, r2, holds_set_ne (G5 _ _ r3) (by omega), r4⟩
      · obtain rfl : k = i := by omega
        rw [hg] at hg'; cases hg'
        refine ⟨h4.length, row, by simp [← hla], l4, holds_set_ne e5 (by omega), hrow, fun k s hs => hr k s ?_ hs⟩
        have := (List.getElem?_eq_some_iff.1 hs).1; have := D.siteLength; omega
    · have h8 : 0 ≤ (j : Int) ∧ (j : Int) < ss.length := by omega
      obtain ⟨s, hs⟩ : ∃ s, g.sites[j]? = some s := ⟨_, List.getElem?_eq_getElem (by have := D.siteLength; omega)⟩
      obtain ⟨sb, hsb⟩ : ∃ sb, ss[j]? = some sb := ⟨_, List.getElem?_eq_getElem (by omega)⟩
      have hsb' : ss.getD j 0 = sb := by rw [List.getD_eq_getElem?_getD, hsb]; rfl
      obtain ⟨-, ar, -, e6, -⟩ := D.site j sb s hsb hs
      have good := Bg.sites.good s (List.mem_of_getElem? hs)
      have e5' : listOf h5[h4.length]? = .ok (row.map .int) := by rw [e5]; rfl
      run_ok [index_map .ref 0 co, h8, Int.toNat_ofNat, hsb', e6, setIndex_ref e5', List.length_map]
      refine fun h9 _ => ⟨G5.set (Nat.le_refl _) _, j + 1, row.set s.pc.toNat j, rfl, by omega, ?_, by simpa using hrow, fun k s' hk hs' => ?_⟩
      · rw [holds_set e5, List.map_set]
      · by_cases hk : k < j
        · have := Bg.sites.one k j s' s hs' hs
          have := (Bg.sites.good s' (List.mem_of_getElem? hs')).pos
          have := good.pos
          rw [List.getElem?_set_ne (by omega)]
          exact hr k s' hk hs'
        · obtain rfl : k = j := by omega
          rw [hs] at hs'; cases hs'
          rw [List.getElem?_set_self (by omega)]
  · obtain rfl : i = ps.length := by omega
    have e3' := G4 _ _ e3
    have G6 : ∀ o, Grows h4 ((h4 ++ [Obj.list [], o]).set h4.length (.list [.ref (h4.length + 1)])) := fun o =>
      (grows_append _ _).set (Nat.le_refl _) _
    run_ok [holds_append e3', holds_append (holds_new h4 (Obj.list []) []), List.append_assoc, List.cons_append, List.nil_append,
      holds_new, List.length_append]
    have G5 := G6 (.struct "CCAMFrame" [("frame_id", .int 1), ("function_index", .int entry), ("pc", .int 0),
      ("registers", .ref h2.length), ("caller_destination", .int 0), ("caller_has_destination", .bool false)])
    have eF := holds_set (holds_new h4 (.list []) [.struct "CCAMFrame" [("frame_id", .int 1), ("function_index", .int entry),
      ("pc", .int 0), ("registers", .ref h2.length), ("caller_destination", .int 0), ("caller_has_destination", .bool false)]])
      (.list [.ref (h4.length + 1)])
    have eA := holds_set_ne (b := h4.length) (o' := .list [.ref (h4.length + 1)]) (new_at h4 [.list [], .struct "CCAMFrame"
      [("frame_id", .int 1), ("function_index", .int entry), ("pc", .int 0), ("registers", .ref h2.length),
       ("caller_destination", .int 0), ("caller_has_destination", .bool false)]] 1 rfl) (by omega)
    generalize List.set (h4 ++ [Obj.list [], _]) h4.length _ = h5 at G5 eF eA ⊢
    rw [glob_int (x := "CCAM_MEM_MAX_REGIONS") (e := 8) rfl hn, glob_int (x := "CCAM_MEM_MAX_BYTES") (e := 4096) rfl hn]
    simp only [ok_bind]
    rw [ok_seq]
    refine (manager_made 8 4096 n).mono ?_
    rintro _ rfl
    let M : MachineRec :=
      { functions := h1.length
        frames := h4.length
        lookup := h3.length
        depth := 1
        nextId := 2
        mem := h5.length + 1
        steps := 0
        maxSteps := steps
        maxDepth := depth
        halted := false
        hasValue := false
        value := 0
        boolValue := false
        code := ""
        fn := ""
        trapPc := 0
        detail := ""
        out := h5.length + 2
        maxOut := out }
    run_ok []
    simp only [List.append_assoc, List.cons_append, List.nil_append, List.length_append, List.length_cons, List.length_nil]
    generalize hZ : h5 ++ _ = Z
    have z0 : Z[h5.length + 0]? = _ := hZ ▸ new_at h5 _ 0 rfl
    have z1 : Z[h5.length + 1]? = _ := hZ ▸ new_at h5 _ 1 rfl
    have z3 : Z[h5.length + 3]? = some M.obj := hZ ▸ new_at h5 _ 3 rfl
    have z4 : Z[h5.length + 4]? = _ := hZ ▸ new_at h5 _ 4 rfl
    have G7 : Grows h5 Z := hZ ▸ grows_append _ _
    have G8 := G5.trans G7
    have l4 := lt_of_holds e4
    have l5 := lt_of_holds eF
    have l6 := lt_of_holds e2
    have hentry : ((entry.toNat : Nat) : Int) = entry := Int.toNat_of_nonneg he
    have hfs : (decode fs entry).funcs[(decode fs entry).entry]? = some (decodeFunc f) := by simp [decode, hf]
    refine ⟨h5.length + 4, true, h5.length + 3, rfl, (G1.trans G2).trans (G24.trans G8), by rw [z4]; rfl, by rw [z4]; rfl,
      fun _ => ⟨S, ⟨by omega, by omega⟩, M, [h4.length + 1],
        fun _ => (List.range (f.types.map tyOf).length).map (h2.length + 1 + ·), h5.length, 1, 8, 4096, ?_⟩⟩
    exact {
      machine := z3
      prog := ⟨⟨ps, las, (G24.trans G8) _ _ e2, G8 _ _ e4, fun k g0 hg0 => by
        obtain ⟨g, hg, rfl⟩ : ∃ g, fs[k]? = some g ∧ decodeFunc g = g0 := by simpa [decode] using hg0
        have hk := (List.getElem?_eq_some_iff.1 hg).1
        obtain ⟨pb, hpb⟩ : ∃ pb, ps[k]? = some pb := ⟨_, List.getElem?_eq_getElem (by omega)⟩
        obtain ⟨rt, ci, cs, is, ss, D⟩ := Q2 _ _ hpb g hg
        obtain ⟨lk, row, r1, r2, r3, r4⟩ := rows k g (by omega) hg
        have Bg := S.bodies g (List.mem_of_getElem? hg)
        have sz := Bg.single.sizes
        rw [List.length_map] at sz
        exact ⟨pb, lk, rt, ci, cs, _, _, _, hpb, r1,
          (func_at hp (List.mem_of_getElem? hg) Bg (D.keep (Nat.le_refl _) (G24.above _)) r3 r4
            (by unfold intMax; omega)).keep fun a o e _ => G8 a o e⟩⟩, by simp only [M]; omega⟩
      list := G7 _ _ eF
      len := by simp [stackOf, init]
      stack := ⟨fun k fr hk => by
          have hk0 : k = 0 := by
            have := (List.getElem?_eq_some_iff.1 hk).1; simp [stackOf, init] at this; omega
          subst hk0
          obtain rfl : (init (decode fs entry)).top = fr := by simpa [stackOf, init] using hk
          refine ⟨h4.length + 1, decodeFunc f, 1, h2.length, 0, rfl, hfs, ?_, (R3.grow G4).grow G8, by simp [init],
            by simp only [M]; omega, by omega⟩
          rw [G7 _ _ eA]
          simp [frameObj, init, decode, hentry],
        fun j k a b hj hk => by simp [stackOf, init] at hk; omega⟩
      linked := fun k c fr _ h => by simp [stackOf, init] at h
      depth := by simp [stackOf, init, M]
      ids := by simp [init, M]
      steps := rfl
      maxSteps := by simp only [M]; omega
      maxDepth := by simp only [M]; omega
      bounds := by simp only [stackOf, init, List.length_append, List.length_reverse, List.length_nil, List.length_cons]; unfold intMax; omega
      fresh := ⟨rfl, rfl, rfl, rfl⟩
      mem := ⟨z1, z0, by omega⟩
      apart := by simp only [M]; omega }

/-- `ccam_call_machine_create`, as the evaluator's callers use it: one with the largest output budget. -/
theorem create_ok {fl : Nat} {fas : List Nat} {fs : List RawFunc} {entry steps depth : Int} {h : Heap}
    (P : ProgIs h fl fas fs) (hp : Plain fs) (n : Nat) :
    Ok (callN program n "ccam_call_machine_create" [.ref fl, .int entry, .int steps, .int depth] h)
      (Made h fs entry steps depth) := by
  refine ok_call (g := ccam_call_machine_create) rfl rfl (fun n => ?_) n
  simp only [ccam_call_machine_create]
  rcases Nat.eq_zero_or_pos n with rfl | hn
  · run_ok [globVal]
  run_ok [g_max_output_bytes hn, ok_seq]
  refine (create_budget_ok P hp n).mono fun x hx => ?_
  simpa only [ok_ok, goes_ret, returned_ret] using hx

/-- **The evaluator accepts only valid programs, and then starts in the model's first state.** Take any
records of a program in the heap. If `ccam_call_machine_create` returns, whatever bound `n` on calls and
iterations it is given, the records are as they were, and the result says `ok` or not. If it says `ok`,
the program that the records stand for is `Valid`, and the machine in the result stands for the model's
first state of that program, under the limits that were asked for. -/
theorem create_sound {h : Heap} {fl : Nat} {fas : List Nat} {fs : List RawFunc} {entry steps depth : Int}
    (P : ProgIs h fl fas fs) (hp : Plain fs) {n : Nat} {v : Val} {h' : Heap}
    (run : callN program n "ccam_call_machine_create" [.ref fl, .int entry, .int steps, .int depth] h = .ok (v, h')) :
    ProgIs h' fl fas fs ∧ ∃ a ok m, v = .ref a ∧ fieldOf h'[a]? "ok" = .ok (.bool ok) ∧
      fieldOf h'[a]? "machine" = .ok (.ref m) ∧ (ok = true → Valid (decode fs entry) ∧
        Ready0 h' m (decode fs entry) { maxSteps := steps.toNat, maxDepth := depth.toNat }) := by
  obtain ⟨a, ok, m, h1, G, h2, h3, h4⟩ := create_ok P hp n _ run
  exact ⟨P.grow G, a, ok, m, h1, h2, h3, fun h => ⟨decode_valid hp (h4 h).1, (h4 h).2.2⟩⟩

/-- **From the caller's records to the outcome.** If the evaluator's own source makes a machine from the
records of a program, then the loop that steps this machine until it has halted ends, in one way, with
the outcome that the model gives for that program under those limits. Nothing about the program is
assumed: that it is valid follows from the validator's having accepted it. -/
theorem evaluator_sound {h : Heap} {fl : Nat} {fas : List Nat} {fs : List RawFunc} {entry steps depth : Int}
    (P : ProgIs h fl fas fs) (hp : Plain fs) {n : Nat} {a m : Nat} {h' : Heap}
    (run : callN program n "ccam_call_machine_create" [.ref fl, .int entry, .int steps, .int depth] h = .ok (.ref a, h'))
    (accepted : fieldOf h'[a]? "ok" = .ok (.bool true)) (hm : fieldOf h'[a]? "machine" = .ok (.ref m))
    {F : Nat} (hF : Enough (decode fs entry) { maxSteps := steps.toNat, maxDepth := depth.toNat } F) :
    Valid (decode fs entry) ∧ ∃ o h2, Runs (decode fs entry) { maxSteps := steps.toNat, maxDepth := depth.toNat } o ∧
      Drive m (F + 1) h' h2 ∧ Ends h2 m (decode fs entry) o := by
  obtain ⟨-, a', ok, m', h1, h2, h3, h4⟩ := create_sound P hp run
  cases h1
  rw [accepted] at h2; cases h2
  rw [hm] at h3; cases h3
  obtain ⟨V, M, A, as, rl, next, maxR, maxC, R⟩ := h4 rfl
  obtain ⟨o, n, hn⟩ := runs_total (decode fs entry) { maxSteps := steps.toNat, maxDepth := depth.toNat }
  obtain ⟨h2, D, E⟩ := drive_refines V hF n R hn
  exact ⟨V, o, h2, ⟨n, hn⟩, D, E⟩

end CapstanVerification.Source
