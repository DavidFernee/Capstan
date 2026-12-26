import CapstanVerification.Source.Memory

/-!
Ending with a trap: `ccam_call_machine_trap` leaves every frame, innermost first, and halts the
machine with the trap's code and place.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

/-- The evaluator's `CCAMCallMachine`. -/
structure MachineRec where
  functions : Nat
  frames : Nat
  lookup : Nat
  depth : Int
  nextId : Int
  mem : Nat
  steps : Int
  maxSteps : Int
  maxDepth : Int
  halted : Bool
  hasValue : Bool
  value : Int
  boolValue : Bool
  code : String
  fn : String
  trapPc : Int
  detail : String
  out : Nat
  maxOut : Int

def MachineRec.obj (m : MachineRec) : Obj := .struct "CCAMCallMachine"
  [("functions", .ref m.functions), ("frames", .ref m.frames), ("call_site_lookup", .ref m.lookup),
   ("frame_depth", .int m.depth), ("next_frame_id", .int m.nextId), ("memory", .ref m.mem),
   ("steps", .int m.steps), ("max_steps", .int m.maxSteps), ("max_depth", .int m.maxDepth),
   ("halted", .bool m.halted), ("halt_has_value", .bool m.hasValue), ("halt_value", .int m.value),
   ("halt_bool_value", .bool m.boolValue), ("trap_code", .str m.code), ("trap_function", .str m.fn),
   ("trap_pc", .int m.trapPc), ("trap_detail", .str m.detail), ("output_bytes", .ref m.out),
   ("max_output_bytes", .int m.maxOut)]

/-- The machine halted by a trap. -/
def MachineRec.trap (m : MachineRec) (code fn : String) (pc : Int) (detail : String) : MachineRec :=
  { m with depth := 0, halted := true, hasValue := false, code, fn, trapPc := pc, detail }

/-- The first `d` frames have positive identities. -/
def FrameIds (h : Heap) (frames : Nat) (d : Nat) : Prop :=
  ∃ xs : List Val, h[frames]? = some (.list xs) ∧ d ≤ xs.length ∧ ∀ k, k < d → ∃ a fs id,
    xs[k]? = some (.ref a) ∧ h[a]? = some (.struct "CCAMFrame" fs) ∧
      get fs "frame_id" = some (.int id) ∧ 0 < id

theorem index_at {h : Heap} {l : Nat} {xs : List Val} {v : Val} {k : Nat} (hl : h[l]? = some (.list xs))
    (hk : xs[k]? = some v) : getIndex h (.ref l) (.int k) = .ok v := by
  have hi := (List.getElem?_eq_some_iff.1 hk).1
  simp only [getIndex, getList_ref, hl, listOf_list, ok_bind, position]
  rw [if_pos ⟨by omega, by omega⟩]
  simp [ok_bind, orStuck, hk]

theorem MemAt.append {h a rl next maxR maxC} (H : MemAt h a rl next maxR maxC) (l : Heap) :
    MemAt (h ++ l) a rl next maxR maxC :=
  ⟨holds_append H.manager l, holds_append H.regions l, H.limits⟩

theorem call_trap_run {h : Heap} {m : Nat} {M : MachineRec} {d rl : Nat} {next maxR maxC : Int}
    (hM : h[m]? = some M.obj) (hd : M.depth = d) (hs : (d : Int) ≤ intMax) (hf : FrameIds h M.frames d)
    (hm : MemAt h M.mem rl next maxR maxC) (code fn : String) (pc : Int) (detail : String) (F : Nat)
    (hF : d + 3 ≤ F) :
    callN program (F + 1) "ccam_call_machine_trap" [.ref m, .str code, .str fn, .int pc, .str detail] h =
      .ok (.ref m, (h ++ List.replicate d (unwindOk M.mem)).set m (M.trap code fn pc detail).obj) := by
  obtain ⟨xs, hl, hlen, hids⟩ := hf
  rw [callN_eq program F "ccam_call_machine_trap" ccam_call_machine_trap _ _ rfl rfl]
  have e1 : ¬(xs.length : Int) < d := by omega
  have e2 : ¬(d : Int) < 0 := by omega
  have e3 : fit ((d : Int) - 1) = .ok (.int (d - 1)) :=
    fit_ok (by unfold intMin; omega) (by omega)
  have hM' := hM
  simp only [ccam_call_machine_trap, MachineRec.obj, hd] at hM ⊢
  run_source [hM, hl, e1, e2, e3]
  obtain ⟨n, hn⟩ : ∃ n, F = n + 1 + d := ⟨F - 1 - d, by omega⟩
  rw [loop_steps (fun k => [("frame_index", .int ((d : Int) - 1 - k)), ("cleanup_depth", .int d),
      ("machine", .ref m), ("code", .str code), ("function_name", .str fn), ("pc", .int pc),
      ("detail", .str detail)]) (fun k => h ++ List.replicate k (unwindOk M.mem)) d (n + 1) hn ?_ ?_ ?iter,
    loop_done (h' := h ++ List.replicate d (unwindOk M.mem))]
  case iter =>
    intro k hk n'
    obtain ⟨a, fs, id, hx, ha, hid, hpos⟩ := hids (d - 1 - k) (by omega)
    have hg := index_at (holds_append hl (List.replicate k (unwindOk M.mem))) hx
    rw [show ((d - 1 - k : Nat) : Int) = (d : Int) - 1 - k by omega] at hg
    have hu := unwind_run (hm.append (List.replicate k (unwindOk M.mem))) id hpos (F - 3)
    rw [show F - 3 + 3 = F by omega] at hu
    have c1 : (0 : Int) ≤ (d : Int) - 1 - k := by omega
    have c2 : fit ((d : Int) - 1 - k - 1) = .ok (.int ((d : Int) - 1 - ((k + 1 : Nat) : Int))) := by
      rw [fit_ok (by unfold intMin; omega) (by unfold intMax at *; omega)]
      congr 2; omega
    have hM1 := holds_append hM (List.replicate k (unwindOk M.mem))
    have hM2 := holds_append hM1 [unwindOk M.mem]
    have hn1 := holds_new (h ++ List.replicate k (unwindOk M.mem)) (unwindOk M.mem) []
    have ha1 := holds_append ha (List.replicate k (unwindOk M.mem))
    refine loop_once (h' := h ++ List.replicate k (unwindOk M.mem))
      (h1 := h ++ List.replicate (k + 1) (unwindOk M.mem)) 
      (e1 := [("frame_index", .int ((d : Int) - 1 - k)), ("cleanup_depth", .int d),
        ("machine", .ref m), ("code", .str code), ("function_name", .str fn), ("pc", .int pc),
        ("detail", .str detail)]) ?_ ?_ ?_ n'
    · run_source [c1, decide_true]
    · rw [List.replicate_succ', ← List.append_assoc]
      simp only [unwindOk] at *
      run_source [hM1, hg, ha1, hid, hu, hn1, hM2, set_same hM2]
    · run_source [c2]
  · have hM1 := holds_append hM (List.replicate d (unwindOk M.mem))
    run_source [hM1, holds_set hM1, MachineRec.trap]
  · run_source [show ¬(0 : Int) ≤ (d : Int) - 1 - d by omega, decide_false]
  · simp
  · simp

end CapstanVerification.Source
