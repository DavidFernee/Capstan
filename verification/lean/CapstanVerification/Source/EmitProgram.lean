import CapstanVerification.Source.EmitFunc

/-!
`ccam_x64_emit_linux_elf` as a whole. Whenever it returns with `ok`, its answer is the start-up code, the lines of the
compiled program and the trap code with the data, and the program has passed every check.
-/

set_option maxHeartbeats 1600000

namespace CapstanVerification.Source

open Evaluator Compiler
open Compiler.Ccam (InRange)

/-! ### The text around the program -/

/-- Set up the guarded stack and the signal, then call the entry function. -/
def startText : List String :=
  [".text", ".globl _start", ".type _start, @function", "_start:", "    movq $9, %rax", "    xorq %rdi, %rdi",
   "    movq cap_stack_bytes(%rip), %rsi", "    addq $4096, %rsi", "    xorq %rdx, %rdx", "    movq $34, %r10",
   "    movq $-1, %r8", "    xorq %r9, %r9", "    syscall", "    testq %rax, %rax",
   "    js .Lcap_trap_stack_allocation", "    movq %rax, cap_stack_base(%rip)", "    movq $10, %rax",
   "    movq cap_stack_base(%rip), %rdi", "    addq $4096, %rdi", "    movq cap_stack_bytes(%rip), %rsi",
   "    movq $3, %rdx", "    syscall", "    testq %rax, %rax", "    js .Lcap_trap_stack_allocation",
   "    movq cap_stack_base(%rip), %rsp", "    addq $4096, %rsp", "    addq cap_stack_bytes(%rip), %rsp",
   "    andq $-16, %rsp", "    xorq %rbp, %rbp", "    movq $1, cap_depth(%rip)", "    movq $13, %rax",
   "    movq $13, %rdi", "    leaq cap_sigpipe_action(%rip), %rsi", "    xorq %rdx, %rdx", "    movq $8, %r10",
   "    syscall", "    testq %rax, %rax", "    js .Lcap_trap_signal_setup"]

/-- The call of function `k`, and the check of the exit status when it returns an `int`. -/
def callText (k : Nat) (int : Bool) : List String :=
  ("    call cap_fn_" ++ toString k) ::
    ((if int then ["    cmpq $255, %rax", "    ja .Lcap_trap_exit_status"] else []) ++
      ["    movq %rax, %rdi", "    jmp .Lcap_exit"])

/-- What each trap does: exit with its status. -/
def trapLines : List String :=
  [".text", ".Lcap_trap_overflow:", "    movq $70, %rdi", "    jmp .Lcap_exit", ".Lcap_trap_divzero:",
   "    movq $71, %rdi", "    jmp .Lcap_exit", ".Lcap_trap_explicit:", "    movq $72, %rdi",
   "    jmp .Lcap_exit", ".Lcap_trap_uninitialised:", "    movq $75, %rdi", "    jmp .Lcap_exit",
   ".Lcap_trap_step_limit:", "    movq $73, %rdi", "    jmp .Lcap_exit", ".Lcap_trap_call_depth:",
   "    movq $74, %rdi", "    jmp .Lcap_exit", ".Lcap_trap_stack_allocation:", "    movq $75, %rdi",
   "    jmp .Lcap_exit", ".Lcap_trap_output_limit:", "    movq $76, %rdi", "    jmp .Lcap_exit",
   ".Lcap_output_failure:", "    movq $77, %rdi", "    jmp .Lcap_exit", ".Lcap_trap_exit_status:",
   "    movq $1, %rax", "    movq $2, %rdi", "    leaq cap_exit_status_message(%rip), %rsi"]

/-- After the message about the exit status. -/
def exitText : List String :=
  ["    syscall", "    movq $101, %rdi", "    jmp .Lcap_exit", ".Lcap_trap_signal_setup:",
   "    movq $78, %rdi", "    jmp .Lcap_exit", ".Lcap_exit:", "    movq $60, %rax", "    syscall",
   ".section .rodata"]

/-- The counters. -/
def counterText : List String :=
  [".bss", ".align 16", "cap_steps: .zero 8", "cap_depth: .zero 8", "cap_stack_base: .zero 8",
   "cap_output_count: .zero 8", ".data", ".align 8"]

def statusMessage : String :=
  "runtime check failed: main returned an exit status outside 0..255 [CWE-681 prevented]"

/-- Everything after the functions. -/
def endText (steps depth stack : Nat) : List String :=
  trapLines ++ ("    movq $86, %rdx" :: exitText ++ (("cap_exit_status_message: .ascii \"" ++ statusMessage ++ "\\n\"") ::
    counterText ++ ["cap_max_steps: .quad " ++ toString steps, "cap_max_depth: .quad " ++ toString depth,
      "cap_stack_bytes: .quad " ++ toString stack, "cap_sigpipe_action: .quad 1, 0, 0, 0",
      ".section .note.GNU-stack, \"\", @progbits"]))

/-! ### Runs of constant lines -/

def lineStmt (s : String) : Stmt := .expr (.call "ccam_x64_line" [.var "output", .str s])

def feed (s : String) : String := s ++ "\n"

theorem ok_append {n : Nat} {Q : Flow × Env × Heap → Prop} : ∀ (a b : List Stmt) (env : Env) (h : Heap),
    Ok (execs (globVal program n) (callN program n) n (a ++ b) env h) Q =
      Ok (execs (globVal program n) (callN program n) n a env h) (Goes (execs (globVal program n) (callN program n) n b) Q)
  | [], b, env, h => by rw [execs_nil, ok_ok, goes_next, List.nil_append]
  | s :: a, b, env, h => by
    rw [List.cons_append, execs_cons, execs_cons, ok_andThen, ok_andThen]
    congr; funext ⟨fl, env, h⟩
    cases fl <;> simp only [Goes, ok_append a b]

theorem lines_exec {n : Nat} (hn : 1 ≤ n) {H : Heap} {o : Nat} (ho : o < H.length) {env : Env}
    (he : get env "output" = some (.ref o)) (rest : List Stmt) : ∀ (ss L : List String),
    execs (globVal program n) (callN program n) n (ss.map lineStmt ++ rest) env (W H o L) =
      execs (globVal program n) (callN program n) n rest env (W H o (L ++ ss.map feed))
  | [], L => by simp
  | s :: ss, L => by
    rw [List.map_cons, List.cons_append, execs_cons, lineStmt, exec_expr]
    simp only [evalE, evalArgs, he, orStuck_some, ok_bind, line_run ho hn, andThen_next]
    rw [lines_exec hn ho he rest ss]
    simp [feed]

/-! ### The program without `EMIT_BYTES` has no literals -/

attribute [local irreducible] Ok in
theorem literals_ok {h : Heap} {o fl : Nat} {as : List Nat} {fs : List RawFunc} (P : ProgIs h fl as fs) (hp : Plain fs)
    (n : Nat) : Ok (callN program n "ccam_x64_emit_output_literals" [.ref o, .ref fl] h) fun x => x.2 = h := by
  refine ok_call_more (g := ccam_x64_emit_output_literals) 1 rfl rfl (fun n hn => ?_) n
  simp only [ccam_x64_emit_output_literals]
  run_ok []
  let env : Env := [("has_literals", .bool false), ("output", .ref o), ("functions", .ref fl)]
  refine ok_loop (fun e h' => h = h' ∧ ∃ i : Nat, e = ("f", .int i) :: env) ?_ _ _ _ ⟨rfl, 0, rfl⟩
  rintro _ _ ⟨rfl, i, rfl⟩
  simp only [env]
  run_ok [P.list, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
  refine fun h1 => ?_
  have h2 : i < as.length := by omega
  obtain ⟨f, q, hf, F⟩ := P.at (i := i) ⟨by omega, by omega⟩
  rw [Int.toNat_ofNat] at hf F
  have hx := index_map .ref 0 P.list i
  rw [if_pos ⟨by omega, by omega⟩, Int.toNat_ofNat] at hx
  have hl := F.code.length
  refine ok_loop (fun e h' => h = h' ∧ ∃ j : Nat, e = ("pc", .int j) :: ("f", .int i) :: env) ?_ _ _ _ ⟨rfl, 0, rfl⟩
  rintro _ _ ⟨rfl, j, rfl⟩
  simp only [env]
  run_ok [hx, F.il, F.code.list, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
  refine ⟨fun _ _ => ⟨i + 1, rfl⟩, fun h3 => ?_⟩
  obtain ⟨r, hr, I⟩ := F.code.at (i := j) (by omega)
  have hy := index_map .ref 0 F.code.list j
  rw [if_pos ⟨by omega, by omega⟩, Int.toNat_ofNat] at hy
  rw [Int.toNat_ofNat] at hr I
  have h18 : ¬r.op = 18 := (hp f (List.mem_of_getElem? hf) r (List.mem_of_getElem? hr)).1
  run_ok [hx, F.il, hy, I.op, g_op_emit_bytes hn, h18]
  exact fun _ => ⟨j + 1, rfl⟩

/-! ### The checks before the text -/

/-- What the checks establish: the limits are in range, and the stack has room for `depth` of the largest frames. -/
structure Checked (fs : List RawFunc) (entry steps depth : Int) (M : Nat) : Prop where
  room : (M + 16) * depth.toNat ≤ 33554432 - 4095
  prog : ProgOk fs entry
  steps : 0 ≤ steps ∧ steps ≤ 10000000
  depth : 1 ≤ depth ∧ depth ≤ 256
  frame : ∀ f ∈ fs, 16 * f.types.length ≤ M

/-- The stack in whole pages. -/
def stackBytes (M : Nat) (depth : Nat) : Nat := ((M + 16) * depth + 4095) / 4096 * 4096

def emitChecks : List Stmt := ccam_x64_emit_linux_elf.body.take 13
def emitText : List Stmt := ccam_x64_emit_linux_elf.body.drop 13

theorem g_x64_ni {n : Nat} (hn : 0 < n) : globVal program n "CCAM_X64_MAX_NATIVE_INSTRUCTIONS" = .ok (.int 8192) := glob_int rfl hn
theorem g_x64_nr {n : Nat} (hn : 0 < n) : globVal program n "CCAM_X64_MAX_NATIVE_REGISTERS" = .ok (.int 65536) := glob_int rfl hn
theorem g_x64_ns {n : Nat} (hn : 0 < n) : globVal program n "CCAM_X64_MAX_NATIVE_STACK_BYTES" = .ok (.int 33554432) := glob_int rfl hn

/-- The answer of the emitter: `false`, or the assembly `s`, for which `P` holds. -/
def Answer (P : String → Prop) (x : Val × Heap) : Prop :=
  ∃ r b s, x.1 = .ref r ∧ fieldOf x.2[r]? "ok" = .ok (.bool b) ∧ fieldOf x.2[r]? "assembly" = .ok (.str s) ∧ (b = true → P s)

theorem answer_no (P : String → Prop) (h : Heap) (e : String) : Answer P (.ref h.length,
    h ++ [.struct "CCAMNativeResult" [("ok", .bool false), ("assembly", .str ""), ("error", .str e)]]) :=
  ⟨h.length, false, "", rfl, by simp [fieldOf, get, orStuck], by simp [fieldOf, get, orStuck], fun h => by cases h⟩

/-- The variables after the checks. -/
def checkedEnv (fl v : Nat) (ti tr : Int) (e : Nat) (entry steps depth : Int) (M : Nat) : Env :=
  [("stack_bytes", .int (stackBytes M depth.toNat)), ("required_stack_bytes", .int ((M + 16) * depth.toNat : Nat)),
    ("max_frame_bytes", .int M), ("entry", .ref e), ("total_native_registers", .int tr), ("total_native_instructions", .int ti),
    ("valid", .ref v), ("functions", .ref fl), ("entry_function", .int entry), ("max_steps", .int steps), ("max_depth", .int depth)]

attribute [local irreducible] Ok in
theorem checks_ok {h : Heap} {fl : Nat} {as : List Nat} {fs : List RawFunc} {entry steps depth : Int} (P : ProgIs h fl as fs)
    {A : String → Prop} {rest : List Stmt} {n : Nat} (hn : 1 ≤ n)
    (H : ∀ h1 v ti tr M, Grows h h1 → Checked fs entry steps depth M →
      Ok (execs (globVal program n) (callN program n) n rest (checkedEnv fl v ti tr (as.getD entry.toNat 0) entry steps depth M) h1)
        (Returned (Answer A))) :
    Ok (execs (globVal program n) (callN program n) n (emitChecks ++ rest)
      [("functions", .ref fl), ("entry_function", .int entry), ("max_steps", .int steps), ("max_depth", .int depth)] h)
      (Returned (Answer A)) := by
  have hn0 : 0 < n := by omega
  rw [ok_append]
  simp only [emitChecks, ccam_x64_emit_linux_elf, List.take]
  rw [execs_cons, ok_andThen, exec_decl]
  simp only [evalE, evalArgs, get, String.reduceEq, if_true, if_false, reduceIte, orStuck_some, ok_bind]
  rw [ok_seq]
  refine (multi_ok P n).mono ?_
  rintro ⟨_, h1⟩ ⟨v, b, s, rfl, G, e1, hT⟩
  simp only at G e1
  have P1 := P.grow G
  have hx : ∀ i : Int, _ := index_map .ref 0 P1.list
  have hv1 : fieldOf h1[v]? "ok" = .ok (.bool b) := by rw [e1]; rfl
  have hv2 : fieldOf h1[v]? "error" = .ok (.str s) := by rw [e1]; rfl
  run_ok [hv1, hv2, binop]
  refine ⟨fun _ => answer_no _ _ _, fun hb => ?_⟩
  have hT := hT (by simpa using hb)
  let env (ti tr : Int) : Env := [("total_native_registers", .int tr), ("total_native_instructions", .int ti),
    ("valid", .ref v), ("functions", .ref fl), ("entry_function", .int entry), ("max_steps", .int steps), ("max_depth", .int depth)]
  refine ok_loop (fun e h' => h1 = h' ∧ ∃ (i : Nat) (ti tr : Int), e = ("i", .int i) :: env ti tr) ?_ _ _ _ ⟨rfl, 0, 0, 0, rfl⟩
  rintro _ _ ⟨rfl, i, ti, tr, rfl⟩
  simp only [env]
  run_ok [P1.list, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
  refine ⟨fun _ => ?_, fun h2 => ?_⟩
  · obtain ⟨he0, fe, hfe, hp0, hret⟩ := hT.entry
    have he1 := (List.getElem?_eq_some_iff.1 hfe).1
    have hl := P1.length
    obtain ⟨fe', qe, hfe', E⟩ := P1.at (i := entry) ⟨he0, by omega⟩
    rw [hfe] at hfe'; cases hfe'
    have hy := hx entry
    rw [if_pos ⟨he0, by omega⟩] at hy
    have B1 := (hT.bodies)
    rcases hret with r1 | r1
    all_goals
     run_ok [g_max_steps hn0, g_max_call_depth hn0, hy, E.params, E.ret, hp0, r1, g_return_int hn0, g_return_void hn0]
     refine ⟨fun _ => answer_no _ _ _, fun s0 => ⟨fun _ => answer_no _ _ _, fun s1 => ⟨fun _ => answer_no _ _ _, fun d0 =>
       ⟨fun _ => answer_no _ _ _, fun d1 => ?_⟩⟩⟩⟩
     refine ok_loop (fun e h' => h1 = h' ∧ ∃ (i M : Nat), e = ("f", .int i) :: ("max_frame_bytes", .int M) ::
       ("entry", .ref (as.getD entry.toNat 0)) :: env ti tr ∧ ∀ (j : Nat) f, j < i → fs[j]? = some f → 16 * f.types.length ≤ M)
       ?_ _ _ _ ⟨rfl, 0, 0, rfl, by omega⟩
     rintro _ _ ⟨rfl, i, M, rfl, hM⟩
     simp only [env]
     run_ok [P1.list, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
     refine ⟨fun h2 => ?_, fun h2 => ?_⟩
     · obtain ⟨d, rfl⟩ : ∃ d : Nat, depth = d := ⟨depth.toNat, by omega⟩
       have hq : ((M : Int) + 16) * d = (((M + 16) * d : Nat) : Int) := by simp
       have hw : (((((M + 16) * d : Nat) : Int) + 4095).tdiv 4096) * 4096 = (stackBytes M d : Int) := by
         rw [Int.tdiv_eq_ediv_of_nonneg (by omega), stackBytes]; omega
       run_ok [g_x64_ns hn0, hq, hw]
       refine fun _ _ _ => ⟨fun _ => answer_no _ _ _, fun h3 _ _ _ => ?_⟩
       refine H _ v ti tr M G ⟨by rw [Int.toNat_ofNat]; omega, hT, by omega, by omega, fun f hf => ?_⟩
       obtain ⟨j, hj⟩ := List.getElem?_of_mem hf
       have := (List.getElem?_eq_some_iff.1 hj).1
       exact hM j f (by omega) hj
     · obtain ⟨f, q, hf, F⟩ := P1.at (i := i) ⟨by omega, by omega⟩
       have hz := hx i
       rw [if_pos ⟨by omega, by omega⟩, Int.toNat_ofNat] at hz
       rw [Int.toNat_ofNat] at F hf
       have hb : ((f.types.length : Int) * 16 + 15).tdiv 16 * 16 = ((16 * f.types.length : Nat) : Int) := by
         rw [Int.tdiv_eq_ediv_of_nonneg (by omega)]; omega
       run_ok [hz, F.tl, F.types, List.length_map, hb]
       refine fun _ _ _ _ => ⟨fun h4 _ => ⟨i + 1, _, rfl, fun j g hj hg => ?_⟩, fun h4 _ => ⟨i + 1, _, rfl, fun j g hj hg => ?_⟩⟩
       all_goals
         rcases Nat.lt_succ_iff_lt_or_eq.1 hj with h5 | rfl
         · have := hM j g h5 hg; omega
         · rw [hf] at hg; cases hg; omega
  · obtain ⟨f, q, hf, F⟩ := P1.at (i := i) ⟨by omega, by omega⟩
    have hy := hx i
    rw [if_pos ⟨by omega, by omega⟩, Int.toNat_ofNat] at hy
    rw [Int.toNat_ofNat] at F
    run_ok [hy, F.il, F.code.list, F.tl, F.types, List.length_map, g_x64_ni hn0, g_x64_nr hn0]
    refine fun _ => ⟨fun _ => answer_no _ _ _, fun _ _ => ⟨fun _ => answer_no _ _ _, fun _ _ _ _ => ⟨i + 1, _, _, rfl⟩⟩⟩

/-! ### The text -/

theorem g_status {n : Nat} (hn : 0 < n) : globVal program n "CCAM_X64_EXIT_STATUS_MESSAGE" = .ok (.str statusMessage) := by
  obtain ⟨n, rfl⟩ : ∃ m, n = m + 1 := ⟨n - 1, by omega⟩
  rfl

theorem emitText_eq : emitText = .decl "output" .newList ::
  (startText.map lineStmt ++ (
  .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    call ") (.call "ccam_x64_function_label" [(.var "entry_function")]))]) ::
  .ite (.bin .eq (.field (.var "entry") "return_type") (.glob "CCAM_RETURN_INT")) [
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq $255, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    ja .Lcap_trap_exit_status")])] [] ::
  (["    movq %rax, %rdi", "    jmp .Lcap_exit"].map lineStmt ++ (
  .block [
      .decl "f" (.int 0),
      .loop (.bin .lt (.var "f") (.len (.var "functions"))) [
        .ite (.not (.call "ccam_x64_emit_function" [(.var "output"), (.var "functions"), (.var "f")])) [
          .ret (.new "CCAMNativeResult" [("ok", (.bool false)), ("assembly", (.str "")), ("error", (.str "unsupported_native_instruction_or_abi"))])] []] [.update (.var "f") .add (.int 1)]] ::
  .expr (.call "ccam_x64_emit_output_literals" [(.var "output"), (.var "functions")]) ::
  (trapLines.map lineStmt ++ (
  .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq $") (.prim .intToStr [(.bin .add (.len (.glob "CCAM_X64_EXIT_STATUS_MESSAGE")) (.int 1))])) (.str ", %rdx"))]) ::
  (exitText.map lineStmt ++ (
  .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "cap_exit_status_message: .ascii \"") (.glob "CCAM_X64_EXIT_STATUS_MESSAGE")) (.str "\\n\""))]) ::
  (counterText.map lineStmt ++ (
  .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "cap_max_steps: .quad ") (.prim .intToStr [(.var "max_steps")]))]) ::
  .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "cap_max_depth: .quad ") (.prim .intToStr [(.var "max_depth")]))]) ::
  .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "cap_stack_bytes: .quad ") (.prim .intToStr [(.var "stack_bytes")]))]) ::
  (["cap_sigpipe_action: .quad 1, 0, 0, 0", ".section .note.GNU-stack, \"\", @progbits"].map lineStmt ++ (
  .ret (.new "CCAMNativeResult" [("ok", (.bool true)), ("assembly", (.prim .join [(.var "output"), (.str "")])), ("error", (.str ""))]) :: [])))))))))))) := rfl

theorem body_eq : ccam_x64_emit_linux_elf.body = emitChecks ++ emitText := rfl

theorem strings_map (L : List String) : strings (L.map .str) = .ok L := by
  induction L with
  | nil => rfl
  | cons s L ih => simp only [List.map_cons, strings, ih, ok_bind]

/-- The lines of the first `i` functions. -/
def funcsL (fs : List Compiler.Ccam.Func) (i : Nat) : List Line := (fs.zipIdx.take i).flatMap fun (f, k) => funcL k f

theorem funcsL_succ {fs : List Compiler.Ccam.Func} {i : Nat} {f : Compiler.Ccam.Func} (h : fs[i]? = some f) :
    funcsL fs (i + 1) = funcsL fs i ++ funcL i f := by
  simp [funcsL, List.take_succ, List.getElem?_zipIdx, h]

/-- The file for the program `P`, whose entry function returns an `int` if `int`. -/
def fileText (P : Compiler.Ccam.Program) (int : Bool) (steps depth stack : Nat) : List String :=
  (startText ++ callText P.entry int).map feed ++ (lines P).map Line.text ++ (endText steps depth stack).map feed

/-- The entry function returns an `int`. -/
def entryInt (P : Compiler.Ccam.Program) : Bool := (P.funcs[P.entry]?.bind (·.retType)) == some .int

attribute [local irreducible] Ok in
/-- **The emitter.** Whenever `ccam_x64_emit_linux_elf` answers `ok`, the program passed the validator and the limits,
no function takes more than six arguments, and the assembly is the file for the program. -/
theorem emit_ok {h : Heap} {fl : Nat} {as : List Nat} {fs : List RawFunc} {entry steps depth : Int} (P : ProgIs h fl as fs)
    (hp : Plain fs) (n : Nat) :
    Ok (callN program n "ccam_x64_emit_linux_elf" [.ref fl, .int entry, .int steps, .int depth] h)
      (Answer fun s => ∃ M, Checked fs entry steps depth M ∧ (∀ f ∈ fs, f.params ≤ 6) ∧
        s = "".intercalate (fileText (decode fs entry) (entryInt (decode fs entry)) steps.toNat depth.toNat
          (stackBytes M depth.toNat))) := by
  refine ok_call_more (g := ccam_x64_emit_linux_elf) 4 rfl rfl (fun n hn => ?_) _
  have hn0 : 0 < n := by omega
  have hn1 : 1 ≤ n := by omega
  rw [body_eq]
  refine checks_ok P hn1 fun h1 v ti tr M G C => ?_
  have P1 := P.grow G
  obtain ⟨he0, fe, hfe, hp0, hret⟩ := C.prog.entry
  have he1 := (List.getElem?_eq_some_iff.1 hfe).1
  have hl := P1.length
  obtain ⟨fe', qe, hfe', E⟩ := P1.at (i := entry) ⟨he0, by omega⟩
  rw [hfe] at hfe'; cases hfe'
  generalize as.getD entry.toNat 0 = e at E
  rw [emitText_eq, execs_cons, exec_decl]
  simp only [evalE, ok_bind, andThen_next]
  rw [show h1 ++ [Obj.list []] = W (h1 ++ [.list []]) h1.length [] by simp [W]]
  have ho : h1.length < (h1 ++ [Obj.list []]).length := by simp
  have GW : ∀ L', Grows h1 (W (h1 ++ [.list []]) h1.length L') := W_grows ((Grows.refl h1).put _) (by omega)
  generalize h1 ++ [Obj.list []] = H at ho GW
  generalize ho1 : h1.length = o at ho GW ⊢
  rw [lines_exec hn1 ho rfl, List.nil_append]
  obtain ⟨en, rfl⟩ : ∃ en : Nat, entry = en := ⟨entry.toNat, by omega⟩
  obtain ⟨st, rfl⟩ : ∃ st : Nat, steps = st := ⟨steps.toNat, by have := C.steps; omega⟩
  obtain ⟨dp, rfl⟩ : ∃ dp : Nat, depth = dp := ⟨depth.toNat, by have := C.depth; omega⟩
  simp only [Int.toNat_ofNat] at hfe he1 ⊢
  -- the call of the entry function
  have hcall : ∀ R : List Stmt, (∀ L1, L1 = (startText ++ callText en (entryInt (decode fs en))).map feed →
      Ok (execs (globVal program n) (callN program n) n R (("output", .ref o) :: checkedEnv fl v ti tr e en st dp M) (W H o L1))
        (Returned (Answer fun s => ∃ M, Checked fs en st dp M ∧ (∀ f ∈ fs, f.params ≤ 6) ∧
          s = "".intercalate (fileText (decode fs en) (entryInt (decode fs en)) st dp (stackBytes M dp))))) →
      Ok (execs (globVal program n) (callN program n) n (.expr (.call "ccam_x64_line" [.var "output", .bin .add (.str "    call ")
          (.call "ccam_x64_function_label" [.var "entry_function"])]) ::
        .ite (.bin .eq (.field (.var "entry") "return_type") (.glob "CCAM_RETURN_INT"))
            [.expr (.call "ccam_x64_line" [.var "output", .str "    cmpq $255, %rax"]),
              .expr (.call "ccam_x64_line" [.var "output", .str "    ja .Lcap_trap_exit_status"])] [] ::
          (["    movq %rax, %rdi", "    jmp .Lcap_exit"].map lineStmt ++ R))
        (("output", .ref o) :: checkedEnv fl v ti tr e en st dp M) (W H o (startText.map feed)))
        (Returned (Answer fun s => ∃ M, Checked fs en st dp M ∧ (∀ f ∈ fs, f.params ≤ 6) ∧
          s = "".intercalate (fileText (decode fs en) (entryInt (decode fs en)) st dp (stackBytes M dp)))) := by
    intro R HR
    have hi : entryInt (decode fs en) = decide (fe.ret = 1) := by
      simp only [entryInt, decode, Int.toNat_ofNat, List.getElem?_map, hfe, Option.map_some', Option.some_bind, decodeFunc, retOf]
      rcases hret with r | r <;> rw [r] <;> decide
    simp only [checkedEnv, Int.toNat_ofNat] at HR ⊢
    rcases hret with r1 | r1
    all_goals
      rw [r1] at hi
      run_ok [func_label_run hn1, line_run ho hn1, (E.grow (GW _)).ret, r1, g_return_int hn0, binop]
      rw [lines_exec hn1 ho rfl]
      refine HR _ ?_
      rw [hi]
      simp only [callText, feed, List.map_append, List.map_cons, List.map_nil, List.append_assoc, List.cons_append,
        List.nil_append, decide_true, if_true, Int.reduceEq, decide_false, Bool.false_eq_true, if_false]
      text_simp []
  refine hcall _ fun L1 hL1 => ?_
  clear hcall
  simp only [checkedEnv, Int.toNat_ofNat]
  run_ok []
  refine ok_loop (fun e' h' => ∃ i : Nat, i ≤ fs.length ∧ e' = ("f", .int i) :: ("output", .ref o) :: checkedEnv fl v ti tr e en st dp M ∧
    (∀ (j : Nat) f, j < i → fs[j]? = some f → f.params ≤ 6) ∧
    Out h1 o (L1 ++ (funcsL (decode fs en).funcs i).map Line.text) h') ?_ _ _ _ ⟨0, by omega, rfl, by omega, ?_⟩
  · rintro _ h2 ⟨i, hi, rfl, h6, O2⟩
    have P2 := P1.grow O2.grows
    simp only [checkedEnv, Int.toNat_ofNat]
    run_ok [P2.list, List.length_map, Val.bool.injEq, decide_eq_false_iff_not, decide_eq_true_eq]
    refine ⟨fun h3 => ?_, fun h3 => ?_⟩
    · obtain rfl : i = fs.length := by omega
      rw [ok_seq]
      refine (literals_ok P2 hp n).mono ?_
      rintro ⟨_, h7⟩ h8
      obtain rfl : h7 = h2 := h8
      run_ok []
      have ho2 := O2.lt
      have hR := O2.lines
      rw [W_of O2.lines, lines_exec hn1 ho2 rfl]
      run_ok [g_status hn0, line_run ho2 hn1, binop, prim, lenOf]
      rw [lines_exec hn1 ho2 rfl]
      run_ok [g_status hn0, line_run ho2 hn1, binop, prim, lenOf]
      rw [lines_exec hn1 ho2 rfl]
      run_ok [g_status hn0, line_run ho2 hn1, binop, prim, lenOf]
      rw [lines_exec hn1 ho2 rfl]
      run_ok [prim, getList_ref, W_at ho2, listOf, strings_map]
      refine fun _ => ⟨_, true, _, rfl, by simp [fieldOf, get, orStuck], by simp [fieldOf, get, orStuck]; rfl, fun _ =>
        ⟨M, C, fun f hf => ?_, ?_⟩⟩
      · obtain ⟨j, hj⟩ := List.getElem?_of_mem hf
        exact h6 j f (List.getElem?_eq_some_iff.1 hj).1 hj
      · have hfl : funcsL (decode fs en).funcs fs.length = lines (decode fs en) := by
          rw [funcsL, List.take_of_length_le (by simp [decode]), lines]
        have hlen : toString ((statusMessage.length : Int) + 1) = "86" := by decide
        rw [hfl, hL1, hlen]
        simp only [show (decode fs en).entry = en from rfl, fileText, endText, List.map_append, List.map_cons, List.map_nil, List.append_assoc, List.cons_append,
          List.nil_append, feed]
        text_simp []
    · have h4 : i < fs.length := by omega
      have h5 := List.getElem?_eq_getElem h4
      have hm := List.getElem_mem h4
      have h7 : (decode fs en).funcs[i]? = some (decodeFunc fs[i]) := by simp [decode, h4]
      rw [ok_seq]
      refine (emit_function_ok O2 P1 h5 (C.prog.heads _ hm) (C.prog.bodies _ hm) (hp _ hm) n).mono ?_
      rintro ⟨_, h9⟩ ⟨b, rfl, hb⟩
      cases b with
      | false => run_ok []; exact answer_no _ _ _
      | true =>
        run_ok []
        obtain ⟨hb1, hb2⟩ := hb rfl
        refine fun _ => ⟨i + 1, by omega, rfl, fun j f hj hf => ?_, ?_⟩
        · rcases Nat.lt_succ_iff_lt_or_eq.1 hj with h8 | rfl
          · exact h6 j f h8 hf
          · rw [h5] at hf; cases hf; exact hb1
        · rw [funcsL_succ h7, List.map_append, ← List.append_assoc]; exact hb2
  · simp only [funcsL, List.take_zero, List.flatMap_nil, List.map_nil, List.append_nil]
    exact ⟨GW _, by omega, W_at ho _⟩

end CapstanVerification.Source
