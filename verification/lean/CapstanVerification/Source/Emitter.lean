import CapstanVerification.Source.EmitProgram
import CapstanVerification.Compiler.Labels
import CapstanVerification.Compiler.Correct

/-!
The code generator in `ccam_native_x64.cap` and the compiler of `Compiler/Compile.lean`, joined: the assembly text that
the Capstan program writes is the code that is proved correct.
-/

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Ccam (Limits Outcome Valid)

/-- What an assembly file that `ccam_x64_emit_linux_elf` answers with `ok` is, for the program `P`. -/
structure Emitted (P : Compiler.Ccam.Program) (lim : Limits) (asm : String) : Prop where
  /-- The program is valid CCAM, so its meaning is defined. -/
  valid : Valid P
  /-- The limits are the evaluator's. -/
  limits : lim.maxSteps ≤ 10000000 ∧ 1 ≤ lim.maxDepth ∧ lim.maxDepth ≤ 256
  /-- The file is the start-up text, the program's lines and the closing text, and reserves `stack` bytes; with that
  much stack, the machine code of the program does what CCAM says, for every program and every outcome. -/
  file : ∃ stack, asm = "".intercalate (fileText P (entryInt P) lim.maxSteps lim.maxDepth stack) ∧
    stack ≤ 33554432 ∧
    ∀ (E : X64.Env) (s : X64.State), E.code = compile P → (compile P).length < 2 ^ 64 →
      E.lo + stack ≤ E.hi → E.hi < 2 ^ 64 → E.hi % 8 = 0 → Start lim E s →
      ∃ (o : Outcome) (n : Nat) (k : X64.Stop) (w : X64.Word),
        Ccam.Runs P lim o ∧ X64.run E n s = some (.stop k w) ∧ Shows o k w
  /-- The lines assemble to that machine code, each label standing for the place where it is written. -/
  assembles : (lines P).flatMap (resolve (Compiler.position P)) = (compile P).drop 8
  placed : Placed (Compiler.position P) 8 (lines P)
  /-- Each label is written at one place, and no two labels look the same. -/
  once : ((lines P).filterMap Line.defines).Nodup ∧ ∀ x y : Lab, x.text = y.text → x = y

/-- **The code generator is correct**, up to its start-up code. Given records that hold a CCAM v0.1 program, whenever
`ccam_x64_emit_linux_elf` returns and answers `ok`, its assembly is `Emitted` for that program. -/
theorem emitter_correct {h : Heap} {fl : Nat} {as : List Nat} {fs : List RawFunc} {entry steps depth : Int}
    (P : ProgIs h fl as fs) (hp : Plain fs) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_linux_elf" [.ref fl, .int entry, .int steps, .int depth] h)
      (Answer (Emitted (decode fs entry) ⟨steps.toNat, depth.toNat⟩)) := by
  refine (emit_ok P hp n).mono ?_
  rintro ⟨v, h'⟩ ⟨r, b, s, h1, h2, h3, H⟩
  refine ⟨r, b, s, h1, h2, h3, fun hb => ?_⟩
  obtain ⟨M, C, h6, hs⟩ := H hb
  have hd := C.depth
  have hst := C.steps
  have hroom := C.room
  have V := decode_valid (entry := entry) hp C.prog
  refine ⟨V, ⟨by simp only; omega, by simp only; omega, by simp only; omega⟩, ⟨_, hs, ?_, ?_⟩, resolve_lines _,
    lines_placed _, labels_once _, fun _ _ => Lab.text_inj⟩
  · rw [stackBytes]; omega
  · intro E st hc hl hstack hhi hal S
    have fits : Fits (decode fs entry) ⟨steps.toNat, depth.toNat⟩ E (M + 16) := by
      refine ⟨hc, hl, fun f hf => ?_, fun f hf => ?_, ?_, hhi, hal, by simp only; omega, by simp only; omega⟩
      · obtain ⟨g, hg, rfl⟩ := List.mem_map.1 hf
        have := h6 g hg
        simp only [decodeFunc]; omega
      · obtain ⟨g, hg, rfl⟩ := List.mem_map.1 hf
        have := C.frame g hg
        simp only [decodeFunc, List.length_map]; omega
      · rw [stackBytes] at hstack
        simp only [Nat.mul_comm depth.toNat]; omega
    obtain ⟨o, ho⟩ := Ccam.runs_total (decode fs entry) ⟨steps.toNat, depth.toNat⟩
    obtain ⟨n, k, w, hr, hw⟩ := compile_correct fits V S ho
    exact ⟨o, n, k, w, ho, hr, hw⟩

end CapstanVerification.Source
