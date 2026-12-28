import CapstanVerification.Source.Step

/-!
Leaving a frame. CCAM v0.1 has no instruction that opens a memory region, so the memory manager of a
call machine that runs it stays empty, and closing a frame's regions changes nothing.
-/

namespace CapstanVerification.Source

open Evaluator Compiler.Ccam

local macro "constant " t:ident x:str v:num " by " c:ident : command =>
  `(theorem $t (n : Nat) : globVal program (n + 1) $x = .ok (.int $v) := by
      simp [globVal, program, const, $c:ident, orStuck, evalE, bind, Except.bind])

constant mem_max_regions "CCAM_MEM_MAX_REGIONS" 8 by const_CCAM_MEM_MAX_REGIONS
constant mem_max_bytes "CCAM_MEM_MAX_BYTES" 4096 by const_CCAM_MEM_MAX_BYTES

/-- A memory manager with no regions. -/
structure MemAt (h : Heap) (a rl : Nat) (next maxR maxC : Int) : Prop where
  manager : h[a]? = some (.struct "CCAMMemManager"
    [("regions", .ref rl), ("next_identity", .int next), ("live_regions", .int 0),
     ("live_capacity", .int 0), ("max_regions", .int maxR), ("max_capacity", .int maxC)])
  regions : h[rl]? = some (.list [])
  limits : 0 < next ∧ 0 ≤ maxR ∧ maxR ≤ 8 ∧ 0 ≤ maxC ∧ maxC ≤ 4096

theorem mem_valid_run {h a rl next maxR maxC} (H : MemAt h a rl next maxR maxC) (n : Nat) :
    callN program (n + 2) "ccam_mem_manager_valid" [.ref a] h = .ok (.bool true, h) := by
  have h1 := H.manager
  have h2 := H.regions
  obtain ⟨l1, l2, l3, l4, l5⟩ := H.limits
  have e1 : ¬maxR < 0 := by omega
  have e2 : ¬8 < maxR := by omega
  have e3 : ¬maxC < 0 := by omega
  have e4 : ¬4096 < maxC := by omega
  have e5 : ¬next ≤ 0 := by omega
  rw [callN_eq program (n + 1) "ccam_mem_manager_valid" ccam_mem_manager_valid _ _ rfl rfl]
  simp only [ccam_mem_manager_valid]
  run_source [h1, h2, mem_max_regions, mem_max_bytes, e1, e2, e3, e4, e5, Int.lt_irrefl, zero_cast]
  rw [loop_done (h' := h)]
  · run_source [h1, l1, decide_true]
  · run_source [h1, h2, zero_cast, Int.lt_irrefl, decide_false]

/-- The `CCAMMemUnwindResult` for a frame with nothing to close. -/
def unwindOk (a : Nat) : Obj := .struct "CCAMMemUnwindResult"
  [("ok", .bool true), ("manager", .ref a), ("closed_regions", .int 0), ("error", .str "")]

theorem unwind_run {h a rl next maxR maxC} (H : MemAt h a rl next maxR maxC) (id : Int)
    (hid : 0 < id) (n : Nat) : callN program (n + 3) "ccam_mem_unwind_frame" [.ref a, .int id] h =
      .ok (.ref h.length, h ++ [unwindOk a]) := by
  have h1 := H.manager
  have h2 := H.regions
  have hv := mem_valid_run H n
  have e1 : ¬id ≤ 0 := by omega
  have f0 : fit (0 - 0) = .ok (.int 0) := by simp [fit, intMin, intMax]
  rw [callN_eq program (n + 2) "ccam_mem_unwind_frame" ccam_mem_unwind_frame _ _ rfl rfl]
  simp only [ccam_mem_unwind_frame]
  run_source [e1, hv]
  rw [loop_done (h' := h)]
  · run_source [h1, Int.lt_irrefl]
    rw [loop_done (h' := h)]
    · run_source [h1, f0, holds_set h1, set_same h1, unwindOk]
    · run_source [h1, h2, zero_cast, Int.lt_irrefl, decide_false]
  · run_source [h1, h2, zero_cast, Int.lt_irrefl, decide_false]

end CapstanVerification.Source
