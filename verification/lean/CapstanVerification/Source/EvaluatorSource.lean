-- verification/ccam_core.cap is git blob a929d58bc48e3917c454b7a24af685b5c94e2db8
-- verification/ccam_calls.cap is git blob a3a80966b0176e5a248653aca0167e25fdd08d7f
-- verification/ccam_native_x64.cap is git blob 5e589ba04064318e8064f5c5a2ff3cae17ede0a5
-- verification/ccam_direct_elf.cap is git blob 24722a53c3058dfe156e23870cd6052d64077104
-- verification/native_elf64.cap is git blob f92168e38dadcf37db04bc679b9120a9de7ae82d
-- verification/native_link_model.cap is git blob 5a9e4c77622fb0795b885088e7aca6d4e9a8ea4d
-- verification/native_rel32.cap is git blob 00b1a7cfd10513b5cac178422516d06a536092ae
-- verification/native_binary_fields.cap is git blob 63e8d8182a860e50d50f9e6a51e1a759ff42bba7
-- verification/native_alu_encoding.cap is git blob cd55cd0fc604bd25ff73e1ae8a3f1da2f6536728
import CapstanVerification.Source.Lang

/-! Written by `source_export.cap` from the Capstan source of the CCAM evaluator and emitters. Do not edit:
`check_evaluator_source.py --write` writes it again. -/

namespace CapstanVerification.Source.Evaluator

def ccam_call_machine_step : Func where
  params := ["machine"]
  body := [
    .ite (.field (.var "machine") "halted") [
      .retVoid] [],
    .ite (.bin .or (.bin .le (.field (.var "machine") "frame_depth") (.int 0)) (.bin .gt (.field (.var "machine") "frame_depth") (.len (.field (.var "machine") "frames")))) [
      .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "invalid_call_stack"), (.str ""), (.int 0), (.str "")]),
      .retVoid] [],
    .decl "active" (.index (.field (.var "machine") "frames") (.bin .sub (.field (.var "machine") "frame_depth") (.int 1))),
    .decl "fn" (.index (.field (.var "machine") "functions") (.field (.var "active") "function_index")),
    .ite (.bin .ge (.field (.var "machine") "steps") (.field (.var "machine") "max_steps")) [
      .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "step_limit_exceeded"), (.field (.var "fn") "name"), (.field (.var "active") "pc"), (.str "")]),
      .retVoid] [],
    .ite (.bin .or (.bin .lt (.field (.var "active") "pc") (.int 0)) (.bin .ge (.field (.var "active") "pc") (.len (.field (.var "fn") "instructions")))) [
      .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "invalid_program_counter"), (.field (.var "fn") "name"), (.field (.var "active") "pc"), (.str "")]),
      .retVoid] [],
    .decl "instruction" (.index (.field (.var "fn") "instructions") (.field (.var "active") "pc")),
    .decl "executing_pc" (.field (.var "active") "pc"),
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CALL")) [
      .update (.field (.var "machine") "steps") .add (.int 1),
      .decl "call_site_index" (.index (.index (.field (.var "machine") "call_site_lookup") (.field (.var "active") "function_index")) (.var "executing_pc")),
      .ite (.bin .lt (.var "call_site_index") (.int 0)) [
        .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "invalid_call_site"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
        .retVoid] [],
      .decl "site" (.index (.field (.var "fn") "call_sites") (.var "call_site_index")),
      .decl "callee" (.index (.field (.var "machine") "functions") (.field (.var "site") "callee_index")),
      .decl "argument_values" .newList,
      .block [
        .decl "i" (.int 0),
        .loop (.bin .lt (.var "i") (.len (.field (.var "site") "argument_registers"))) [
          .decl "source_index" (.index (.field (.var "site") "argument_registers") (.var "i")),
          .decl "expected_type" (.index (.field (.var "callee") "register_types") (.var "i")),
          .decl "value" (.call "ccam_register_error" [(.str "register_type_mismatch")]),
          .ite (.bin .eq (.var "expected_type") (.glob "CCAM_TYPE_INT")) [
            .assign (.var "value") (.call "ccam_register_read_int" [(.field (.var "active") "registers"), (.var "source_index")])] [
            .ite (.bin .eq (.var "expected_type") (.glob "CCAM_TYPE_BOOL")) [
              .assign (.var "value") (.call "ccam_register_read_bool" [(.field (.var "active") "registers"), (.var "source_index")])] []],
          .ite (.not (.field (.var "value") "ok")) [
            .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.field (.var "value") "trap"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
            .retVoid] [],
          .expr (.push (.var "argument_values") (.new "CCAMRegister" [("declared_type", (.var "expected_type")), ("initialized", (.bool true)), ("int_value", (.field (.var "value") "int_value")), ("bool_value", (.field (.var "value") "bool_value"))]))] [.update (.var "i") .add (.int 1)]],
      .ite (.bin .ge (.field (.var "machine") "frame_depth") (.field (.var "machine") "max_depth")) [
        .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "call_depth_exceeded"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
        .retVoid] [],
      .decl "callee_registers" (.call "ccam_registers_create" [(.field (.var "callee") "register_types")]),
      .ite (.not (.field (.var "callee_registers") "ok")) [
        .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.field (.var "callee_registers") "error"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
        .retVoid] [],
      .decl "new_registers" (.field (.var "callee_registers") "registers"),
      .block [
        .decl "i" (.int 0),
        .loop (.bin .lt (.var "i") (.len (.var "argument_values"))) [
          .decl "value" (.index (.var "argument_values") (.var "i")),
          .decl "write_error" (.str ""),
          .ite (.bin .eq (.field (.var "value") "declared_type") (.glob "CCAM_TYPE_INT")) [
            .assign (.var "write_error") (.call "ccam_register_write_int" [(.var "new_registers"), (.var "i"), (.field (.var "value") "int_value")])] [
            .assign (.var "write_error") (.call "ccam_register_write_bool" [(.var "new_registers"), (.var "i"), (.field (.var "value") "bool_value")])],
          .ite (.bin .ne (.var "write_error") (.str "")) [
            .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.var "write_error"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
            .retVoid] []] [.update (.var "i") .add (.int 1)]],
      .update (.field (.var "active") "pc") .add (.int 1),
      .assign (.index (.field (.var "machine") "frames") (.bin .sub (.field (.var "machine") "frame_depth") (.int 1))) (.var "active"),
      .ite (.bin .or (.bin .le (.field (.var "machine") "next_frame_id") (.int 0)) (.bin .eq (.field (.var "machine") "next_frame_id") (.glob "CCAM_I64_MAX"))) [
        .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "frame_identity_exhausted"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
        .retVoid] [],
      .decl "next" (.new "CCAMFrame" [("frame_id", (.field (.var "machine") "next_frame_id")), ("function_index", (.field (.var "site") "callee_index")), ("pc", (.int 0)), ("registers", (.var "new_registers")), ("caller_destination", (.field (.var "site") "destination_register")), ("caller_has_destination", (.field (.var "site") "has_destination"))]),
      .update (.field (.var "machine") "next_frame_id") .add (.int 1),
      .ite (.bin .lt (.field (.var "machine") "frame_depth") (.len (.field (.var "machine") "frames"))) [
        .assign (.index (.field (.var "machine") "frames") (.field (.var "machine") "frame_depth")) (.var "next")] [
        .expr (.push (.field (.var "machine") "frames") (.var "next"))],
      .update (.field (.var "machine") "frame_depth") .add (.int 1),
      .retVoid] [],
    .ite (.bin .or (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET")) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET_VOID"))) [
      .update (.field (.var "machine") "steps") .add (.int 1),
      .decl "has_value" (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET")),
      .decl "int_value" (.int 0),
      .decl "bool_value" (.bool false),
      .decl "value_type" (.glob "CCAM_TYPE_INT"),
      .ite (.var "has_value") [
        .ite (.bin .eq (.field (.var "fn") "return_type") (.glob "CCAM_RETURN_INT")) [
          .decl "value" (.call "ccam_register_read_int" [(.field (.var "active") "registers"), (.field (.var "instruction") "lhs")]),
          .ite (.not (.field (.var "value") "ok")) [
            .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.field (.var "value") "trap"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
            .retVoid] [],
          .assign (.var "int_value") (.field (.var "value") "int_value")] [
          .ite (.bin .eq (.field (.var "fn") "return_type") (.glob "CCAM_RETURN_BOOL")) [
            .assign (.var "value_type") (.glob "CCAM_TYPE_BOOL"),
            .decl "value" (.call "ccam_register_read_bool" [(.field (.var "active") "registers"), (.field (.var "instruction") "lhs")]),
            .ite (.not (.field (.var "value") "ok")) [
              .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.field (.var "value") "trap"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
              .retVoid] [],
            .assign (.var "bool_value") (.field (.var "value") "bool_value")] [
            .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "return_type_mismatch"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
            .retVoid]]] [
        .ite (.bin .ne (.field (.var "fn") "return_type") (.glob "CCAM_RETURN_VOID")) [
          .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "return_type_mismatch"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
          .retVoid] []],
      .decl "cleanup" (.call "ccam_mem_unwind_frame" [(.field (.var "machine") "memory"), (.field (.var "active") "frame_id")]),
      .ite (.not (.field (.var "cleanup") "ok")) [
        .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "frame_cleanup_integrity_failure"), (.field (.var "fn") "name"), (.var "executing_pc"), (.field (.var "cleanup") "error")]),
        .retVoid] [],
      .assign (.field (.var "machine") "memory") (.field (.var "cleanup") "manager"),
      .ite (.bin .eq (.field (.var "machine") "frame_depth") (.int 1)) [
        .assign (.field (.var "machine") "frame_depth") (.int 0),
        .assign (.field (.var "machine") "halted") (.bool true),
        .assign (.field (.var "machine") "halt_has_value") (.var "has_value"),
        .assign (.field (.var "machine") "halt_value") (.var "int_value"),
        .assign (.field (.var "machine") "halt_bool_value") (.var "bool_value"),
        .retVoid] [],
      .decl "caller" (.index (.field (.var "machine") "frames") (.bin .sub (.field (.var "machine") "frame_depth") (.int 2))),
      .ite (.var "has_value") [
        .ite (.bin .or (.bin .or (.not (.field (.var "active") "caller_has_destination")) (.bin .lt (.field (.var "active") "caller_destination") (.int 0))) (.bin .ge (.field (.var "active") "caller_destination") (.len (.field (.var "caller") "registers")))) [
          .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "invalid_call_destination"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
          .retVoid] [],
        .decl "expected_type" (.field (.index (.field (.var "caller") "registers") (.field (.var "active") "caller_destination")) "declared_type"),
        .ite (.bin .ne (.var "expected_type") (.var "value_type")) [
          .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "call_destination_type_mismatch"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
          .retVoid] []] [
        .ite (.field (.var "active") "caller_has_destination") [
          .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "void_call_has_destination"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
          .retVoid] []],
      .ite (.var "has_value") [
        .decl "write_error" (.str ""),
        .ite (.bin .eq (.var "value_type") (.glob "CCAM_TYPE_INT")) [
          .assign (.var "write_error") (.call "ccam_register_write_int" [(.field (.var "caller") "registers"), (.field (.var "active") "caller_destination"), (.var "int_value")])] [
          .assign (.var "write_error") (.call "ccam_register_write_bool" [(.field (.var "caller") "registers"), (.field (.var "active") "caller_destination"), (.var "bool_value")])],
        .ite (.bin .ne (.var "write_error") (.str "")) [
          .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.var "write_error"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")]),
          .retVoid] [],
        .assign (.index (.field (.var "machine") "frames") (.bin .sub (.field (.var "machine") "frame_depth") (.int 2))) (.var "caller")] [],
      .update (.field (.var "machine") "frame_depth") .sub (.int 1),
      .retVoid] [],
    .decl "frame_state" (.new "CCAMMachineState" [("registers", (.field (.var "active") "registers")), ("instructions", (.field (.var "fn") "instructions")), ("pc", (.field (.var "active") "pc")), ("steps", (.field (.var "machine") "steps")), ("max_steps", (.field (.var "machine") "max_steps")), ("halted", (.bool false)), ("halt_has_value", (.bool false)), ("halt_value", (.int 0)), ("halt_bool_value", (.bool false)), ("trap_code", (.str "")), ("trap_detail", (.str "")), ("output_bytes", (.field (.var "machine") "output_bytes")), ("max_output_bytes", (.field (.var "machine") "max_output_bytes"))]),
    .expr (.call "ccam_machine_step" [(.var "frame_state")]),
    .assign (.field (.var "machine") "steps") (.field (.var "frame_state") "steps"),
    .assign (.field (.var "machine") "output_bytes") (.field (.var "frame_state") "output_bytes"),
    .assign (.field (.var "active") "pc") (.field (.var "frame_state") "pc"),
    .assign (.index (.field (.var "machine") "frames") (.bin .sub (.field (.var "machine") "frame_depth") (.int 1))) (.var "active"),
    .ite (.field (.var "frame_state") "halted") [
      .ite (.bin .eq (.field (.var "frame_state") "trap_code") (.str "")) [
        .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.str "invalid_instruction"), (.field (.var "fn") "name"), (.var "executing_pc"), (.str "")])] [
        .assign (.var "machine") (.call "ccam_call_machine_trap" [(.var "machine"), (.field (.var "frame_state") "trap_code"), (.field (.var "fn") "name"), (.var "executing_pc"), (.field (.var "frame_state") "trap_detail")])]] []]

def ccam_call_machine_create : Func where
  params := ["functions", "entry_function", "max_steps", "max_depth"]
  body := [
    .ret (.call "ccam_call_machine_create_with_output_budget" [(.var "functions"), (.var "entry_function"), (.var "max_steps"), (.var "max_depth"), (.glob "CCAM_MAX_OUTPUT_BYTES")])]

def ccam_x64_emit_linux_elf : Func where
  params := ["functions", "entry_function", "max_steps", "max_depth"]
  body := [
    .decl "valid" (.call "ccam_validate_multi_function" [(.var "functions"), (.var "entry_function")]),
    .ite (.not (.field (.var "valid") "ok")) [
      .ret (.new "CCAMNativeResult" [("ok", (.bool false)), ("assembly", (.str "")), ("error", (.bin .add (.str "invalid_ccam:") (.field (.var "valid") "error")))])] [],
    .decl "total_native_instructions" (.int 0),
    .decl "total_native_registers" (.int 0),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "functions"))) [
        .decl "function_instructions" (.len (.field (.index (.var "functions") (.var "i")) "instructions")),
        .decl "function_registers" (.len (.field (.index (.var "functions") (.var "i")) "register_types")),
        .ite (.bin .or (.bin .gt (.var "function_instructions") (.bin .sub (.glob "CCAM_X64_MAX_NATIVE_INSTRUCTIONS") (.var "total_native_instructions"))) (.bin .gt (.var "function_registers") (.bin .sub (.glob "CCAM_X64_MAX_NATIVE_REGISTERS") (.var "total_native_registers")))) [
          .ret (.new "CCAMNativeResult" [("ok", (.bool false)), ("assembly", (.str "")), ("error", (.str "native_resource_limit"))])] [],
        .update (.var "total_native_instructions") .add (.var "function_instructions"),
        .update (.var "total_native_registers") .add (.var "function_registers")] [.update (.var "i") .add (.int 1)]],
    .ite (.bin .or (.bin .or (.bin .or (.bin .lt (.var "max_steps") (.int 0)) (.bin .gt (.var "max_steps") (.glob "CCAM_MAX_STEPS"))) (.bin .lt (.var "max_depth") (.int 1))) (.bin .gt (.var "max_depth") (.glob "CCAM_MAX_CALL_DEPTH"))) [
      .ret (.new "CCAMNativeResult" [("ok", (.bool false)), ("assembly", (.str "")), ("error", (.str "invalid_machine_limits"))])] [],
    .decl "entry" (.index (.var "functions") (.var "entry_function")),
    .ite (.bin .or (.bin .ne (.field (.var "entry") "parameter_count") (.int 0)) (.bin .and (.bin .ne (.field (.var "entry") "return_type") (.glob "CCAM_RETURN_INT")) (.bin .ne (.field (.var "entry") "return_type") (.glob "CCAM_RETURN_VOID")))) [
      .ret (.new "CCAMNativeResult" [("ok", (.bool false)), ("assembly", (.str "")), ("error", (.str "invalid_entry_signature"))])] [],
    .decl "max_frame_bytes" (.int 0),
    .block [
      .decl "f" (.int 0),
      .loop (.bin .lt (.var "f") (.len (.var "functions"))) [
        .decl "frame_bytes" (.bin .mul (.bin .div (.bin .add (.bin .mul (.len (.field (.index (.var "functions") (.var "f")) "register_types")) (.int 16)) (.int 15)) (.int 16)) (.int 16)),
        .ite (.bin .gt (.var "frame_bytes") (.var "max_frame_bytes")) [
          .assign (.var "max_frame_bytes") (.var "frame_bytes")] []] [.update (.var "f") .add (.int 1)]],
    .decl "required_stack_bytes" (.bin .mul (.bin .add (.var "max_frame_bytes") (.int 16)) (.var "max_depth")),
    .ite (.bin .gt (.var "required_stack_bytes") (.bin .sub (.glob "CCAM_X64_MAX_NATIVE_STACK_BYTES") (.int 4095))) [
      .ret (.new "CCAMNativeResult" [("ok", (.bool false)), ("assembly", (.str "")), ("error", (.str "native_stack_limit"))])] [],
    .decl "stack_bytes" (.bin .mul (.bin .div (.bin .add (.var "required_stack_bytes") (.int 4095)) (.int 4096)) (.int 4096)),
    .decl "output" .newList,
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".text")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".globl _start")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".type _start, @function")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "_start:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $9, %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    xorq %rdi, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq cap_stack_bytes(%rip), %rsi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    addq $4096, %rsi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    xorq %rdx, %rdx")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $34, %r10")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $-1, %r8")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    xorq %r9, %r9")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    syscall")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    testq %rax, %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    js .Lcap_trap_stack_allocation")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq %rax, cap_stack_base(%rip)")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $10, %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq cap_stack_base(%rip), %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    addq $4096, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq cap_stack_bytes(%rip), %rsi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $3, %rdx")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    syscall")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    testq %rax, %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    js .Lcap_trap_stack_allocation")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq cap_stack_base(%rip), %rsp")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    addq $4096, %rsp")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    addq cap_stack_bytes(%rip), %rsp")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    andq $-16, %rsp")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    xorq %rbp, %rbp")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $1, cap_depth(%rip)")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $13, %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $13, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    leaq cap_sigpipe_action(%rip), %rsi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    xorq %rdx, %rdx")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $8, %r10")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    syscall")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    testq %rax, %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    js .Lcap_trap_signal_setup")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    call ") (.call "ccam_x64_function_label" [(.var "entry_function")]))]),
    .ite (.bin .eq (.field (.var "entry") "return_type") (.glob "CCAM_RETURN_INT")) [
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq $255, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    ja .Lcap_trap_exit_status")])] [],
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq %rax, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .block [
      .decl "f" (.int 0),
      .loop (.bin .lt (.var "f") (.len (.var "functions"))) [
        .ite (.not (.call "ccam_x64_emit_function" [(.var "output"), (.var "functions"), (.var "f")])) [
          .ret (.new "CCAMNativeResult" [("ok", (.bool false)), ("assembly", (.str "")), ("error", (.str "unsupported_native_instruction_or_abi"))])] []] [.update (.var "f") .add (.int 1)]],
    .expr (.call "ccam_x64_emit_output_literals" [(.var "output"), (.var "functions")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".text")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_overflow:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $70, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_divzero:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $71, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_explicit:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $72, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_uninitialised:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $75, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_step_limit:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $73, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_call_depth:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $74, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_stack_allocation:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $75, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_output_limit:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $76, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_output_failure:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $77, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_exit_status:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $1, %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $2, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    leaq cap_exit_status_message(%rip), %rsi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq $") (.prim .intToStr [(.bin .add (.len (.glob "CCAM_X64_EXIT_STATUS_MESSAGE")) (.int 1))])) (.str ", %rdx"))]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    syscall")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $101, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_trap_signal_setup:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $78, %rdi")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_exit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".Lcap_exit:")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $60, %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    syscall")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".section .rodata")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "cap_exit_status_message: .ascii \"") (.glob "CCAM_X64_EXIT_STATUS_MESSAGE")) (.str "\\n\""))]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".bss")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".align 16")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "cap_steps: .zero 8")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "cap_depth: .zero 8")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "cap_stack_base: .zero 8")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "cap_output_count: .zero 8")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".data")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".align 8")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "cap_max_steps: .quad ") (.prim .intToStr [(.var "max_steps")]))]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "cap_max_depth: .quad ") (.prim .intToStr [(.var "max_depth")]))]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "cap_stack_bytes: .quad ") (.prim .intToStr [(.var "stack_bytes")]))]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "cap_sigpipe_action: .quad 1, 0, 0, 0")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".section .note.GNU-stack, \"\", @progbits")]),
    .ret (.new "CCAMNativeResult" [("ok", (.bool true)), ("assembly", (.prim .join [(.var "output"), (.str "")])), ("error", (.str ""))])]

def ccam_direct_elf_with_record : Func where
  params := ["functions", "entry", "max_steps", "record"]
  body := [
    .ite (.bin .or (.bin .lt (.var "max_steps") (.int 0)) (.bin .gt (.var "max_steps") (.glob "CCAM_MAX_STEPS"))) [
      .ret (.call "ccam_direct_error" [(.str "invalid_step_budget")])] [],
    .ite (.bin .or (.bin .lt (.var "entry") (.int 0)) (.bin .ge (.var "entry") (.len (.var "functions")))) [
      .ret (.call "ccam_direct_error" [(.str "direct_backend_requires_one_entry")])] [],
    .decl "entry_function" (.index (.var "functions") (.var "entry")),
    .decl "integer_entry" (.bin .and (.bin .eq (.field (.var "entry_function") "return_type") (.glob "CCAM_RETURN_INT")) (.bin .gt (.len (.field (.var "entry_function") "register_types")) (.int 0))),
    .decl "void_record_entry" (.bin .and (.var "record") (.bin .eq (.field (.var "entry_function") "return_type") (.glob "CCAM_RETURN_VOID"))),
    .ite (.bin .or (.bin .ne (.field (.var "entry_function") "parameter_count") (.int 0)) (.bin .and (.not (.var "integer_entry")) (.not (.var "void_record_entry")))) [
      .ret (.call "ccam_direct_error" [(.str "unsupported_direct_profile")])] [],
    .decl "calls" (.bin .or (.bin .gt (.len (.var "functions")) (.int 1)) (.bin .gt (.len (.field (.var "entry_function") "call_sites")) (.int 0))),
    .decl "bases" .newList,
    .decl "labels" (.int 0),
    .decl "frame_slots" (.int 0),
    .block [
      .decl "index" (.int 0),
      .loop (.bin .lt (.var "index") (.len (.var "functions"))) [
        .decl "fn" (.index (.var "functions") (.var "index")),
        .decl "registers" (.len (.field (.var "fn") "register_types")),
        .ite (.bin .or (.bin .or (.bin .gt (.var "registers") (.glob "CCAM_DIRECT_REGISTER_LIMIT")) (.bin .and (.var "calls") (.bin .gt (.var "registers") (.glob "CCAM_DIRECT_CALL_REGISTERS")))) (.bin .gt (.len (.field (.var "fn") "instructions")) (.glob "CCAM_DIRECT_INSTRUCTION_LIMIT"))) [
          .ret (.call "ccam_direct_error" [(.str "unsupported_direct_profile")])] [],
        .expr (.push (.var "bases") (.var "labels")),
        .update (.var "labels") .add (.bin .add (.len (.field (.var "fn") "instructions")) (.int 4)),
        .ite (.bin .gt (.var "labels") (.int 256)) [
          .ret (.call "ccam_direct_error" [(.str "unsupported_direct_profile")])] [],
        .ite (.bin .gt (.var "registers") (.var "frame_slots")) [
          .assign (.var "frame_slots") (.var "registers")] []] [.update (.var "index") .add (.int 1)]],
    .decl "valid" (.call "ccam_validate_multi_function" [(.var "functions"), (.var "entry")]),
    .ite (.not (.field (.var "valid") "ok")) [
      .ret (.call "ccam_direct_error" [(.field (.var "valid") "error")])] [],
    .block [
      .decl "index" (.int 0),
      .loop (.bin .lt (.var "index") (.len (.var "functions"))) [
        .decl "fn" (.index (.var "functions") (.var "index")),
        .block [
          .decl "site" (.int 0),
          .loop (.bin .lt (.var "site") (.len (.field (.var "fn") "call_sites"))) [
            .ite (.bin .eq (.field (.index (.field (.var "fn") "call_sites") (.var "site")) "callee_index") (.var "entry")) [
              .ret (.call "ccam_direct_error" [(.str "unsupported_call_to_direct_entry")])] []] [.update (.var "site") .add (.int 1)]],
        .decl "profile" (.call "ccam_direct_profile" [(.index (.var "functions") (.var "index"))]),
        .ite (.bin .ne (.var "profile") (.str "")) [
          .ret (.call "ccam_direct_error" [(.var "profile")])] []] [.update (.var "index") .add (.int 1)]],
    .decl "fixups" .newList,
    .decl "code" .newList,
    .decl "symbols" .newList,
    .decl "slot_offset" (.int 0),
    .expr (.call "ccam_direct_stack_adjust" [(.var "code"), (.bool true), (.bin .mul (.var "frame_slots") (.int 8))]),
    .expr (.push (.var "code") (.int 65)),
    .expr (.push (.var "code") (.int 185)),
    .expr (.call "native_elf_field" [(.var "code"), (.var "max_steps"), (.int 4)]),
    .ite (.var "calls") [
      .assign (.var "slot_offset") (.int 1),
      .expr (.push (.var "code") (.int 65)),
      .expr (.push (.var "code") (.int 184)),
      .expr (.call "native_elf_field" [(.var "code"), (.int 1), (.int 4)]),
      .expr (.call "ccam_direct_call" [(.var "code"), (.var "fixups"), (.index (.var "bases") (.var "entry"))]),
      .expr (.push (.var "code") (.int 15)),
      .expr (.push (.var "code") (.int 11))] [],
    .block [
      .decl "function_index" (.int 0),
      .loop (.bin .lt (.var "function_index") (.len (.var "functions"))) [
        .decl "fn" (.index (.var "functions") (.var "function_index")),
        .decl "base" (.index (.var "bases") (.var "function_index")),
        .decl "overflow" (.bin .add (.var "base") (.len (.field (.var "fn") "instructions"))),
        .decl "divzero" (.bin .add (.var "overflow") (.int 1)),
        .decl "fuel" (.bin .add (.var "overflow") (.int 2)),
        .decl "depth" (.bin .add (.var "overflow") (.int 3)),
        .block [
          .decl "pc" (.int 0),
          .loop (.bin .lt (.var "pc") (.len (.field (.var "fn") "instructions"))) [
            .decl "ins" (.index (.field (.var "fn") "instructions") (.var "pc")),
            .decl "op" (.field (.var "ins") "op"),
            .expr (.push (.var "symbols") (.new "NativeSymbol" [("id", (.bin .add (.var "base") (.var "pc"))), ("offset", (.len (.var "code")))])),
            .ite (.var "record") [
              .expr (.push (.var "code") (.int 65)),
              .expr (.push (.var "code") (.int 186)),
              .expr (.call "native_elf_field" [(.var "code"), (.var "pc"), (.int 4)])] [],
            .expr (.push (.var "code") (.int 69)),
            .expr (.push (.var "code") (.int 133)),
            .expr (.push (.var "code") (.int 201)),
            .expr (.call "ccam_direct_fixup" [(.var "code"), (.var "fixups"), (.int 132), (.var "fuel")]),
            .expr (.push (.var "code") (.int 65)),
            .expr (.push (.var "code") (.int 255)),
            .expr (.push (.var "code") (.int 201)),
            .ite (.bin .eq (.var "op") (.glob "CCAM_OP_JUMP")) [
              .expr (.call "ccam_direct_jump" [(.var "code"), (.var "fixups"), (.bin .add (.var "base") (.field (.var "ins") "target"))]),
              .cont] [],
            .ite (.bin .eq (.var "op") (.glob "CCAM_OP_TRAP")) [
              .ite (.var "record") [
                .expr (.call "ccam_direct_record" [(.var "code"), (.var "max_steps"), (.int 2), (.int 8), (.var "function_index"), (.field (.var "fn") "name"), (.field (.var "ins") "reason")])] [
                .expr (.call "ccam_direct_exit" [(.var "code"), (.int 72)])],
              .cont] [],
            .ite (.bin .eq (.var "op") (.glob "CCAM_OP_CALL")) [
              .decl "site" (.call "ccam_direct_call_site" [(.var "fn"), (.var "pc")]),
              .expr (.push (.var "code") (.int 65)),
              .expr (.push (.var "code") (.int 131)),
              .expr (.push (.var "code") (.int 248)),
              .expr (.push (.var "code") (.glob "CCAM_DIRECT_CALL_DEPTH")),
              .expr (.call "ccam_direct_fixup" [(.var "code"), (.var "fixups"), (.int 131), (.var "depth")]),
              .expr (.call "ccam_direct_stack_adjust" [(.var "code"), (.bool true), (.bin .mul (.var "frame_slots") (.int 8))]),
              .block [
                .decl "arg" (.int 0),
                .loop (.bin .lt (.var "arg") (.len (.field (.var "site") "argument_registers"))) [
                  .expr (.call "ccam_direct_slot" [(.var "code"), (.bool true), (.int 0), (.bin .add (.bin .add (.var "frame_slots") (.var "slot_offset")) (.index (.field (.var "site") "argument_registers") (.var "arg")))]),
                  .expr (.call "ccam_direct_slot" [(.var "code"), (.bool false), (.int 0), (.var "arg")])] [.update (.var "arg") .add (.int 1)]],
              .expr (.push (.var "code") (.int 65)),
              .expr (.push (.var "code") (.int 255)),
              .expr (.push (.var "code") (.int 192)),
              .expr (.call "ccam_direct_call" [(.var "code"), (.var "fixups"), (.index (.var "bases") (.field (.var "site") "callee_index"))]),
              .expr (.push (.var "code") (.int 65)),
              .expr (.push (.var "code") (.int 255)),
              .expr (.push (.var "code") (.int 200)),
              .expr (.call "ccam_direct_stack_adjust" [(.var "code"), (.bool false), (.bin .mul (.var "frame_slots") (.int 8))]),
              .ite (.field (.var "site") "has_destination") [
                .expr (.call "ccam_direct_slot" [(.var "code"), (.bool false), (.int 0), (.bin .add (.var "slot_offset") (.field (.var "site") "destination_register"))])] [],
              .cont] [],
            .ite (.bin .eq (.var "op") (.glob "CCAM_OP_RET_VOID")) [
              .ite (.bin .ne (.var "function_index") (.var "entry")) [
                .expr (.push (.var "code") (.int 195))] [
                .expr (.call "ccam_direct_record" [(.var "code"), (.var "max_steps"), (.int 1), (.int 0), (.int 0), (.str ""), (.str "")])],
              .cont] [],
            .ite (.bin .eq (.var "op") (.glob "CCAM_OP_CONST_I")) [
              .expr (.call "ccam_direct_movabs" [(.var "code"), (.int 0), (.field (.var "ins") "int_value")])] [
              .ite (.bin .eq (.var "op") (.glob "CCAM_OP_CONST_B")) [
                .decl "value" (.int 0),
                .ite (.field (.var "ins") "bool_value") [
                  .assign (.var "value") (.int 1)] [],
                .expr (.call "ccam_direct_movabs" [(.var "code"), (.int 0), (.var "value")])] [
                .decl "source" (.field (.var "ins") "lhs"),
                .ite (.bin .eq (.var "op") (.glob "CCAM_OP_MOVE")) [
                  .assign (.var "source") (.field (.var "ins") "src")] [],
                .expr (.call "ccam_direct_slot" [(.var "code"), (.bool true), (.int 0), (.bin .add (.var "slot_offset") (.var "source"))]),
                .ite (.bin .eq (.var "op") (.glob "CCAM_OP_RET")) [
                  .ite (.bin .ne (.var "function_index") (.var "entry")) [
                    .expr (.push (.var "code") (.int 195))] [
                    .ite (.var "record") [
                      .expr (.call "ccam_direct_record" [(.var "code"), (.var "max_steps"), (.int 0), (.int 0), (.int 0), (.str ""), (.str "")])] [
                      .expr (.push (.var "code") (.int 80)),
                      .expr (.call "ccam_direct_write_result" [(.var "code"), (.int 8), (.int 77)])]],
                  .cont] [],
                .ite (.bin .eq (.var "op") (.glob "CCAM_OP_BRANCH")) [
                  .expr (.push (.var "code") (.int 72)),
                  .expr (.push (.var "code") (.int 133)),
                  .expr (.push (.var "code") (.int 192)),
                  .expr (.call "ccam_direct_fixup" [(.var "code"), (.var "fixups"), (.int 133), (.bin .add (.var "base") (.field (.var "ins") "if_true"))]),
                  .expr (.call "ccam_direct_jump" [(.var "code"), (.var "fixups"), (.bin .add (.var "base") (.field (.var "ins") "if_false"))]),
                  .cont] [],
                .ite (.bin .eq (.var "op") (.glob "CCAM_OP_NOT_B")) [
                  .expr (.push (.var "code") (.int 131)),
                  .expr (.push (.var "code") (.int 240)),
                  .expr (.push (.var "code") (.int 1))] [
                  .ite (.bin .ne (.var "op") (.glob "CCAM_OP_MOVE")) [
                    .expr (.call "ccam_direct_slot" [(.var "code"), (.bool true), (.int 1), (.bin .add (.var "slot_offset") (.field (.var "ins") "rhs"))]),
                    .expr (.call "ccam_direct_binary" [(.var "code"), (.var "fixups"), (.var "op"), (.var "overflow"), (.var "divzero")])] []]]],
            .expr (.call "ccam_direct_slot" [(.var "code"), (.bool false), (.int 0), (.bin .add (.var "slot_offset") (.field (.var "ins") "dst"))])] [.update (.var "pc") .add (.int 1)]],
        .expr (.push (.var "symbols") (.new "NativeSymbol" [("id", (.var "overflow")), ("offset", (.len (.var "code")))])),
        .expr (.call "ccam_direct_terminal_trap" [(.var "code"), (.var "record"), (.var "max_steps"), (.int 1), (.var "function_index"), (.field (.var "fn") "name"), (.int 70)]),
        .expr (.push (.var "symbols") (.new "NativeSymbol" [("id", (.var "divzero")), ("offset", (.len (.var "code")))])),
        .expr (.call "ccam_direct_terminal_trap" [(.var "code"), (.var "record"), (.var "max_steps"), (.int 2), (.var "function_index"), (.field (.var "fn") "name"), (.int 71)]),
        .expr (.push (.var "symbols") (.new "NativeSymbol" [("id", (.var "fuel")), ("offset", (.len (.var "code")))])),
        .expr (.call "ccam_direct_terminal_trap" [(.var "code"), (.var "record"), (.var "max_steps"), (.int 6), (.var "function_index"), (.field (.var "fn") "name"), (.int 73)]),
        .expr (.push (.var "symbols") (.new "NativeSymbol" [("id", (.var "depth")), ("offset", (.len (.var "code")))])),
        .expr (.call "ccam_direct_terminal_trap" [(.var "code"), (.var "record"), (.var "max_steps"), (.int 7), (.var "function_index"), (.field (.var "fn") "name"), (.int 74)])] [.update (.var "function_index") .add (.int 1)]],
    .decl "linked" (.call "native_link_image" [(.var "code"), (.var "symbols"), (.var "fixups")]),
    .ite (.not (.field (.var "linked") "ok")) [
      .ret (.call "ccam_direct_error" [(.str "direct_relocation_failed")])] [],
    .decl "image" (.call "native_elf64_image_with_stack" [(.field (.var "linked") "bytes"), (.int 0), (.bool true)]),
    .ite (.not (.field (.var "image") "ok")) [
      .ret (.call "ccam_direct_error" [(.str "direct_elf_failed")])] [],
    .ret (.new "CCAMDirectResult" [("ok", (.bool true)), ("bytes", (.field (.var "image") "bytes")), ("error", (.str ""))])]

def ccam_call_machine_trap : Func where
  params := ["machine", "code", "function_name", "pc", "detail"]
  body := [
    .decl "cleanup_depth" (.field (.var "machine") "frame_depth"),
    .ite (.bin .gt (.var "cleanup_depth") (.len (.field (.var "machine") "frames"))) [
      .assign (.var "cleanup_depth") (.len (.field (.var "machine") "frames")),
      .assign (.var "code") (.str "invalid_call_stack")] [],
    .ite (.bin .lt (.var "cleanup_depth") (.int 0)) [
      .assign (.var "cleanup_depth") (.int 0)] [],
    .block [
      .decl "frame_index" (.bin .sub (.var "cleanup_depth") (.int 1)),
      .loop (.bin .ge (.var "frame_index") (.int 0)) [
        .decl "frame" (.index (.field (.var "machine") "frames") (.var "frame_index")),
        .decl "cleanup" (.call "ccam_mem_unwind_frame" [(.field (.var "machine") "memory"), (.field (.var "frame") "frame_id")]),
        .ite (.not (.field (.var "cleanup") "ok")) [
          .assign (.var "code") (.str "frame_cleanup_integrity_failure"),
          .assign (.var "detail") (.field (.var "cleanup") "error")] [
          .assign (.field (.var "machine") "memory") (.field (.var "cleanup") "manager")]] [.update (.var "frame_index") .sub (.int 1)]],
    .assign (.field (.var "machine") "frame_depth") (.int 0),
    .assign (.field (.var "machine") "halted") (.bool true),
    .assign (.field (.var "machine") "halt_has_value") (.bool false),
    .assign (.field (.var "machine") "trap_code") (.var "code"),
    .assign (.field (.var "machine") "trap_function") (.var "function_name"),
    .assign (.field (.var "machine") "trap_pc") (.var "pc"),
    .assign (.field (.var "machine") "trap_detail") (.var "detail"),
    .ret (.var "machine")]

def ccam_register_error : Func where
  params := ["trap"]
  body := [
    .ret (.new "CCAMRegisterResult" [("ok", (.bool false)), ("int_value", (.int 0)), ("bool_value", (.bool false)), ("trap", (.var "trap"))])]

def ccam_register_read_int : Func where
  params := ["registers", "index"]
  body := [
    .ite (.bin .or (.bin .lt (.var "index") (.int 0)) (.bin .ge (.var "index") (.len (.var "registers")))) [
      .ret (.call "ccam_register_error" [(.str "invalid_register")])] [],
    .decl "reg" (.index (.var "registers") (.var "index")),
    .ite (.not (.field (.var "reg") "initialized")) [
      .ret (.call "ccam_register_error" [(.str "uninitialised_register")])] [],
    .ite (.bin .ne (.field (.var "reg") "declared_type") (.glob "CCAM_TYPE_INT")) [
      .ret (.call "ccam_register_error" [(.str "register_type_mismatch")])] [],
    .ret (.call "ccam_register_int" [(.field (.var "reg") "int_value")])]

def ccam_register_read_bool : Func where
  params := ["registers", "index"]
  body := [
    .ite (.bin .or (.bin .lt (.var "index") (.int 0)) (.bin .ge (.var "index") (.len (.var "registers")))) [
      .ret (.call "ccam_register_error" [(.str "invalid_register")])] [],
    .decl "reg" (.index (.var "registers") (.var "index")),
    .ite (.not (.field (.var "reg") "initialized")) [
      .ret (.call "ccam_register_error" [(.str "uninitialised_register")])] [],
    .ite (.bin .ne (.field (.var "reg") "declared_type") (.glob "CCAM_TYPE_BOOL")) [
      .ret (.call "ccam_register_error" [(.str "register_type_mismatch")])] [],
    .ret (.call "ccam_register_bool" [(.field (.var "reg") "bool_value")])]

def ccam_registers_create : Func where
  params := ["types"]
  body := [
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "types"))) [
        .decl "declared_type" (.index (.var "types") (.var "i")),
        .ite (.bin .and (.bin .ne (.var "declared_type") (.glob "CCAM_TYPE_INT")) (.bin .ne (.var "declared_type") (.glob "CCAM_TYPE_BOOL"))) [
          .decl "empty" .newList,
          .ret (.new "CCAMRegisterFileResult" [("ok", (.bool false)), ("registers", (.var "empty")), ("error", (.str "invalid_register_type"))])] []] [.update (.var "i") .add (.int 1)]],
    .decl "registers" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "types"))) [
        .decl "declared_type" (.index (.var "types") (.var "i")),
        .decl "reg" (.new "CCAMRegister" [("declared_type", (.var "declared_type")), ("initialized", (.bool false)), ("int_value", (.int 0)), ("bool_value", (.bool false))]),
        .expr (.push (.var "registers") (.var "reg"))] [.update (.var "i") .add (.int 1)]],
    .ret (.new "CCAMRegisterFileResult" [("ok", (.bool true)), ("registers", (.var "registers")), ("error", (.str ""))])]

def ccam_register_write_int : Func where
  params := ["registers", "index", "value"]
  body := [
    .ite (.bin .or (.bin .lt (.var "index") (.int 0)) (.bin .ge (.var "index") (.len (.var "registers")))) [
      .ret (.str "invalid_register")] [],
    .decl "reg" (.index (.var "registers") (.var "index")),
    .ite (.bin .ne (.field (.var "reg") "declared_type") (.glob "CCAM_TYPE_INT")) [
      .ret (.str "register_type_mismatch")] [],
    .assign (.field (.var "reg") "int_value") (.var "value"),
    .assign (.field (.var "reg") "initialized") (.bool true),
    .ret (.str "")]

def ccam_register_write_bool : Func where
  params := ["registers", "index", "value"]
  body := [
    .ite (.bin .or (.bin .lt (.var "index") (.int 0)) (.bin .ge (.var "index") (.len (.var "registers")))) [
      .ret (.str "invalid_register")] [],
    .decl "reg" (.index (.var "registers") (.var "index")),
    .ite (.bin .ne (.field (.var "reg") "declared_type") (.glob "CCAM_TYPE_BOOL")) [
      .ret (.str "register_type_mismatch")] [],
    .assign (.field (.var "reg") "bool_value") (.var "value"),
    .assign (.field (.var "reg") "initialized") (.bool true),
    .ret (.str "")]

def ccam_mem_unwind_frame : Func where
  params := ["manager", "owner_frame"]
  body := [
    .ite (.bin .le (.var "owner_frame") (.int 0)) [
      .ret (.new "CCAMMemUnwindResult" [("ok", (.bool false)), ("manager", (.var "manager")), ("closed_regions", (.int 0)), ("error", (.str "invalid_frame_owner"))])] [],
    .ite (.not (.call "ccam_mem_manager_valid" [(.var "manager")])) [
      .ret (.new "CCAMMemUnwindResult" [("ok", (.bool false)), ("manager", (.var "manager")), ("closed_regions", (.int 0)), ("error", (.str "invalid_memory_manager"))])] [],
    .decl "release_capacity" (.int 0),
    .decl "close_count" (.int 0),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "manager") "regions"))) [
        .decl "region" (.index (.field (.var "manager") "regions") (.var "i")),
        .ite (.bin .and (.field (.var "region") "open") (.bin .eq (.field (.var "region") "owner_frame") (.var "owner_frame"))) [
          .ite (.bin .or (.bin .lt (.field (.var "region") "capacity") (.int 0)) (.bin .ne (.len (.field (.var "region") "bytes")) (.field (.var "region") "capacity"))) [
            .ret (.new "CCAMMemUnwindResult" [("ok", (.bool false)), ("manager", (.var "manager")), ("closed_regions", (.int 0)), ("error", (.str "region_metadata_corrupt"))])] [],
          .decl "sum" (.call "ccam_add" [(.var "release_capacity"), (.field (.var "region") "capacity")]),
          .ite (.not (.field (.var "sum") "ok")) [
            .ret (.new "CCAMMemUnwindResult" [("ok", (.bool false)), ("manager", (.var "manager")), ("closed_regions", (.int 0)), ("error", (.str "scratch_arithmetic_overflow"))])] [],
          .assign (.var "release_capacity") (.field (.var "sum") "value"),
          .update (.var "close_count") .add (.int 1)] []] [.update (.var "i") .add (.int 1)]],
    .ite (.bin .or (.bin .gt (.var "close_count") (.field (.var "manager") "live_regions")) (.bin .gt (.var "release_capacity") (.field (.var "manager") "live_capacity"))) [
      .ret (.new "CCAMMemUnwindResult" [("ok", (.bool false)), ("manager", (.var "manager")), ("closed_regions", (.int 0)), ("error", (.str "region_accounting_corrupt"))])] [],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "manager") "regions"))) [
        .decl "region" (.index (.field (.var "manager") "regions") (.var "i")),
        .ite (.bin .and (.field (.var "region") "open") (.bin .eq (.field (.var "region") "owner_frame") (.var "owner_frame"))) [
          .block [
            .decl "byte_index" (.int 0),
            .loop (.bin .lt (.var "byte_index") (.len (.field (.var "region") "bytes"))) [
              .assign (.index (.field (.var "region") "bytes") (.var "byte_index")) (.int 0)] [.update (.var "byte_index") .add (.int 1)]],
          .assign (.field (.var "region") "open") (.bool false),
          .assign (.field (.var "region") "used") (.int 0),
          .assign (.field (.var "region") "generation") (.int 0),
          .assign (.field (.var "region") "capacity") (.int 0),
          .assign (.index (.field (.var "manager") "regions") (.var "i")) (.var "region")] []] [.update (.var "i") .add (.int 1)]],
    .update (.field (.var "manager") "live_regions") .sub (.var "close_count"),
    .update (.field (.var "manager") "live_capacity") .sub (.var "release_capacity"),
    .ret (.new "CCAMMemUnwindResult" [("ok", (.bool true)), ("manager", (.var "manager")), ("closed_regions", (.var "close_count")), ("error", (.str ""))])]

def ccam_machine_step : Func where
  params := ["state"]
  body := [
    .ite (.field (.var "state") "halted") [
      .retVoid] [],
    .ite (.bin .ge (.field (.var "state") "steps") (.field (.var "state") "max_steps")) [
      .expr (.call "ccam_machine_trap" [(.var "state"), (.str "step_limit_exceeded")]),
      .retVoid] [],
    .ite (.bin .or (.bin .lt (.field (.var "state") "pc") (.int 0)) (.bin .ge (.field (.var "state") "pc") (.len (.field (.var "state") "instructions")))) [
      .expr (.call "ccam_machine_trap" [(.var "state"), (.str "invalid_program_counter")]),
      .retVoid] [],
    .decl "instruction" (.index (.field (.var "state") "instructions") (.field (.var "state") "pc")),
    .update (.field (.var "state") "steps") .add (.int 1),
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_EMIT_BYTES")) [
      .ite (.bin .or (.bin .gt (.len (.field (.var "state") "output_bytes")) (.field (.var "state") "max_output_bytes")) (.bin .gt (.len (.field (.var "instruction") "byte_data")) (.bin .sub (.field (.var "state") "max_output_bytes") (.len (.field (.var "state") "output_bytes"))))) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.str "output_limit")]),
        .retVoid] [],
      .block [
        .decl "i" (.int 0),
        .loop (.bin .lt (.var "i") (.len (.field (.var "instruction") "byte_data"))) [
          .decl "value" (.index (.field (.var "instruction") "byte_data") (.var "i")),
          .ite (.bin .or (.bin .lt (.var "value") (.int 0)) (.bin .gt (.var "value") (.int 255))) [
            .expr (.call "ccam_machine_trap" [(.var "state"), (.str "invalid_instruction")]),
            .retVoid] []] [.update (.var "i") .add (.int 1)]],
      .block [
        .decl "i" (.int 0),
        .loop (.bin .lt (.var "i") (.len (.field (.var "instruction") "byte_data"))) [
          .expr (.push (.field (.var "state") "output_bytes") (.index (.field (.var "instruction") "byte_data") (.var "i")))] [.update (.var "i") .add (.int 1)]],
      .expr (.call "ccam_machine_advance" [(.var "state")]),
      .retVoid] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_MOVE")) [
      .ite (.bin .or (.bin .or (.bin .or (.bin .lt (.field (.var "instruction") "src") (.int 0)) (.bin .ge (.field (.var "instruction") "src") (.len (.field (.var "state") "registers")))) (.bin .lt (.field (.var "instruction") "dst") (.int 0))) (.bin .ge (.field (.var "instruction") "dst") (.len (.field (.var "state") "registers")))) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.str "invalid_register")]),
        .retVoid] [],
      .decl "source" (.index (.field (.var "state") "registers") (.field (.var "instruction") "src")),
      .decl "destination" (.index (.field (.var "state") "registers") (.field (.var "instruction") "dst")),
      .ite (.not (.field (.var "source") "initialized")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.str "uninitialised_register")]),
        .retVoid] [],
      .ite (.bin .ne (.field (.var "source") "declared_type") (.field (.var "destination") "declared_type")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.str "register_type_mismatch")]),
        .retVoid] [],
      .decl "error" (.str ""),
      .ite (.bin .eq (.field (.var "source") "declared_type") (.glob "CCAM_TYPE_INT")) [
        .assign (.var "error") (.call "ccam_register_write_int" [(.field (.var "state") "registers"), (.field (.var "instruction") "dst"), (.field (.var "source") "int_value")])] [
        .ite (.bin .eq (.field (.var "source") "declared_type") (.glob "CCAM_TYPE_BOOL")) [
          .assign (.var "error") (.call "ccam_register_write_bool" [(.field (.var "state") "registers"), (.field (.var "instruction") "dst"), (.field (.var "source") "bool_value")])] [
          .expr (.call "ccam_machine_trap" [(.var "state"), (.str "register_type_mismatch")]),
          .retVoid]],
      .ite (.bin .ne (.var "error") (.str "")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.var "error")]),
        .retVoid] [],
      .expr (.call "ccam_machine_advance" [(.var "state")]),
      .retVoid] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CONST_I")) [
      .decl "error" (.call "ccam_register_write_int" [(.field (.var "state") "registers"), (.field (.var "instruction") "dst"), (.field (.var "instruction") "int_value")]),
      .ite (.bin .ne (.var "error") (.str "")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.var "error")]),
        .retVoid] [],
      .expr (.call "ccam_machine_advance" [(.var "state")]),
      .retVoid] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CONST_B")) [
      .decl "error" (.call "ccam_register_write_bool" [(.field (.var "state") "registers"), (.field (.var "instruction") "dst"), (.field (.var "instruction") "bool_value")]),
      .ite (.bin .ne (.var "error") (.str "")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.var "error")]),
        .retVoid] [],
      .expr (.call "ccam_machine_advance" [(.var "state")]),
      .retVoid] [],
    .ite (.bin .or (.bin .or (.bin .or (.bin .or (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_ADD_I")) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_SUB_I"))) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_MUL_I"))) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_DIV_I"))) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_REM_I"))) [
      .decl "lhs" (.call "ccam_register_read_int" [(.field (.var "state") "registers"), (.field (.var "instruction") "lhs")]),
      .ite (.not (.field (.var "lhs") "ok")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.field (.var "lhs") "trap")]),
        .retVoid] [],
      .decl "rhs" (.call "ccam_register_read_int" [(.field (.var "state") "registers"), (.field (.var "instruction") "rhs")]),
      .ite (.not (.field (.var "rhs") "ok")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.field (.var "rhs") "trap")]),
        .retVoid] [],
      .decl "result" (.call "ccam_add" [(.int 0), (.int 0)]),
      .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_ADD_I")) [
        .assign (.var "result") (.call "ccam_add" [(.field (.var "lhs") "int_value"), (.field (.var "rhs") "int_value")])] [
        .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_SUB_I")) [
          .assign (.var "result") (.call "ccam_sub" [(.field (.var "lhs") "int_value"), (.field (.var "rhs") "int_value")])] [
          .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_MUL_I")) [
            .assign (.var "result") (.call "ccam_mul" [(.field (.var "lhs") "int_value"), (.field (.var "rhs") "int_value")])] [
            .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_DIV_I")) [
              .assign (.var "result") (.call "ccam_div" [(.field (.var "lhs") "int_value"), (.field (.var "rhs") "int_value")])] [
              .assign (.var "result") (.call "ccam_rem" [(.field (.var "lhs") "int_value"), (.field (.var "rhs") "int_value")])]]]],
      .ite (.not (.field (.var "result") "ok")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.field (.var "result") "trap")]),
        .retVoid] [],
      .decl "error" (.call "ccam_register_write_int" [(.field (.var "state") "registers"), (.field (.var "instruction") "dst"), (.field (.var "result") "value")]),
      .ite (.bin .ne (.var "error") (.str "")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.var "error")]),
        .retVoid] [],
      .expr (.call "ccam_machine_advance" [(.var "state")]),
      .retVoid] [],
    .ite (.bin .or (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_EQ_I")) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_LT_I"))) [
      .decl "lhs" (.call "ccam_register_read_int" [(.field (.var "state") "registers"), (.field (.var "instruction") "lhs")]),
      .ite (.not (.field (.var "lhs") "ok")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.field (.var "lhs") "trap")]),
        .retVoid] [],
      .decl "rhs" (.call "ccam_register_read_int" [(.field (.var "state") "registers"), (.field (.var "instruction") "rhs")]),
      .ite (.not (.field (.var "rhs") "ok")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.field (.var "rhs") "trap")]),
        .retVoid] [],
      .decl "value" (.bin .eq (.field (.var "lhs") "int_value") (.field (.var "rhs") "int_value")),
      .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_LT_I")) [
        .assign (.var "value") (.bin .lt (.field (.var "lhs") "int_value") (.field (.var "rhs") "int_value"))] [],
      .decl "error" (.call "ccam_register_write_bool" [(.field (.var "state") "registers"), (.field (.var "instruction") "dst"), (.var "value")]),
      .ite (.bin .ne (.var "error") (.str "")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.var "error")]),
        .retVoid] [],
      .expr (.call "ccam_machine_advance" [(.var "state")]),
      .retVoid] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_NOT_B")) [
      .decl "source" (.call "ccam_register_read_bool" [(.field (.var "state") "registers"), (.field (.var "instruction") "lhs")]),
      .ite (.not (.field (.var "source") "ok")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.field (.var "source") "trap")]),
        .retVoid] [],
      .decl "error" (.call "ccam_register_write_bool" [(.field (.var "state") "registers"), (.field (.var "instruction") "dst"), (.not (.field (.var "source") "bool_value"))]),
      .ite (.bin .ne (.var "error") (.str "")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.var "error")]),
        .retVoid] [],
      .expr (.call "ccam_machine_advance" [(.var "state")]),
      .retVoid] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_JUMP")) [
      .assign (.field (.var "state") "pc") (.field (.var "instruction") "target"),
      .retVoid] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_BRANCH")) [
      .decl "condition" (.call "ccam_register_read_bool" [(.field (.var "state") "registers"), (.field (.var "instruction") "lhs")]),
      .ite (.not (.field (.var "condition") "ok")) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.field (.var "condition") "trap")]),
        .retVoid] [],
      .ite (.field (.var "condition") "bool_value") [
        .assign (.field (.var "state") "pc") (.field (.var "instruction") "if_true")] [
        .assign (.field (.var "state") "pc") (.field (.var "instruction") "if_false")],
      .retVoid] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET")) [
      .ite (.bin .or (.bin .lt (.field (.var "instruction") "lhs") (.int 0)) (.bin .ge (.field (.var "instruction") "lhs") (.len (.field (.var "state") "registers")))) [
        .expr (.call "ccam_machine_trap" [(.var "state"), (.str "invalid_register")]),
        .retVoid] [],
      .decl "source" (.index (.field (.var "state") "registers") (.field (.var "instruction") "lhs")),
      .ite (.bin .eq (.field (.var "source") "declared_type") (.glob "CCAM_TYPE_INT")) [
        .decl "value" (.call "ccam_register_read_int" [(.field (.var "state") "registers"), (.field (.var "instruction") "lhs")]),
        .ite (.not (.field (.var "value") "ok")) [
          .expr (.call "ccam_machine_trap" [(.var "state"), (.field (.var "value") "trap")]),
          .retVoid] [],
        .assign (.field (.var "state") "halt_value") (.field (.var "value") "int_value"),
        .assign (.field (.var "state") "halt_bool_value") (.bool false)] [
        .ite (.bin .eq (.field (.var "source") "declared_type") (.glob "CCAM_TYPE_BOOL")) [
          .decl "value" (.call "ccam_register_read_bool" [(.field (.var "state") "registers"), (.field (.var "instruction") "lhs")]),
          .ite (.not (.field (.var "value") "ok")) [
            .expr (.call "ccam_machine_trap" [(.var "state"), (.field (.var "value") "trap")]),
            .retVoid] [],
          .assign (.field (.var "state") "halt_value") (.int 0),
          .assign (.field (.var "state") "halt_bool_value") (.field (.var "value") "bool_value")] [
          .expr (.call "ccam_machine_trap" [(.var "state"), (.str "register_type_mismatch")]),
          .retVoid]],
      .assign (.field (.var "state") "halted") (.bool true),
      .assign (.field (.var "state") "halt_has_value") (.bool true),
      .retVoid] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET_VOID")) [
      .assign (.field (.var "state") "halted") (.bool true),
      .assign (.field (.var "state") "halt_has_value") (.bool false),
      .retVoid] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_TRAP")) [
      .assign (.field (.var "state") "halted") (.bool true),
      .assign (.field (.var "state") "halt_has_value") (.bool false),
      .assign (.field (.var "state") "trap_code") (.str "explicit_trap"),
      .assign (.field (.var "state") "trap_detail") (.field (.var "instruction") "reason"),
      .retVoid] [],
    .expr (.call "ccam_machine_trap" [(.var "state"), (.str "invalid_instruction")])]

def ccam_call_machine_create_with_output_budget : Func where
  params := ["functions", "entry_function", "max_steps", "max_depth", "max_output_bytes"]
  body := [
    .ite (.bin .or (.bin .lt (.var "max_output_bytes") (.int 0)) (.bin .gt (.var "max_output_bytes") (.glob "CCAM_MAX_OUTPUT_BYTES"))) [
      .ret (.new "CCAMCallMachineCreateResult" [("ok", (.bool false)), ("machine", (.call "ccam_empty_call_machine" [])), ("error", (.str "invalid_output_limit"))])] [],
    .ite (.bin .lt (.var "max_steps") (.int 0)) [
      .ret (.new "CCAMCallMachineCreateResult" [("ok", (.bool false)), ("machine", (.call "ccam_empty_call_machine" [])), ("error", (.str "invalid_step_limit"))])] [],
    .ite (.bin .gt (.var "max_steps") (.glob "CCAM_MAX_STEPS")) [
      .ret (.new "CCAMCallMachineCreateResult" [("ok", (.bool false)), ("machine", (.call "ccam_empty_call_machine" [])), ("error", (.str "configured_step_limit_too_large"))])] [],
    .ite (.bin .lt (.var "max_depth") (.int 1)) [
      .ret (.new "CCAMCallMachineCreateResult" [("ok", (.bool false)), ("machine", (.call "ccam_empty_call_machine" [])), ("error", (.str "invalid_call_depth_limit"))])] [],
    .ite (.bin .gt (.var "max_depth") (.glob "CCAM_MAX_CALL_DEPTH")) [
      .ret (.new "CCAMCallMachineCreateResult" [("ok", (.bool false)), ("machine", (.call "ccam_empty_call_machine" [])), ("error", (.str "configured_call_depth_too_large"))])] [],
    .decl "validation" (.call "ccam_validate_multi_function" [(.var "functions"), (.var "entry_function")]),
    .ite (.not (.field (.var "validation") "ok")) [
      .ret (.new "CCAMCallMachineCreateResult" [("ok", (.bool false)), ("machine", (.call "ccam_empty_call_machine" [])), ("error", (.field (.var "validation") "error"))])] [],
    .decl "program" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "functions"))) [
        .expr (.push (.var "program") (.call "ccam_copy_function" [(.index (.var "functions") (.var "i"))]))] [.update (.var "i") .add (.int 1)]],
    .decl "entry" (.index (.var "program") (.var "entry_function")),
    .decl "registers" (.call "ccam_registers_create" [(.field (.var "entry") "register_types")]),
    .ite (.not (.field (.var "registers") "ok")) [
      .ret (.new "CCAMCallMachineCreateResult" [("ok", (.bool false)), ("machine", (.call "ccam_empty_call_machine" [])), ("error", (.field (.var "registers") "error"))])] [],
    .decl "call_site_lookup" .newList,
    .block [
      .decl "function_index" (.int 0),
      .loop (.bin .lt (.var "function_index") (.len (.var "program"))) [
        .decl "fn" (.index (.var "program") (.var "function_index")),
        .decl "indices" .newList,
        .block [
          .decl "pc" (.int 0),
          .loop (.bin .lt (.var "pc") (.len (.field (.var "fn") "instructions"))) [
            .expr (.push (.var "indices") (.neg (.int 1)))] [.update (.var "pc") .add (.int 1)]],
        .block [
          .decl "site_index" (.int 0),
          .loop (.bin .lt (.var "site_index") (.len (.field (.var "fn") "call_sites"))) [
            .decl "pc" (.field (.index (.field (.var "fn") "call_sites") (.var "site_index")) "instruction_index"),
            .assign (.index (.var "indices") (.var "pc")) (.var "site_index")] [.update (.var "site_index") .add (.int 1)]],
        .expr (.push (.var "call_site_lookup") (.var "indices"))] [.update (.var "function_index") .add (.int 1)]],
    .decl "frames" .newList,
    .expr (.push (.var "frames") (.new "CCAMFrame" [("frame_id", (.int 1)), ("function_index", (.var "entry_function")), ("pc", (.int 0)), ("registers", (.field (.var "registers") "registers")), ("caller_destination", (.int 0)), ("caller_has_destination", (.bool false))])),
    .decl "machine" (.new "CCAMCallMachine" [("functions", (.var "program")), ("frames", (.var "frames")), ("call_site_lookup", (.var "call_site_lookup")), ("frame_depth", (.int 1)), ("next_frame_id", (.int 2)), ("memory", (.call "ccam_mem_manager" [(.glob "CCAM_MEM_MAX_REGIONS"), (.glob "CCAM_MEM_MAX_BYTES")])), ("steps", (.int 0)), ("max_steps", (.var "max_steps")), ("max_depth", (.var "max_depth")), ("halted", (.bool false)), ("halt_has_value", (.bool false)), ("halt_value", (.int 0)), ("halt_bool_value", (.bool false)), ("trap_code", (.str "")), ("trap_function", (.str "")), ("trap_pc", (.int 0)), ("trap_detail", (.str "")), ("output_bytes", .newList), ("max_output_bytes", (.var "max_output_bytes"))]),
    .ret (.new "CCAMCallMachineCreateResult" [("ok", (.bool true)), ("machine", (.var "machine")), ("error", (.str ""))])]

def ccam_validate_multi_function : Func where
  params := ["functions", "entry_function"]
  body := [
    .ite (.bin .or (.bin .eq (.len (.var "functions")) (.int 0)) (.bin .gt (.len (.var "functions")) (.glob "CCAM_MAX_FUNCTIONS"))) [
      .ret (.call "ccam_validation_error" [(.str "function_limit_exceeded")])] [],
    .ite (.bin .or (.bin .lt (.var "entry_function") (.int 0)) (.bin .ge (.var "entry_function") (.len (.var "functions")))) [
      .ret (.call "ccam_validation_error" [(.str "invalid_entry_function")])] [],
    .decl "total_instructions" (.int 0),
    .decl "total_registers" (.int 0),
    .decl "total_name_bytes" (.int 0),
    .decl "total_call_arguments" (.int 0),
    .decl "total_output_literal_bytes" (.int 0),
    .decl "function_names" (.prim .newMap []),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "functions"))) [
        .decl "fn" (.index (.var "functions") (.var "i")),
        .decl "name_bytes" (.len (.field (.var "fn") "name")),
        .ite (.bin .eq (.var "name_bytes") (.int 0)) [
          .ret (.call "ccam_validation_error" [(.str "invalid_function_name")])] [],
        .ite (.bin .gt (.var "name_bytes") (.glob "CCAM_MAX_FUNCTION_NAME_BYTES")) [
          .ret (.call "ccam_validation_error" [(.str "function_name_limit_exceeded")])] [],
        .block [
          .decl "byte_index" (.int 0),
          .loop (.bin .lt (.var "byte_index") (.var "name_bytes")) [
            .ite (.bin .eq (.prim .at [(.field (.var "fn") "name"), (.var "byte_index")]) (.int 0)) [
              .ret (.call "ccam_validation_error" [(.str "invalid_function_name")])] []] [.update (.var "byte_index") .add (.int 1)]],
        .ite (.bin .gt (.var "name_bytes") (.bin .sub (.glob "CCAM_MAX_TOTAL_FUNCTION_NAME_BYTES") (.var "total_name_bytes"))) [
          .ret (.call "ccam_validation_error" [(.str "total_function_name_limit_exceeded")])] [],
        .update (.var "total_name_bytes") .add (.var "name_bytes"),
        .ite (.prim .has [(.var "function_names"), (.field (.var "fn") "name")]) [
          .ret (.call "ccam_validation_error" [(.str "duplicate_function_name")])] [],
        .expr (.prim .put [(.var "function_names"), (.field (.var "fn") "name"), (.int 1)]),
        .ite (.bin .or (.bin .lt (.field (.var "fn") "parameter_count") (.int 0)) (.bin .gt (.field (.var "fn") "parameter_count") (.len (.field (.var "fn") "register_types")))) [
          .ret (.call "ccam_validation_error" [(.str "invalid_parameter_count")])] [],
        .ite (.bin .and (.bin .and (.bin .ne (.field (.var "fn") "return_type") (.glob "CCAM_RETURN_INT")) (.bin .ne (.field (.var "fn") "return_type") (.glob "CCAM_RETURN_BOOL"))) (.bin .ne (.field (.var "fn") "return_type") (.glob "CCAM_RETURN_VOID"))) [
          .ret (.call "ccam_validation_error" [(.str "invalid_return_type")])] [],
        .ite (.bin .gt (.len (.field (.var "fn") "register_types")) (.glob "CCAM_MAX_REGISTERS")) [
          .ret (.call "ccam_validation_error" [(.str "register_limit_exceeded")])] [],
        .ite (.bin .gt (.len (.field (.var "fn") "register_types")) (.bin .sub (.glob "CCAM_MAX_TOTAL_REGISTERS") (.var "total_registers"))) [
          .ret (.call "ccam_validation_error" [(.str "total_register_limit_exceeded")])] [],
        .update (.var "total_registers") .add (.len (.field (.var "fn") "register_types")),
        .ite (.bin .gt (.len (.field (.var "fn") "instructions")) (.bin .sub (.glob "CCAM_MAX_INSTRUCTIONS") (.var "total_instructions"))) [
          .ret (.call "ccam_validation_error" [(.str "instruction_limit_exceeded")])] [],
        .update (.var "total_instructions") .add (.len (.field (.var "fn") "instructions")),
        .block [
          .decl "pc" (.int 0),
          .loop (.bin .lt (.var "pc") (.len (.field (.var "fn") "instructions"))) [
            .decl "instruction" (.index (.field (.var "fn") "instructions") (.var "pc")),
            .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_EMIT_BYTES")) [
              .ite (.bin .gt (.len (.field (.var "instruction") "byte_data")) (.bin .sub (.glob "CCAM_MAX_OUTPUT_BYTES") (.var "total_output_literal_bytes"))) [
                .ret (.call "ccam_validation_error" [(.str "output_literal_limit_exceeded")])] [],
              .update (.var "total_output_literal_bytes") .add (.len (.field (.var "instruction") "byte_data"))] []] [.update (.var "pc") .add (.int 1)]],
        .ite (.bin .gt (.len (.field (.var "fn") "call_sites")) (.len (.field (.var "fn") "instructions"))) [
          .ret (.call "ccam_validation_error" [(.str "call_site_count_limit_exceeded")])] []] [.update (.var "i") .add (.int 1)]],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "functions"))) [
        .decl "fn" (.index (.var "functions") (.var "i")),
        .block [
          .decl "site_index" (.int 0),
          .loop (.bin .lt (.var "site_index") (.len (.field (.var "fn") "call_sites"))) [
            .decl "argument_count" (.len (.field (.index (.field (.var "fn") "call_sites") (.var "site_index")) "argument_registers")),
            .ite (.bin .gt (.var "argument_count") (.bin .sub (.glob "CCAM_MAX_CALL_ARGUMENTS") (.var "total_call_arguments"))) [
              .ret (.call "ccam_validation_error" [(.str "call_argument_limit_exceeded")])] [],
            .update (.var "total_call_arguments") .add (.var "argument_count")] [.update (.var "site_index") .add (.int 1)]],
        .decl "calls" (.call "ccam_validate_call_sites" [(.var "functions"), (.var "i")]),
        .ite (.not (.field (.var "calls") "ok")) [
          .ret (.var "calls")] [],
        .decl "static_code" .newList,
        .block [
          .decl "pc" (.int 0),
          .loop (.bin .lt (.var "pc") (.len (.field (.var "fn") "instructions"))) [
            .decl "instruction" (.call "ccam_copy_instruction" [(.index (.field (.var "fn") "instructions") (.var "pc"))]),
            .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CALL")) [
              .assign (.field (.var "instruction") "op") (.glob "CCAM_OP_TRAP"),
              .assign (.field (.var "instruction") "reason") (.str "call")] [],
            .expr (.push (.var "static_code") (.var "instruction"))] [.update (.var "pc") .add (.int 1)]],
        .decl "ordinary" (.call "ccam_validate_single_frame" [(.field (.var "fn") "register_types"), (.var "static_code"), (.field (.var "fn") "return_type")]),
        .ite (.not (.field (.var "ordinary") "ok")) [
          .ret (.var "ordinary")] [],
        .decl "flow" (.call "ccam_validate_function_control_flow" [(.field (.var "fn") "instructions")]),
        .ite (.not (.field (.var "flow") "ok")) [
          .ret (.var "flow")] []] [.update (.var "i") .add (.int 1)]],
    .decl "entry" (.index (.var "functions") (.var "entry_function")),
    .ite (.bin .or (.bin .ne (.field (.var "entry") "parameter_count") (.int 0)) (.bin .and (.bin .ne (.field (.var "entry") "return_type") (.glob "CCAM_RETURN_INT")) (.bin .ne (.field (.var "entry") "return_type") (.glob "CCAM_RETURN_VOID")))) [
      .ret (.call "ccam_validation_error" [(.str "invalid_entry_signature")])] [],
    .ret (.call "ccam_validation_ok" [])]

def ccam_x64_line : Func where
  params := ["output", "line"]
  body := [
    .expr (.push (.var "output") (.bin .add (.var "line") (.str "\n")))]

def ccam_x64_function_label : Func where
  params := ["function_index"]
  body := [
    .ret (.bin .add (.str "cap_fn_") (.prim .intToStr [(.var "function_index")]))]

def ccam_x64_emit_function : Func where
  params := ["output", "functions", "function_index"]
  body := [
    .decl "fn" (.index (.var "functions") (.var "function_index")),
    .ite (.bin .gt (.field (.var "fn") "parameter_count") (.glob "CCAM_X64_MAX_ARGUMENTS")) [
      .ret (.bool false)] [],
    .decl "frame_bytes" (.bin .mul (.bin .div (.bin .add (.bin .mul (.len (.field (.var "fn") "register_types")) (.int 16)) (.int 15)) (.int 16)) (.int 16)),
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str ".type ") (.call "ccam_x64_function_label" [(.var "function_index")])) (.str ", @function"))]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.call "ccam_x64_function_label" [(.var "function_index")]) (.str ":"))]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    pushq %rbp")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq %rsp, %rbp")]),
    .ite (.bin .gt (.var "frame_bytes") (.int 0)) [
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    subq $") (.prim .intToStr [(.var "frame_bytes")])) (.str ", %rsp"))])] [],
    .decl "argument_registers" .newList,
    .expr (.push (.var "argument_registers") (.str "%rdi")),
    .expr (.push (.var "argument_registers") (.str "%rsi")),
    .expr (.push (.var "argument_registers") (.str "%rdx")),
    .expr (.push (.var "argument_registers") (.str "%rcx")),
    .expr (.push (.var "argument_registers") (.str "%r8")),
    .expr (.push (.var "argument_registers") (.str "%r9")),
    .block [
      .decl "r" (.int 0),
      .loop (.bin .lt (.var "r") (.len (.field (.var "fn") "register_types"))) [
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq $0, ") (.call "ccam_x64_init_slot" [(.var "r"), (.len (.field (.var "fn") "register_types"))]))])] [.update (.var "r") .add (.int 1)]],
    .block [
      .decl "p" (.int 0),
      .loop (.bin .lt (.var "p") (.field (.var "fn") "parameter_count")) [
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq ") (.index (.var "argument_registers") (.var "p"))) (.str ", %rax"))]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.var "p")]))]),
        .expr (.call "ccam_x64_mark_initialized" [(.var "output"), (.var "p"), (.len (.field (.var "fn") "register_types"))])] [.update (.var "p") .add (.int 1)]],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "fn") "instructions"))) [
        .ite (.not (.call "ccam_x64_emit_instruction" [(.var "output"), (.var "functions"), (.var "fn"), (.var "function_index"), (.var "i")])) [
          .ret (.bool false)] []] [.update (.var "i") .add (.int 1)]],
    .ret (.bool true)]

def ccam_x64_emit_output_literals : Func where
  params := ["output", "functions"]
  body := [
    .decl "has_literals" (.bool false),
    .block [
      .decl "f" (.int 0),
      .loop (.bin .lt (.var "f") (.len (.var "functions"))) [
        .block [
          .decl "pc" (.int 0),
          .loop (.bin .lt (.var "pc") (.len (.field (.index (.var "functions") (.var "f")) "instructions"))) [
            .decl "instruction" (.index (.field (.index (.var "functions") (.var "f")) "instructions") (.var "pc")),
            .ite (.bin .and (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_EMIT_BYTES")) (.bin .gt (.len (.field (.var "instruction") "byte_data")) (.int 0))) [
              .assign (.var "has_literals") (.bool true)] []] [.update (.var "pc") .add (.int 1)]]] [.update (.var "f") .add (.int 1)]],
    .ite (.not (.var "has_literals")) [
      .retVoid] [],
    .expr (.call "ccam_x64_line" [(.var "output"), (.str ".section .rodata")]),
    .block [
      .decl "f" (.int 0),
      .loop (.bin .lt (.var "f") (.len (.var "functions"))) [
        .block [
          .decl "pc" (.int 0),
          .loop (.bin .lt (.var "pc") (.len (.field (.index (.var "functions") (.var "f")) "instructions"))) [
            .decl "instruction" (.index (.field (.index (.var "functions") (.var "f")) "instructions") (.var "pc")),
            .ite (.bin .or (.bin .ne (.field (.var "instruction") "op") (.glob "CCAM_OP_EMIT_BYTES")) (.bin .eq (.len (.field (.var "instruction") "byte_data")) (.int 0))) [
              .cont] [],
            .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.call "ccam_x64_output_data_label" [(.var "f"), (.var "pc")]) (.str ":"))]),
            .decl "offset" (.int 0),
            .loop (.bin .lt (.var "offset") (.len (.field (.var "instruction") "byte_data"))) [
              .decl "values" .newList,
              .decl "end" (.bin .add (.var "offset") (.int 16)),
              .ite (.bin .gt (.var "end") (.len (.field (.var "instruction") "byte_data"))) [
                .assign (.var "end") (.len (.field (.var "instruction") "byte_data"))] [],
              .block [
                .decl "i" (.var "offset"),
                .loop (.bin .lt (.var "i") (.var "end")) [
                  .expr (.push (.var "values") (.prim .intToStr [(.index (.field (.var "instruction") "byte_data") (.var "i"))]))] [.update (.var "i") .add (.int 1)]],
              .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    .byte ") (.prim .join [(.var "values"), (.str ", ")]))]),
              .assign (.var "offset") (.var "end")] []] [.update (.var "pc") .add (.int 1)]]] [.update (.var "f") .add (.int 1)]]]

def ccam_direct_error : Func where
  params := ["error"]
  body := [
    .ret (.new "CCAMDirectResult" [("ok", (.bool false)), ("bytes", .newList), ("error", (.var "error"))])]

def ccam_direct_profile : Func where
  params := ["fn"]
  body := [
    .decl "flow" .newList,
    .block [
      .decl "pc" (.int 0),
      .loop (.bin .lt (.var "pc") (.len (.field (.var "fn") "instructions"))) [
        .decl "ins" (.index (.field (.var "fn") "instructions") (.var "pc")),
        .decl "op" (.field (.var "ins") "op"),
        .decl "instruction" (.new "CCAMDirectFlow" [("read_first", (.neg (.int 1))), ("read_second", (.neg (.int 1))), ("write_register", (.neg (.int 1))), ("next_first", (.neg (.int 1))), ("next_second", (.neg (.int 1)))]),
        .ite (.bin .eq (.var "op") (.glob "CCAM_OP_JUMP")) [
          .assign (.field (.var "instruction") "next_first") (.field (.var "ins") "target")] [
          .ite (.bin .eq (.var "op") (.glob "CCAM_OP_BRANCH")) [
            .assign (.field (.var "instruction") "read_first") (.field (.var "ins") "lhs"),
            .assign (.field (.var "instruction") "next_first") (.field (.var "ins") "if_true"),
            .assign (.field (.var "instruction") "next_second") (.field (.var "ins") "if_false")] [
            .ite (.bin .eq (.var "op") (.glob "CCAM_OP_RET")) [
              .assign (.field (.var "instruction") "read_first") (.field (.var "ins") "lhs")] [
              .ite (.bin .and (.bin .ne (.var "op") (.glob "CCAM_OP_TRAP")) (.bin .ne (.var "op") (.glob "CCAM_OP_RET_VOID"))) [
                .ite (.bin .and (.bin .ge (.var "op") (.glob "CCAM_OP_ADD_I")) (.bin .le (.var "op") (.glob "CCAM_OP_LT_I"))) [
                  .assign (.field (.var "instruction") "read_first") (.field (.var "ins") "lhs"),
                  .assign (.field (.var "instruction") "read_second") (.field (.var "ins") "rhs")] [
                  .ite (.bin .eq (.var "op") (.glob "CCAM_OP_NOT_B")) [
                    .assign (.field (.var "instruction") "read_first") (.field (.var "ins") "lhs")] [
                    .ite (.bin .eq (.var "op") (.glob "CCAM_OP_MOVE")) [
                      .assign (.field (.var "instruction") "read_first") (.field (.var "ins") "src")] [
                      .ite (.bin .eq (.var "op") (.glob "CCAM_OP_CALL")) [
                        .decl "site" (.call "ccam_direct_call_site" [(.var "fn"), (.var "pc")]),
                        .ite (.bin .lt (.field (.var "site") "instruction_index") (.int 0)) [
                          .ret (.str "missing_call_site")] []] [
                        .ite (.bin .and (.bin .ne (.var "op") (.glob "CCAM_OP_CONST_I")) (.bin .ne (.var "op") (.glob "CCAM_OP_CONST_B"))) [
                          .ret (.str "unsupported_direct_instruction")] []]]]],
                .assign (.field (.var "instruction") "write_register") (.field (.var "ins") "dst"),
                .ite (.bin .eq (.var "op") (.glob "CCAM_OP_CALL")) [
                  .decl "site" (.call "ccam_direct_call_site" [(.var "fn"), (.var "pc")]),
                  .assign (.field (.var "instruction") "write_register") (.neg (.int 1)),
                  .ite (.field (.var "site") "has_destination") [
                    .assign (.field (.var "instruction") "write_register") (.field (.var "site") "destination_register")] []] [],
                .ite (.bin .lt (.bin .add (.var "pc") (.int 1)) (.len (.field (.var "fn") "instructions"))) [
                  .assign (.field (.var "instruction") "next_first") (.bin .add (.var "pc") (.int 1))] []] []]]],
        .expr (.push (.var "flow") (.var "instruction"))] [.update (.var "pc") .add (.int 1)]],
    .block [
      .decl "reg" (.field (.var "fn") "parameter_count"),
      .loop (.bin .lt (.var "reg") (.len (.field (.var "fn") "register_types"))) [
        .decl "seen" .newList,
        .block [
          .decl "pc" (.int 0),
          .loop (.bin .lt (.var "pc") (.len (.var "flow"))) [
            .expr (.push (.var "seen") (.bool false))] [.update (.var "pc") .add (.int 1)]],
        .decl "work" .newList,
        .expr (.call "ccam_direct_visit" [(.var "work"), (.var "seen"), (.int 0)]),
        .block [
          .decl "cursor" (.int 0),
          .loop (.bin .lt (.var "cursor") (.len (.var "work"))) [
            .decl "ins" (.index (.var "flow") (.index (.var "work") (.var "cursor"))),
            .ite (.bin .or (.bin .eq (.field (.var "ins") "read_first") (.var "reg")) (.bin .eq (.field (.var "ins") "read_second") (.var "reg"))) [
              .ret (.str "uninitialised_register")] [],
            .ite (.bin .eq (.field (.index (.field (.var "fn") "instructions") (.index (.var "work") (.var "cursor"))) "op") (.glob "CCAM_OP_CALL")) [
              .decl "site" (.call "ccam_direct_call_site" [(.var "fn"), (.index (.var "work") (.var "cursor"))]),
              .block [
                .decl "arg" (.int 0),
                .loop (.bin .lt (.var "arg") (.len (.field (.var "site") "argument_registers"))) [
                  .ite (.bin .eq (.index (.field (.var "site") "argument_registers") (.var "arg")) (.var "reg")) [
                    .ret (.str "uninitialised_register")] []] [.update (.var "arg") .add (.int 1)]]] [],
            .ite (.bin .ne (.field (.var "ins") "write_register") (.var "reg")) [
              .expr (.call "ccam_direct_visit" [(.var "work"), (.var "seen"), (.field (.var "ins") "next_first")]),
              .expr (.call "ccam_direct_visit" [(.var "work"), (.var "seen"), (.field (.var "ins") "next_second")])] []] [.update (.var "cursor") .add (.int 1)]]] [.update (.var "reg") .add (.int 1)]],
    .ret (.str "")]

def ccam_direct_stack_adjust : Func where
  params := ["code", "reserve", "bytes"]
  body := [
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 129)),
    .ite (.var "reserve") [
      .expr (.push (.var "code") (.int 236))] [
      .expr (.push (.var "code") (.int 196))],
    .expr (.call "native_elf_field" [(.var "code"), (.var "bytes"), (.int 4)])]

def native_elf_field : Func where
  params := ["output", "value", "width"]
  body := [
    .decl "field" (.call "native_binary_field" [(.var "value"), (.var "width")]),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "field") "bytes"))) [
        .expr (.push (.var "output") (.index (.field (.var "field") "bytes") (.var "i")))] [.update (.var "i") .add (.int 1)]]]

def ccam_direct_call : Func where
  params := ["code", "fixups", "symbol"]
  body := [
    .expr (.push (.var "code") (.int 232)),
    .expr (.push (.var "fixups") (.new "NativeFixup" [("field", (.len (.var "code"))), ("symbol", (.var "symbol"))])),
    .expr (.call "native_elf_field" [(.var "code"), (.int 0), (.int 4)])]

def ccam_direct_fixup : Func where
  params := ["code", "fixups", "condition", "symbol"]
  body := [
    .expr (.push (.var "code") (.int 15)),
    .expr (.push (.var "code") (.var "condition")),
    .expr (.push (.var "fixups") (.new "NativeFixup" [("field", (.len (.var "code"))), ("symbol", (.var "symbol"))])),
    .expr (.call "native_elf_field" [(.var "code"), (.int 0), (.int 4)])]

def ccam_direct_jump : Func where
  params := ["code", "fixups", "symbol"]
  body := [
    .expr (.push (.var "code") (.int 233)),
    .expr (.push (.var "fixups") (.new "NativeFixup" [("field", (.len (.var "code"))), ("symbol", (.var "symbol"))])),
    .expr (.call "native_elf_field" [(.var "code"), (.int 0), (.int 4)])]

def ccam_direct_record : Func where
  params := ["code", "budget", "kind", "trap", "function_index", "name", "detail"]
  body := [
    .decl "record" .newList,
    .decl "magic" (.str "CCAMRES"),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "magic"))) [
        .expr (.push (.var "record") (.prim .at [(.var "magic"), (.var "i")]))] [.update (.var "i") .add (.int 1)]],
    .expr (.push (.var "record") (.int 0)),
    .expr (.call "native_elf_field" [(.var "record"), (.int 1), (.int 2)]),
    .decl "function" (.int 4294967295),
    .decl "pc" (.int 4294967295),
    .ite (.bin .eq (.var "kind") (.int 2)) [
      .assign (.var "function") (.var "function_index"),
      .assign (.var "pc") (.int 0)] [],
    .expr (.call "native_elf_field" [(.var "record"), (.var "kind"), (.int 2)]),
    .expr (.call "native_elf_field" [(.var "record"), (.var "trap"), (.int 4)]),
    .expr (.call "native_elf_field" [(.var "record"), (.int 0), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "record"), (.int 0), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "record"), (.var "function"), (.int 4)]),
    .expr (.call "native_elf_field" [(.var "record"), (.var "pc"), (.int 4)]),
    .expr (.call "native_elf_field" [(.var "record"), (.len (.var "name")), (.int 4)]),
    .expr (.call "native_elf_field" [(.var "record"), (.len (.var "detail")), (.int 4)]),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "name"))) [
        .expr (.push (.var "record") (.prim .at [(.var "name"), (.var "i")]))] [.update (.var "i") .add (.int 1)]],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "detail"))) [
        .expr (.push (.var "record") (.prim .at [(.var "detail"), (.var "i")]))] [.update (.var "i") .add (.int 1)]],
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 141)),
    .expr (.push (.var "code") (.int 53)),
    .expr (.call "native_elf_field" [(.var "code"), (.int 5), (.int 4)]),
    .expr (.push (.var "code") (.int 233)),
    .expr (.call "native_elf_field" [(.var "code"), (.len (.var "record")), (.int 4)]),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "record"))) [
        .expr (.push (.var "code") (.index (.var "record") (.var "i")))] [.update (.var "i") .add (.int 1)]],
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 129)),
    .expr (.push (.var "code") (.int 236)),
    .expr (.call "native_elf_field" [(.var "code"), (.len (.var "record")), (.int 4)]),
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 137)),
    .expr (.push (.var "code") (.int 231)),
    .expr (.push (.var "code") (.int 185)),
    .expr (.call "native_elf_field" [(.var "code"), (.len (.var "record")), (.int 4)]),
    .expr (.push (.var "code") (.int 252)),
    .expr (.push (.var "code") (.int 243)),
    .expr (.push (.var "code") (.int 164)),
    .ite (.bin .eq (.var "kind") (.int 0)) [
      .expr (.push (.var "code") (.int 72)),
      .expr (.push (.var "code") (.int 137)),
      .expr (.push (.var "code") (.int 68)),
      .expr (.push (.var "code") (.int 36)),
      .expr (.push (.var "code") (.int 16))] [
      .ite (.bin .eq (.var "kind") (.int 2)) [
        .expr (.push (.var "code") (.int 68)),
        .expr (.push (.var "code") (.int 137)),
        .expr (.push (.var "code") (.int 84)),
        .expr (.push (.var "code") (.int 36)),
        .expr (.push (.var "code") (.int 36))] []],
    .expr (.push (.var "code") (.int 186)),
    .expr (.call "native_elf_field" [(.var "code"), (.var "budget"), (.int 4)]),
    .expr (.push (.var "code") (.int 68)),
    .expr (.push (.var "code") (.int 41)),
    .expr (.push (.var "code") (.int 202)),
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 137)),
    .expr (.push (.var "code") (.int 84)),
    .expr (.push (.var "code") (.int 36)),
    .expr (.push (.var "code") (.int 24)),
    .expr (.call "ccam_direct_write_result" [(.var "code"), (.len (.var "record")), (.int 76)])]

def ccam_direct_exit : Func where
  params := ["code", "status"]
  body := [
    .expr (.push (.var "code") (.int 191)),
    .expr (.call "native_elf_field" [(.var "code"), (.var "status"), (.int 4)]),
    .expr (.call "ccam_direct_exit_syscall" [(.var "code")])]

def ccam_direct_call_site : Func where
  params := ["fn", "pc"]
  body := [
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "fn") "call_sites"))) [
        .ite (.bin .eq (.field (.index (.field (.var "fn") "call_sites") (.var "i")) "instruction_index") (.var "pc")) [
          .ret (.index (.field (.var "fn") "call_sites") (.var "i"))] []] [.update (.var "i") .add (.int 1)]],
    .ret (.new "CCAMCallSite" [("instruction_index", (.neg (.int 1))), ("callee_index", (.neg (.int 1))), ("argument_registers", .newList), ("destination_register", (.int 0)), ("has_destination", (.bool false))])]

def ccam_direct_slot : Func where
  params := ["code", "load", "reg", "slot"]
  body := [
    .expr (.push (.var "code") (.int 72)),
    .ite (.var "load") [
      .expr (.push (.var "code") (.int 139))] [
      .expr (.push (.var "code") (.int 137))],
    .expr (.push (.var "code") (.bin .add (.int 132) (.bin .mul (.var "reg") (.int 8)))),
    .expr (.push (.var "code") (.int 36)),
    .expr (.call "native_elf_field" [(.var "code"), (.bin .mul (.var "slot") (.int 8)), (.int 4)])]

def ccam_direct_movabs : Func where
  params := ["code", "reg", "value"]
  body := [
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.bin .add (.int 184) (.var "reg"))),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.int 8)) [
        .decl "byte" (.bin .bitAnd (.var "value") (.int 255)),
        .expr (.push (.var "code") (.var "byte")),
        .assign (.var "value") (.bin .div (.bin .sub (.var "value") (.var "byte")) (.int 256))] [.update (.var "i") .add (.int 1)]]]

def ccam_direct_write_result : Func where
  params := ["code", "length", "failure_status"]
  body := [
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 137)),
    .expr (.push (.var "code") (.int 230)),
    .expr (.push (.var "code") (.int 186)),
    .expr (.call "native_elf_field" [(.var "code"), (.var "length"), (.int 4)]),
    .expr (.push (.var "code") (.int 191)),
    .expr (.call "native_elf_field" [(.var "code"), (.int 3), (.int 4)]),
    .expr (.push (.var "code") (.int 184)),
    .expr (.call "native_elf_field" [(.var "code"), (.int 1), (.int 4)]),
    .expr (.push (.var "code") (.int 15)),
    .expr (.push (.var "code") (.int 5)),
    .expr (.push (.var "code") (.int 72)),
    .ite (.bin .le (.var "length") (.int 127)) [
      .expr (.push (.var "code") (.int 131)),
      .expr (.push (.var "code") (.int 248)),
      .expr (.push (.var "code") (.var "length"))] [
      .expr (.push (.var "code") (.int 61)),
      .expr (.call "native_elf_field" [(.var "code"), (.var "length"), (.int 4)])],
    .expr (.push (.var "code") (.int 191)),
    .expr (.call "native_elf_field" [(.var "code"), (.var "failure_status"), (.int 4)]),
    .expr (.push (.var "code") (.int 186)),
    .expr (.call "native_elf_field" [(.var "code"), (.int 0), (.int 4)]),
    .expr (.push (.var "code") (.int 15)),
    .expr (.push (.var "code") (.int 68)),
    .expr (.push (.var "code") (.int 250)),
    .expr (.call "ccam_direct_exit_syscall" [(.var "code")])]

def ccam_direct_binary : Func where
  params := ["code", "fixups", "op", "overflow", "divzero"]
  body := [
    .ite (.bin .or (.bin .eq (.var "op") (.glob "CCAM_OP_DIV_I")) (.bin .eq (.var "op") (.glob "CCAM_OP_REM_I"))) [
      .expr (.call "ccam_direct_division" [(.var "code"), (.var "fixups"), (.bin .eq (.var "op") (.glob "CCAM_OP_REM_I")), (.var "overflow"), (.var "divzero")])] [
      .ite (.bin .eq (.var "op") (.glob "CCAM_OP_MUL_I")) [
        .expr (.push (.var "code") (.int 72)),
        .expr (.push (.var "code") (.int 15)),
        .expr (.push (.var "code") (.int 175)),
        .expr (.push (.var "code") (.int 193)),
        .expr (.call "ccam_direct_fixup" [(.var "code"), (.var "fixups"), (.int 128), (.var "overflow")])] [
        .ite (.bin .or (.bin .eq (.var "op") (.glob "CCAM_OP_EQ_I")) (.bin .eq (.var "op") (.glob "CCAM_OP_LT_I"))) [
          .expr (.push (.var "code") (.int 72)),
          .expr (.push (.var "code") (.int 57)),
          .expr (.push (.var "code") (.int 200)),
          .expr (.push (.var "code") (.int 15)),
          .ite (.bin .eq (.var "op") (.glob "CCAM_OP_EQ_I")) [
            .expr (.push (.var "code") (.int 148))] [
            .expr (.push (.var "code") (.int 156))],
          .expr (.push (.var "code") (.int 192)),
          .expr (.push (.var "code") (.int 15)),
          .expr (.push (.var "code") (.int 182)),
          .expr (.push (.var "code") (.int 192))] [
          .decl "alu" (.glob "NATIVE_ALU_ADD"),
          .ite (.bin .eq (.var "op") (.glob "CCAM_OP_SUB_I")) [
            .assign (.var "alu") (.glob "NATIVE_ALU_SUB")] [],
          .decl "encoded" (.call "native_alu64" [(.var "alu"), (.int 0), (.int 1)]),
          .block [
            .decl "i" (.int 0),
            .loop (.bin .lt (.var "i") (.len (.field (.var "encoded") "bytes"))) [
              .expr (.push (.var "code") (.index (.field (.var "encoded") "bytes") (.var "i")))] [.update (.var "i") .add (.int 1)]],
          .expr (.call "ccam_direct_fixup" [(.var "code"), (.var "fixups"), (.int 128), (.var "overflow")])]]]]

def ccam_direct_terminal_trap : Func where
  params := ["code", "record", "budget", "trap", "function_index", "name", "legacy_status"]
  body := [
    .ite (.var "record") [
      .expr (.call "ccam_direct_record" [(.var "code"), (.var "budget"), (.int 2), (.var "trap"), (.var "function_index"), (.var "name"), (.str "")])] [
      .expr (.call "ccam_direct_exit" [(.var "code"), (.var "legacy_status")])]]

def native_link_image : Func where
  params := ["image", "symbols", "fixups"]
  body := [
    .decl "output" .newList,
    .decl "size" (.len (.var "image")),
    .ite (.bin .or (.bin .or (.bin .or (.bin .lt (.var "size") (.int 1)) (.bin .gt (.var "size") (.int 1048576))) (.bin .gt (.len (.var "symbols")) (.int 256))) (.bin .gt (.len (.var "fixups")) (.int 1024))) [
      .ret (.new "NativeLinkResult" [("ok", (.bool false)), ("bytes", (.var "output"))])] [],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.var "size")) [
        .ite (.bin .or (.bin .lt (.index (.var "image") (.var "i")) (.int 0)) (.bin .gt (.index (.var "image") (.var "i")) (.int 255))) [
          .ret (.new "NativeLinkResult" [("ok", (.bool false)), ("bytes", (.var "output"))])] []] [.update (.var "i") .add (.int 1)]],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "symbols"))) [
        .ite (.bin .or (.bin .or (.bin .lt (.field (.index (.var "symbols") (.var "i")) "id") (.int 0)) (.bin .lt (.field (.index (.var "symbols") (.var "i")) "offset") (.int 0))) (.bin .ge (.field (.index (.var "symbols") (.var "i")) "offset") (.var "size"))) [
          .ret (.new "NativeLinkResult" [("ok", (.bool false)), ("bytes", (.var "output"))])] [],
        .block [
          .decl "j" (.int 0),
          .loop (.bin .lt (.var "j") (.var "i")) [
            .ite (.bin .eq (.field (.index (.var "symbols") (.var "i")) "id") (.field (.index (.var "symbols") (.var "j")) "id")) [
              .ret (.new "NativeLinkResult" [("ok", (.bool false)), ("bytes", (.var "output"))])] []] [.update (.var "j") .add (.int 1)]]] [.update (.var "i") .add (.int 1)]],
    .decl "patches" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "fixups"))) [
        .decl "field" (.field (.index (.var "fixups") (.var "i")) "field"),
        .ite (.bin .or (.bin .lt (.var "field") (.int 0)) (.bin .gt (.var "field") (.bin .sub (.var "size") (.int 4)))) [
          .ret (.new "NativeLinkResult" [("ok", (.bool false)), ("bytes", (.var "output"))])] [],
        .block [
          .decl "j" (.int 0),
          .loop (.bin .lt (.var "j") (.var "i")) [
            .decl "previous" (.field (.index (.var "fixups") (.var "j")) "field"),
            .ite (.bin .and (.bin .lt (.var "field") (.bin .add (.var "previous") (.int 4))) (.bin .lt (.var "previous") (.bin .add (.var "field") (.int 4)))) [
              .ret (.new "NativeLinkResult" [("ok", (.bool false)), ("bytes", (.var "output"))])] []] [.update (.var "j") .add (.int 1)]],
        .decl "target" (.neg (.int 1)),
        .block [
          .decl "j" (.int 0),
          .loop (.bin .lt (.var "j") (.len (.var "symbols"))) [
            .ite (.bin .eq (.field (.index (.var "symbols") (.var "j")) "id") (.field (.index (.var "fixups") (.var "i")) "symbol")) [
              .assign (.var "target") (.field (.index (.var "symbols") (.var "j")) "offset")] []] [.update (.var "j") .add (.int 1)]],
        .ite (.bin .lt (.var "target") (.int 0)) [
          .ret (.new "NativeLinkResult" [("ok", (.bool false)), ("bytes", (.var "output"))])] [],
        .decl "encoded" (.call "native_rel32_encode" [(.bin .add (.var "field") (.int 4)), (.var "target")]),
        .ite (.not (.field (.var "encoded") "ok")) [
          .ret (.new "NativeLinkResult" [("ok", (.bool false)), ("bytes", (.var "output"))])] [],
        .block [
          .decl "j" (.int 0),
          .loop (.bin .lt (.var "j") (.int 4)) [
            .expr (.push (.var "patches") (.index (.field (.var "encoded") "bytes") (.var "j")))] [.update (.var "j") .add (.int 1)]]] [.update (.var "i") .add (.int 1)]],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.var "size")) [
        .expr (.push (.var "output") (.index (.var "image") (.var "i")))] [.update (.var "i") .add (.int 1)]],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "fixups"))) [
        .block [
          .decl "j" (.int 0),
          .loop (.bin .lt (.var "j") (.int 4)) [
            .assign (.index (.var "output") (.bin .add (.field (.index (.var "fixups") (.var "i")) "field") (.var "j"))) (.index (.var "patches") (.bin .add (.bin .mul (.var "i") (.int 4)) (.var "j")))] [.update (.var "j") .add (.int 1)]]] [.update (.var "i") .add (.int 1)]],
    .ret (.new "NativeLinkResult" [("ok", (.bool true)), ("bytes", (.var "output"))])]

def native_elf64_image_with_stack : Func where
  params := ["code", "entry_offset", "nx_stack"]
  body := [
    .decl "output" .newList,
    .decl "length" (.len (.var "code")),
    .ite (.bin .or (.bin .or (.bin .or (.bin .lt (.var "length") (.int 1)) (.bin .gt (.var "length") (.int 1048576))) (.bin .lt (.var "entry_offset") (.int 0))) (.bin .ge (.var "entry_offset") (.var "length"))) [
      .ret (.new "NativeElfImage" [("ok", (.bool false)), ("bytes", (.var "output"))])] [],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.var "length")) [
        .ite (.bin .or (.bin .lt (.index (.var "code") (.var "i")) (.int 0)) (.bin .gt (.index (.var "code") (.var "i")) (.int 255))) [
          .ret (.new "NativeElfImage" [("ok", (.bool false)), ("bytes", (.var "output"))])] []] [.update (.var "i") .add (.int 1)]],
    .decl "base" (.int 4194304),
    .decl "program_headers" (.int 1),
    .ite (.var "nx_stack") [
      .update (.var "program_headers") .add (.int 1)] [],
    .decl "header_size" (.bin .add (.int 64) (.bin .mul (.var "program_headers") (.int 56))),
    .decl "file_size" (.bin .add (.var "header_size") (.var "length")),
    .expr (.push (.var "output") (.int 127)),
    .expr (.push (.var "output") (.int 69)),
    .expr (.push (.var "output") (.int 76)),
    .expr (.push (.var "output") (.int 70)),
    .expr (.push (.var "output") (.int 2)),
    .expr (.push (.var "output") (.int 1)),
    .expr (.push (.var "output") (.int 1)),
    .block [
      .decl "i" (.int 7),
      .loop (.bin .lt (.var "i") (.int 16)) [
        .expr (.push (.var "output") (.int 0))] [.update (.var "i") .add (.int 1)]],
    .expr (.call "native_elf_field" [(.var "output"), (.int 2), (.int 2)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 62), (.int 2)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 1), (.int 4)]),
    .expr (.call "native_elf_field" [(.var "output"), (.bin .add (.bin .add (.var "base") (.var "header_size")) (.var "entry_offset")), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 64), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 0), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 0), (.int 4)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 64), (.int 2)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 56), (.int 2)]),
    .expr (.call "native_elf_field" [(.var "output"), (.var "program_headers"), (.int 2)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 0), (.int 2)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 0), (.int 2)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 0), (.int 2)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 1), (.int 4)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 5), (.int 4)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 0), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "output"), (.var "base"), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "output"), (.var "base"), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "output"), (.var "file_size"), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "output"), (.var "file_size"), (.int 8)]),
    .expr (.call "native_elf_field" [(.var "output"), (.int 4096), (.int 8)]),
    .ite (.var "nx_stack") [
      .expr (.call "native_elf_field" [(.var "output"), (.int 1685382481), (.int 4)]),
      .expr (.call "native_elf_field" [(.var "output"), (.int 6), (.int 4)]),
      .block [
        .decl "i" (.int 0),
        .loop (.bin .lt (.var "i") (.int 5)) [
          .expr (.call "native_elf_field" [(.var "output"), (.int 0), (.int 8)])] [.update (.var "i") .add (.int 1)]],
      .expr (.call "native_elf_field" [(.var "output"), (.int 16), (.int 8)])] [],
    .ite (.bin .ne (.len (.var "output")) (.var "header_size")) [
      .ret (.new "NativeElfImage" [("ok", (.bool false)), ("bytes", .newList)])] [],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.var "length")) [
        .expr (.push (.var "output") (.index (.var "code") (.var "i")))] [.update (.var "i") .add (.int 1)]],
    .ret (.new "NativeElfImage" [("ok", (.bool true)), ("bytes", (.var "output"))])]

def ccam_register_int : Func where
  params := ["value"]
  body := [
    .ret (.new "CCAMRegisterResult" [("ok", (.bool true)), ("int_value", (.var "value")), ("bool_value", (.bool false)), ("trap", (.str ""))])]

def ccam_register_bool : Func where
  params := ["value"]
  body := [
    .ret (.new "CCAMRegisterResult" [("ok", (.bool true)), ("int_value", (.int 0)), ("bool_value", (.var "value")), ("trap", (.str ""))])]

def ccam_mem_manager_valid : Func where
  params := ["manager"]
  body := [
    .ite (.bin .or (.bin .or (.bin .or (.bin .or (.bin .or (.bin .or (.bin .or (.bin .or (.bin .or (.bin .lt (.field (.var "manager") "max_regions") (.int 0)) (.bin .gt (.field (.var "manager") "max_regions") (.glob "CCAM_MEM_MAX_REGIONS"))) (.bin .lt (.field (.var "manager") "max_capacity") (.int 0))) (.bin .gt (.field (.var "manager") "max_capacity") (.glob "CCAM_MEM_MAX_BYTES"))) (.bin .gt (.len (.field (.var "manager") "regions")) (.field (.var "manager") "max_regions"))) (.bin .lt (.field (.var "manager") "live_regions") (.int 0))) (.bin .gt (.field (.var "manager") "live_regions") (.field (.var "manager") "max_regions"))) (.bin .lt (.field (.var "manager") "live_capacity") (.int 0))) (.bin .gt (.field (.var "manager") "live_capacity") (.field (.var "manager") "max_capacity"))) (.bin .le (.field (.var "manager") "next_identity") (.int 0))) [
      .ret (.bool false)] [],
    .decl "open_count" (.int 0),
    .decl "open_capacity" (.int 0),
    .decl "max_identity" (.int 0),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "manager") "regions"))) [
        .decl "region" (.index (.field (.var "manager") "regions") (.var "i")),
        .ite (.bin .or (.bin .le (.field (.var "region") "identity") (.int 0)) (.bin .le (.field (.var "region") "owner_frame") (.int 0))) [
          .ret (.bool false)] [],
        .ite (.bin .gt (.field (.var "region") "identity") (.var "max_identity")) [
          .assign (.var "max_identity") (.field (.var "region") "identity")] [],
        .block [
          .decl "j" (.int 0),
          .loop (.bin .lt (.var "j") (.var "i")) [
            .ite (.bin .eq (.field (.index (.field (.var "manager") "regions") (.var "j")) "identity") (.field (.var "region") "identity")) [
              .ret (.bool false)] []] [.update (.var "j") .add (.int 1)]],
        .ite (.field (.var "region") "open") [
          .ite (.bin .or (.bin .or (.bin .or (.bin .or (.bin .or (.bin .le (.field (.var "region") "generation") (.int 0)) (.bin .lt (.field (.var "region") "capacity") (.int 0))) (.bin .gt (.field (.var "region") "capacity") (.field (.var "manager") "max_capacity"))) (.bin .lt (.field (.var "region") "used") (.int 0))) (.bin .gt (.field (.var "region") "used") (.field (.var "region") "capacity"))) (.bin .ne (.len (.field (.var "region") "bytes")) (.field (.var "region") "capacity"))) [
            .ret (.bool false)] [],
          .update (.var "open_count") .add (.int 1),
          .decl "sum" (.call "ccam_add" [(.var "open_capacity"), (.field (.var "region") "capacity")]),
          .ite (.not (.field (.var "sum") "ok")) [
            .ret (.bool false)] [],
          .assign (.var "open_capacity") (.field (.var "sum") "value")] [
          .ite (.bin .or (.bin .or (.bin .or (.bin .ne (.field (.var "region") "generation") (.int 0)) (.bin .ne (.field (.var "region") "capacity") (.int 0))) (.bin .ne (.field (.var "region") "used") (.int 0))) (.bin .gt (.len (.field (.var "region") "bytes")) (.field (.var "manager") "max_capacity"))) [
            .ret (.bool false)] []],
        .block [
          .decl "j" (.int 0),
          .loop (.bin .lt (.var "j") (.len (.field (.var "region") "bytes"))) [
            .ite (.bin .or (.bin .lt (.index (.field (.var "region") "bytes") (.var "j")) (.int 0)) (.bin .gt (.index (.field (.var "region") "bytes") (.var "j")) (.int 255))) [
              .ret (.bool false)] [],
            .ite (.bin .and (.not (.field (.var "region") "open")) (.bin .ne (.index (.field (.var "region") "bytes") (.var "j")) (.int 0))) [
              .ret (.bool false)] []] [.update (.var "j") .add (.int 1)]]] [.update (.var "i") .add (.int 1)]],
    .ret (.bin .and (.bin .and (.bin .eq (.var "open_count") (.field (.var "manager") "live_regions")) (.bin .eq (.var "open_capacity") (.field (.var "manager") "live_capacity"))) (.bin .gt (.field (.var "manager") "next_identity") (.var "max_identity")))]

def ccam_add : Func where
  params := ["a", "b"]
  body := [
    .ite (.bin .and (.bin .gt (.var "b") (.int 0)) (.bin .gt (.var "a") (.bin .sub (.glob "CCAM_I64_MAX") (.var "b")))) [
      .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] [],
    .ite (.bin .and (.bin .lt (.var "b") (.int 0)) (.bin .lt (.var "a") (.bin .sub (.glob "CCAM_I64_MIN") (.var "b")))) [
      .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] [],
    .ret (.new "CCAMIntResult" [("ok", (.bool true)), ("value", (.bin .add (.var "a") (.var "b"))), ("trap", (.str ""))])]

def ccam_machine_trap : Func where
  params := ["state", "code"]
  body := [
    .assign (.field (.var "state") "halted") (.bool true),
    .assign (.field (.var "state") "halt_has_value") (.bool false),
    .assign (.field (.var "state") "trap_code") (.var "code"),
    .assign (.field (.var "state") "trap_detail") (.str "")]

def ccam_machine_advance : Func where
  params := ["state"]
  body := [
    .update (.field (.var "state") "pc") .add (.int 1)]

def ccam_sub : Func where
  params := ["a", "b"]
  body := [
    .ite (.bin .and (.bin .lt (.var "b") (.int 0)) (.bin .gt (.var "a") (.bin .add (.glob "CCAM_I64_MAX") (.var "b")))) [
      .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] [],
    .ite (.bin .and (.bin .gt (.var "b") (.int 0)) (.bin .lt (.var "a") (.bin .add (.glob "CCAM_I64_MIN") (.var "b")))) [
      .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] [],
    .ret (.new "CCAMIntResult" [("ok", (.bool true)), ("value", (.bin .sub (.var "a") (.var "b"))), ("trap", (.str ""))])]

def ccam_mul : Func where
  params := ["a", "b"]
  body := [
    .ite (.bin .or (.bin .eq (.var "a") (.int 0)) (.bin .eq (.var "b") (.int 0))) [
      .ret (.new "CCAMIntResult" [("ok", (.bool true)), ("value", (.int 0)), ("trap", (.str ""))])] [],
    .ite (.bin .or (.bin .and (.bin .eq (.var "a") (.glob "CCAM_I64_MIN")) (.bin .eq (.var "b") (.neg (.int 1)))) (.bin .and (.bin .eq (.var "b") (.glob "CCAM_I64_MIN")) (.bin .eq (.var "a") (.neg (.int 1))))) [
      .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] [],
    .ite (.bin .gt (.var "a") (.int 0)) [
      .ite (.bin .and (.bin .gt (.var "b") (.int 0)) (.bin .gt (.var "a") (.bin .div (.glob "CCAM_I64_MAX") (.var "b")))) [
        .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] [],
      .ite (.bin .and (.bin .lt (.var "b") (.int 0)) (.bin .lt (.var "b") (.bin .div (.glob "CCAM_I64_MIN") (.var "a")))) [
        .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] []] [
      .ite (.bin .and (.bin .gt (.var "b") (.int 0)) (.bin .lt (.var "a") (.bin .div (.glob "CCAM_I64_MIN") (.var "b")))) [
        .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] [],
      .ite (.bin .and (.bin .lt (.var "b") (.int 0)) (.bin .lt (.var "a") (.bin .div (.glob "CCAM_I64_MAX") (.var "b")))) [
        .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] []],
    .ret (.new "CCAMIntResult" [("ok", (.bool true)), ("value", (.bin .mul (.var "a") (.var "b"))), ("trap", (.str ""))])]

def ccam_div : Func where
  params := ["a", "b"]
  body := [
    .ite (.bin .eq (.var "b") (.int 0)) [
      .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "division_by_zero"))])] [],
    .ite (.bin .and (.bin .eq (.var "a") (.glob "CCAM_I64_MIN")) (.bin .eq (.var "b") (.neg (.int 1)))) [
      .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "integer_overflow"))])] [],
    .ret (.new "CCAMIntResult" [("ok", (.bool true)), ("value", (.bin .div (.var "a") (.var "b"))), ("trap", (.str ""))])]

def ccam_rem : Func where
  params := ["a", "b"]
  body := [
    .ite (.bin .eq (.var "b") (.int 0)) [
      .ret (.new "CCAMIntResult" [("ok", (.bool false)), ("value", (.int 0)), ("trap", (.str "division_by_zero"))])] [],
    .ite (.bin .and (.bin .eq (.var "a") (.glob "CCAM_I64_MIN")) (.bin .eq (.var "b") (.neg (.int 1)))) [
      .ret (.new "CCAMIntResult" [("ok", (.bool true)), ("value", (.int 0)), ("trap", (.str ""))])] [],
    .ret (.new "CCAMIntResult" [("ok", (.bool true)), ("value", (.bin .rem (.var "a") (.var "b"))), ("trap", (.str ""))])]

def ccam_empty_call_machine : Func where
  params := []
  body := [
    .decl "functions" .newList,
    .decl "frames" .newList,
    .ret (.new "CCAMCallMachine" [("functions", (.var "functions")), ("frames", (.var "frames")), ("call_site_lookup", .newList), ("frame_depth", (.int 0)), ("next_frame_id", (.int 1)), ("memory", (.call "ccam_mem_manager" [(.glob "CCAM_MEM_MAX_REGIONS"), (.glob "CCAM_MEM_MAX_BYTES")])), ("steps", (.int 0)), ("max_steps", (.int 0)), ("max_depth", (.int 0)), ("halted", (.bool true)), ("halt_has_value", (.bool false)), ("halt_value", (.int 0)), ("halt_bool_value", (.bool false)), ("trap_code", (.str "")), ("trap_function", (.str "")), ("trap_pc", (.int 0)), ("trap_detail", (.str "")), ("output_bytes", .newList), ("max_output_bytes", (.int 0))])]

def ccam_copy_function : Func where
  params := ["source"]
  body := [
    .decl "types" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "source") "register_types"))) [
        .expr (.push (.var "types") (.index (.field (.var "source") "register_types") (.var "i")))] [.update (.var "i") .add (.int 1)]],
    .decl "instructions" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "source") "instructions"))) [
        .expr (.push (.var "instructions") (.call "ccam_copy_instruction" [(.index (.field (.var "source") "instructions") (.var "i"))]))] [.update (.var "i") .add (.int 1)]],
    .decl "call_sites" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "source") "call_sites"))) [
        .expr (.push (.var "call_sites") (.call "ccam_copy_call_site" [(.index (.field (.var "source") "call_sites") (.var "i"))]))] [.update (.var "i") .add (.int 1)]],
    .ret (.new "CCAMFunction" [("name", (.field (.var "source") "name")), ("register_types", (.var "types")), ("parameter_count", (.field (.var "source") "parameter_count")), ("return_type", (.field (.var "source") "return_type")), ("instructions", (.var "instructions")), ("call_sites", (.var "call_sites"))])]

def ccam_mem_manager : Func where
  params := ["max_regions", "max_capacity"]
  body := [
    .decl "regions" .newList,
    .ret (.new "CCAMMemManager" [("regions", (.var "regions")), ("next_identity", (.int 1)), ("live_regions", (.int 0)), ("live_capacity", (.int 0)), ("max_regions", (.var "max_regions")), ("max_capacity", (.var "max_capacity"))])]

def ccam_validation_error : Func where
  params := ["error"]
  body := [
    .ret (.new "CCAMValidationResult" [("ok", (.bool false)), ("error", (.var "error"))])]

def ccam_validate_call_sites : Func where
  params := ["functions", "function_index"]
  body := [
    .decl "fn" (.index (.var "functions") (.var "function_index")),
    .decl "seen" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "fn") "instructions"))) [
        .expr (.push (.var "seen") (.bool false))] [.update (.var "i") .add (.int 1)]],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "fn") "call_sites"))) [
        .decl "site" (.index (.field (.var "fn") "call_sites") (.var "i")),
        .ite (.bin .or (.bin .lt (.field (.var "site") "instruction_index") (.int 0)) (.bin .ge (.field (.var "site") "instruction_index") (.len (.field (.var "fn") "instructions")))) [
          .ret (.call "ccam_validation_error" [(.str "invalid_call_site_pc")])] [],
        .ite (.index (.var "seen") (.field (.var "site") "instruction_index")) [
          .ret (.call "ccam_validation_error" [(.str "duplicate_call_site")])] [],
        .assign (.index (.var "seen") (.field (.var "site") "instruction_index")) (.bool true),
        .ite (.bin .ne (.field (.index (.field (.var "fn") "instructions") (.field (.var "site") "instruction_index")) "op") (.glob "CCAM_OP_CALL")) [
          .ret (.call "ccam_validation_error" [(.str "call_site_without_call")])] [],
        .ite (.bin .or (.bin .lt (.field (.var "site") "callee_index") (.int 0)) (.bin .ge (.field (.var "site") "callee_index") (.len (.var "functions")))) [
          .ret (.call "ccam_validation_error" [(.str "unknown_function")])] [],
        .decl "callee" (.index (.var "functions") (.field (.var "site") "callee_index")),
        .ite (.bin .ne (.len (.field (.var "site") "argument_registers")) (.field (.var "callee") "parameter_count")) [
          .ret (.call "ccam_validation_error" [(.str "call_arity_mismatch")])] [],
        .block [
          .decl "arg" (.int 0),
          .loop (.bin .lt (.var "arg") (.len (.field (.var "site") "argument_registers"))) [
            .decl "source_index" (.index (.field (.var "site") "argument_registers") (.var "arg")),
            .ite (.bin .or (.bin .lt (.var "source_index") (.int 0)) (.bin .ge (.var "source_index") (.len (.field (.var "fn") "register_types")))) [
              .ret (.call "ccam_validation_error" [(.str "invalid_call_argument_register")])] [],
            .ite (.bin .ne (.index (.field (.var "fn") "register_types") (.var "source_index")) (.index (.field (.var "callee") "register_types") (.var "arg"))) [
              .ret (.call "ccam_validation_error" [(.str "call_argument_type_mismatch")])] []] [.update (.var "arg") .add (.int 1)]],
        .ite (.bin .eq (.field (.var "callee") "return_type") (.glob "CCAM_RETURN_VOID")) [
          .ite (.field (.var "site") "has_destination") [
            .ret (.call "ccam_validation_error" [(.str "void_call_has_destination")])] []] [
          .ite (.not (.field (.var "site") "has_destination")) [
            .ret (.call "ccam_validation_error" [(.str "nonvoid_call_missing_destination")])] [],
          .ite (.bin .or (.bin .lt (.field (.var "site") "destination_register") (.int 0)) (.bin .ge (.field (.var "site") "destination_register") (.len (.field (.var "fn") "register_types")))) [
            .ret (.call "ccam_validation_error" [(.str "invalid_call_destination")])] [],
          .decl "expected_type" (.glob "CCAM_TYPE_INT"),
          .ite (.bin .eq (.field (.var "callee") "return_type") (.glob "CCAM_RETURN_BOOL")) [
            .assign (.var "expected_type") (.glob "CCAM_TYPE_BOOL")] [],
          .ite (.bin .ne (.index (.field (.var "fn") "register_types") (.field (.var "site") "destination_register")) (.var "expected_type")) [
            .ret (.call "ccam_validation_error" [(.str "call_destination_type_mismatch")])] []]] [.update (.var "i") .add (.int 1)]],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "fn") "instructions"))) [
        .ite (.bin .and (.bin .eq (.field (.index (.field (.var "fn") "instructions") (.var "i")) "op") (.glob "CCAM_OP_CALL")) (.not (.index (.var "seen") (.var "i")))) [
          .ret (.call "ccam_validation_error" [(.str "missing_call_site")])] [],
        .ite (.bin .and (.bin .ne (.field (.index (.field (.var "fn") "instructions") (.var "i")) "op") (.glob "CCAM_OP_CALL")) (.index (.var "seen") (.var "i"))) [
          .ret (.call "ccam_validation_error" [(.str "call_site_without_call")])] []] [.update (.var "i") .add (.int 1)]],
    .ret (.call "ccam_validation_ok" [])]

def ccam_copy_instruction : Func where
  params := ["source"]
  body := [
    .ret (.new "CCAMInstruction" [("op", (.field (.var "source") "op")), ("dst", (.field (.var "source") "dst")), ("lhs", (.field (.var "source") "lhs")), ("rhs", (.field (.var "source") "rhs")), ("src", (.field (.var "source") "src")), ("target", (.field (.var "source") "target")), ("if_true", (.field (.var "source") "if_true")), ("if_false", (.field (.var "source") "if_false")), ("int_value", (.field (.var "source") "int_value")), ("bool_value", (.field (.var "source") "bool_value")), ("reason", (.field (.var "source") "reason")), ("byte_data", (.call "ccam_copy_byte_data" [(.field (.var "source") "byte_data")]))])]

def ccam_validate_single_frame : Func where
  params := ["register_types", "instructions", "return_type"]
  body := [
    .ite (.bin .gt (.len (.var "register_types")) (.glob "CCAM_MAX_REGISTERS")) [
      .ret (.call "ccam_validation_error" [(.str "register_limit_exceeded")])] [],
    .ite (.bin .gt (.len (.var "instructions")) (.glob "CCAM_MAX_INSTRUCTIONS")) [
      .ret (.call "ccam_validation_error" [(.str "instruction_limit_exceeded")])] [],
    .decl "register_check" (.call "ccam_registers_create" [(.var "register_types")]),
    .ite (.not (.field (.var "register_check") "ok")) [
      .ret (.call "ccam_validation_error" [(.field (.var "register_check") "error")])] [],
    .ite (.bin .and (.bin .and (.bin .ne (.var "return_type") (.glob "CCAM_RETURN_INT")) (.bin .ne (.var "return_type") (.glob "CCAM_RETURN_BOOL"))) (.bin .ne (.var "return_type") (.glob "CCAM_RETURN_VOID"))) [
      .ret (.call "ccam_validation_error" [(.str "invalid_return_type")])] [],
    .ite (.bin .eq (.len (.var "instructions")) (.int 0)) [
      .ret (.call "ccam_validation_error" [(.str "empty_instruction_sequence")])] [],
    .decl "total_output_literal_bytes" (.int 0),
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "instructions"))) [
        .decl "instruction" (.index (.var "instructions") (.var "i")),
        .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_EMIT_BYTES")) [
          .ite (.bin .gt (.len (.field (.var "instruction") "byte_data")) (.bin .sub (.glob "CCAM_MAX_OUTPUT_BYTES") (.var "total_output_literal_bytes"))) [
            .ret (.call "ccam_validation_error" [(.str "output_literal_limit_exceeded")])] [],
          .update (.var "total_output_literal_bytes") .add (.len (.field (.var "instruction") "byte_data")),
          .block [
            .decl "b" (.int 0),
            .loop (.bin .lt (.var "b") (.len (.field (.var "instruction") "byte_data"))) [
              .ite (.bin .or (.bin .lt (.index (.field (.var "instruction") "byte_data") (.var "b")) (.int 0)) (.bin .gt (.index (.field (.var "instruction") "byte_data") (.var "b")) (.int 255))) [
                .ret (.call "ccam_validation_error" [(.str "invalid_output_byte")])] []] [.update (.var "b") .add (.int 1)]]] [
          .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CONST_I")) [
            .ite (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "dst"), (.glob "CCAM_TYPE_INT")])) [
              .ret (.call "ccam_validation_error" [(.str "invalid_or_mistyped_destination")])] []] [
            .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CONST_B")) [
              .ite (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "dst"), (.glob "CCAM_TYPE_BOOL")])) [
                .ret (.call "ccam_validation_error" [(.str "invalid_or_mistyped_destination")])] []] [
              .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_MOVE")) [
                .ite (.bin .or (.bin .or (.bin .or (.bin .lt (.field (.var "instruction") "src") (.int 0)) (.bin .ge (.field (.var "instruction") "src") (.len (.var "register_types")))) (.bin .lt (.field (.var "instruction") "dst") (.int 0))) (.bin .ge (.field (.var "instruction") "dst") (.len (.var "register_types")))) [
                  .ret (.call "ccam_validation_error" [(.str "invalid_register")])] [],
                .ite (.bin .ne (.index (.var "register_types") (.field (.var "instruction") "src")) (.index (.var "register_types") (.field (.var "instruction") "dst"))) [
                  .ret (.call "ccam_validation_error" [(.str "register_type_mismatch")])] []] [
                .ite (.bin .or (.bin .or (.bin .or (.bin .or (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_ADD_I")) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_SUB_I"))) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_MUL_I"))) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_DIV_I"))) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_REM_I"))) [
                  .ite (.bin .or (.bin .or (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "dst"), (.glob "CCAM_TYPE_INT")])) (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "lhs"), (.glob "CCAM_TYPE_INT")]))) (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "rhs"), (.glob "CCAM_TYPE_INT")]))) [
                    .ret (.call "ccam_validation_error" [(.str "invalid_or_mistyped_integer_operand")])] []] [
                  .ite (.bin .or (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_EQ_I")) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_LT_I"))) [
                    .ite (.bin .or (.bin .or (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "dst"), (.glob "CCAM_TYPE_BOOL")])) (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "lhs"), (.glob "CCAM_TYPE_INT")]))) (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "rhs"), (.glob "CCAM_TYPE_INT")]))) [
                      .ret (.call "ccam_validation_error" [(.str "invalid_or_mistyped_comparison_operand")])] []] [
                    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_NOT_B")) [
                      .ite (.bin .or (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "dst"), (.glob "CCAM_TYPE_BOOL")])) (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "lhs"), (.glob "CCAM_TYPE_BOOL")]))) [
                        .ret (.call "ccam_validation_error" [(.str "invalid_or_mistyped_boolean_operand")])] []] [
                      .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_JUMP")) [
                        .ite (.not (.call "ccam_valid_target" [(.var "instructions"), (.field (.var "instruction") "target")])) [
                          .ret (.call "ccam_validation_error" [(.str "invalid_branch_target")])] []] [
                        .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_BRANCH")) [
                          .ite (.not (.call "ccam_register_has_type" [(.var "register_types"), (.field (.var "instruction") "lhs"), (.glob "CCAM_TYPE_BOOL")])) [
                            .ret (.call "ccam_validation_error" [(.str "invalid_or_mistyped_branch_condition")])] [],
                          .ite (.bin .or (.not (.call "ccam_valid_target" [(.var "instructions"), (.field (.var "instruction") "if_true")])) (.not (.call "ccam_valid_target" [(.var "instructions"), (.field (.var "instruction") "if_false")]))) [
                            .ret (.call "ccam_validation_error" [(.str "invalid_branch_target")])] []] [
                          .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET")) [
                            .ite (.bin .or (.bin .lt (.field (.var "instruction") "lhs") (.int 0)) (.bin .ge (.field (.var "instruction") "lhs") (.len (.var "register_types")))) [
                              .ret (.call "ccam_validation_error" [(.str "invalid_return_register")])] [],
                            .ite (.bin .and (.bin .eq (.var "return_type") (.glob "CCAM_RETURN_INT")) (.bin .ne (.index (.var "register_types") (.field (.var "instruction") "lhs")) (.glob "CCAM_TYPE_INT"))) [
                              .ret (.call "ccam_validation_error" [(.str "return_type_mismatch")])] [],
                            .ite (.bin .and (.bin .eq (.var "return_type") (.glob "CCAM_RETURN_BOOL")) (.bin .ne (.index (.var "register_types") (.field (.var "instruction") "lhs")) (.glob "CCAM_TYPE_BOOL"))) [
                              .ret (.call "ccam_validation_error" [(.str "return_type_mismatch")])] [],
                            .ite (.bin .eq (.var "return_type") (.glob "CCAM_RETURN_VOID")) [
                              .ret (.call "ccam_validation_error" [(.str "return_type_mismatch")])] []] [
                            .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET_VOID")) [
                              .ite (.bin .ne (.var "return_type") (.glob "CCAM_RETURN_VOID")) [
                                .ret (.call "ccam_validation_error" [(.str "return_type_mismatch")])] []] [
                              .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_TRAP")) [
                                .ite (.not (.call "ccam_valid_trap_reason" [(.field (.var "instruction") "reason")])) [
                                  .ret (.call "ccam_validation_error" [(.str "invalid_trap_reason")])] []] [
                                .ret (.call "ccam_validation_error" [(.str "invalid_instruction")])]]]]]]]]]]]]] [.update (.var "i") .add (.int 1)]],
    .decl "reachable" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "instructions"))) [
        .expr (.push (.var "reachable") (.bool false))] [.update (.var "i") .add (.int 1)]],
    .decl "worklist" .newList,
    .assign (.index (.var "reachable") (.int 0)) (.bool true),
    .expr (.push (.var "worklist") (.int 0)),
    .decl "worklist_index" (.int 0),
    .loop (.bin .lt (.var "worklist_index") (.len (.var "worklist"))) [
      .decl "i" (.index (.var "worklist") (.var "worklist_index")),
      .update (.var "worklist_index") .add (.int 1),
      .decl "instruction" (.index (.var "instructions") (.var "i")),
      .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_JUMP")) [
        .ite (.not (.index (.var "reachable") (.field (.var "instruction") "target"))) [
          .assign (.index (.var "reachable") (.field (.var "instruction") "target")) (.bool true),
          .expr (.push (.var "worklist") (.field (.var "instruction") "target"))] []] [
        .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_BRANCH")) [
          .ite (.not (.index (.var "reachable") (.field (.var "instruction") "if_true"))) [
            .assign (.index (.var "reachable") (.field (.var "instruction") "if_true")) (.bool true),
            .expr (.push (.var "worklist") (.field (.var "instruction") "if_true"))] [],
          .ite (.not (.index (.var "reachable") (.field (.var "instruction") "if_false"))) [
            .assign (.index (.var "reachable") (.field (.var "instruction") "if_false")) (.bool true),
            .expr (.push (.var "worklist") (.field (.var "instruction") "if_false"))] []] [
          .ite (.bin .and (.bin .and (.bin .ne (.field (.var "instruction") "op") (.glob "CCAM_OP_RET")) (.bin .ne (.field (.var "instruction") "op") (.glob "CCAM_OP_RET_VOID"))) (.bin .ne (.field (.var "instruction") "op") (.glob "CCAM_OP_TRAP"))) [
            .ite (.bin .ge (.bin .add (.var "i") (.int 1)) (.len (.var "instructions"))) [
              .ret (.call "ccam_validation_error" [(.str "reachable_fallthrough")])] [],
            .ite (.not (.index (.var "reachable") (.bin .add (.var "i") (.int 1)))) [
              .assign (.index (.var "reachable") (.bin .add (.var "i") (.int 1))) (.bool true),
              .expr (.push (.var "worklist") (.bin .add (.var "i") (.int 1)))] []] []]]] [],
    .ret (.call "ccam_validation_ok" [])]

def ccam_validate_function_control_flow : Func where
  params := ["instructions"]
  body := [
    .ite (.bin .eq (.len (.var "instructions")) (.int 0)) [
      .ret (.call "ccam_validation_error" [(.str "empty_instruction_sequence")])] [],
    .decl "reachable" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "instructions"))) [
        .expr (.push (.var "reachable") (.bool false))] [.update (.var "i") .add (.int 1)]],
    .decl "worklist" .newList,
    .assign (.index (.var "reachable") (.int 0)) (.bool true),
    .expr (.push (.var "worklist") (.int 0)),
    .decl "cursor" (.int 0),
    .loop (.bin .lt (.var "cursor") (.len (.var "worklist"))) [
      .decl "pc" (.index (.var "worklist") (.var "cursor")),
      .update (.var "cursor") .add (.int 1),
      .decl "instruction" (.index (.var "instructions") (.var "pc")),
      .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_JUMP")) [
        .ite (.not (.index (.var "reachable") (.field (.var "instruction") "target"))) [
          .assign (.index (.var "reachable") (.field (.var "instruction") "target")) (.bool true),
          .expr (.push (.var "worklist") (.field (.var "instruction") "target"))] []] [
        .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_BRANCH")) [
          .ite (.not (.index (.var "reachable") (.field (.var "instruction") "if_true"))) [
            .assign (.index (.var "reachable") (.field (.var "instruction") "if_true")) (.bool true),
            .expr (.push (.var "worklist") (.field (.var "instruction") "if_true"))] [],
          .ite (.not (.index (.var "reachable") (.field (.var "instruction") "if_false"))) [
            .assign (.index (.var "reachable") (.field (.var "instruction") "if_false")) (.bool true),
            .expr (.push (.var "worklist") (.field (.var "instruction") "if_false"))] []] [
          .ite (.bin .or (.bin .or (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET")) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET_VOID"))) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_TRAP"))) [] [
            .ite (.bin .ge (.bin .add (.var "pc") (.int 1)) (.len (.var "instructions"))) [
              .ret (.call "ccam_validation_error" [(.str "reachable_fallthrough")])] [],
            .ite (.not (.index (.var "reachable") (.bin .add (.var "pc") (.int 1)))) [
              .assign (.index (.var "reachable") (.bin .add (.var "pc") (.int 1))) (.bool true),
              .expr (.push (.var "worklist") (.bin .add (.var "pc") (.int 1)))] []]]]] [],
    .ret (.call "ccam_validation_ok" [])]

def ccam_validation_ok : Func where
  params := []
  body := [
    .ret (.new "CCAMValidationResult" [("ok", (.bool true)), ("error", (.str ""))])]

def ccam_x64_init_slot : Func where
  params := ["register_index", "register_count"]
  body := [
    .ret (.bin .add (.bin .add (.str "-") (.prim .intToStr [(.bin .mul (.bin .add (.bin .add (.var "register_count") (.var "register_index")) (.int 1)) (.int 8))])) (.str "(%rbp)"))]

def ccam_x64_slot : Func where
  params := ["register_index"]
  body := [
    .ret (.bin .add (.bin .add (.str "-") (.prim .intToStr [(.bin .mul (.bin .add (.var "register_index") (.int 1)) (.int 8))])) (.str "(%rbp)"))]

def ccam_x64_mark_initialized : Func where
  params := ["output", "register_index", "register_count"]
  body := [
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq $1, ") (.call "ccam_x64_init_slot" [(.var "register_index"), (.var "register_count")]))])]

def ccam_x64_emit_instruction : Func where
  params := ["output", "functions", "fn", "function_index", "instruction_index"]
  body := [
    .decl "instruction" (.index (.field (.var "fn") "instructions") (.var "instruction_index")),
    .decl "here" (.call "ccam_x64_instruction_label" [(.var "function_index"), (.var "instruction_index")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.var "here") (.str ":"))]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq cap_steps(%rip), %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq cap_max_steps(%rip), %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jae .Lcap_trap_step_limit")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    addq $1, %rax")]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq %rax, cap_steps(%rip)")]),
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_EMIT_BYTES")) [
      .decl "byte_count" (.len (.field (.var "instruction") "byte_data")),
      .ite (.bin .eq (.var "byte_count") (.int 0)) [
        .ret (.bool true)] [],
      .decl "label" (.call "ccam_x64_output_data_label" [(.var "function_index"), (.var "instruction_index")]),
      .decl "write_loop" (.bin .add (.var "label") (.str "_write")),
      .decl "retry" (.bin .add (.var "label") (.str "_retry")),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq cap_output_count(%rip), %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq $") (.prim .intToStr [(.bin .sub (.glob "CCAM_MAX_OUTPUT_BYTES") (.var "byte_count"))])) (.str ", %rcx"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq %rcx, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    ja .Lcap_trap_output_limit")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    leaq ") (.var "label")) (.str "(%rip), %rsi"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq $") (.prim .intToStr [(.var "byte_count")])) (.str ", %rdx"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    xorq %r8, %r8")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.var "write_loop") (.str ":"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.var "retry") (.str ":"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $1, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq $1, %rdi")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    syscall")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq $-4, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    jne ") (.var "label")) (.str "_not_eintr"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    addq $1, %r8")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq $64, %r8")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    ja .Lcap_output_failure")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    jmp ") (.var "retry"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.var "label") (.str "_not_eintr:"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    testq %rax, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jle .Lcap_output_failure")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq %rdx, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    ja .Lcap_output_failure")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    xorq %r8, %r8")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    addq %rax, %rsi")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    subq %rax, %rdx")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    addq %rax, cap_output_count(%rip)")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    testq %rdx, %rdx")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    jne ") (.var "write_loop"))]),
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CONST_I")) [
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movabsq $") (.prim .intToStr [(.field (.var "instruction") "int_value")])) (.str ", %rax"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "dst")]))]),
      .expr (.call "ccam_x64_mark_initialized" [(.var "output"), (.field (.var "instruction") "dst"), (.len (.field (.var "fn") "register_types"))]),
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CONST_B")) [
      .decl "value" (.int 0),
      .ite (.field (.var "instruction") "bool_value") [
        .assign (.var "value") (.int 1)] [],
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq $") (.prim .intToStr [(.var "value")])) (.str ", %rax"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "dst")]))]),
      .expr (.call "ccam_x64_mark_initialized" [(.var "output"), (.field (.var "instruction") "dst"), (.len (.field (.var "fn") "register_types"))]),
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_MOVE")) [
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "src"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq ") (.call "ccam_x64_slot" [(.field (.var "instruction") "src")])) (.str ", %rax"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "dst")]))]),
      .expr (.call "ccam_x64_mark_initialized" [(.var "output"), (.field (.var "instruction") "dst"), (.len (.field (.var "fn") "register_types"))]),
      .ret (.bool true)] [],
    .ite (.bin .or (.bin .or (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_ADD_I")) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_SUB_I"))) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_MUL_I"))) [
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "lhs"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "rhs"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq ") (.call "ccam_x64_slot" [(.field (.var "instruction") "lhs")])) (.str ", %rax"))]),
      .decl "operation" (.str "addq"),
      .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_SUB_I")) [
        .assign (.var "operation") (.str "subq")] [],
      .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_MUL_I")) [
        .assign (.var "operation") (.str "imulq")] [],
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.bin .add (.bin .add (.str "    ") (.var "operation")) (.str " ")) (.call "ccam_x64_slot" [(.field (.var "instruction") "rhs")])) (.str ", %rax"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jo .Lcap_trap_overflow")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "dst")]))]),
      .expr (.call "ccam_x64_mark_initialized" [(.var "output"), (.field (.var "instruction") "dst"), (.len (.field (.var "fn") "register_types"))]),
      .ret (.bool true)] [],
    .ite (.bin .or (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_DIV_I")) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_REM_I"))) [
      .decl "safe" (.bin .add (.bin .add (.bin .add (.str ".Lcap_f") (.prim .intToStr [(.var "function_index")])) (.str "_divsafe")) (.prim .intToStr [(.var "instruction_index")])),
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "lhs"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "rhs"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq ") (.call "ccam_x64_slot" [(.field (.var "instruction") "lhs")])) (.str ", %rax"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq ") (.call "ccam_x64_slot" [(.field (.var "instruction") "rhs")])) (.str ", %rcx"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    testq %rcx, %rcx")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    je .Lcap_trap_divzero")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq $-1, %rcx")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    jne ") (.var "safe"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movabsq $-9223372036854775808, %rdx")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq %rdx, %rax")]),
      .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_REM_I")) [
        .decl "done" (.bin .add (.bin .add (.bin .add (.str ".Lcap_f") (.prim .intToStr [(.var "function_index")])) (.str "_remdone")) (.prim .intToStr [(.var "instruction_index")])),
        .decl "rem_min" (.bin .add (.bin .add (.bin .add (.str ".Lcap_f") (.prim .intToStr [(.var "function_index")])) (.str "_remmin")) (.prim .intToStr [(.var "instruction_index")])),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    je ") (.var "rem_min"))]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.var "safe") (.str ":"))]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cqo")]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.str "    idivq %rcx")]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq %rdx, %rax")]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "dst")]))]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    jmp ") (.var "done"))]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.var "rem_min") (.str ":"))]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.str "    xorq %rax, %rax")]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "dst")]))]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.var "done") (.str ":"))])] [
        .expr (.call "ccam_x64_line" [(.var "output"), (.str "    je .Lcap_trap_overflow")]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.var "safe") (.str ":"))]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cqo")]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.str "    idivq %rcx")]),
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "dst")]))])],
      .expr (.call "ccam_x64_mark_initialized" [(.var "output"), (.field (.var "instruction") "dst"), (.len (.field (.var "fn") "register_types"))]),
      .ret (.bool true)] [],
    .ite (.bin .or (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_EQ_I")) (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_LT_I"))) [
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "lhs"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "rhs"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq ") (.call "ccam_x64_slot" [(.field (.var "instruction") "lhs")])) (.str ", %rax"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    cmpq ") (.call "ccam_x64_slot" [(.field (.var "instruction") "rhs")])) (.str ", %rax"))]),
      .decl "condition" (.str "sete"),
      .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_LT_I")) [
        .assign (.var "condition") (.str "setl")] [],
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    ") (.var "condition")) (.str " %al"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movzbq %al, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "dst")]))]),
      .expr (.call "ccam_x64_mark_initialized" [(.var "output"), (.field (.var "instruction") "dst"), (.len (.field (.var "fn") "register_types"))]),
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_NOT_B")) [
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "lhs"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    cmpq $0, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "lhs")]))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    sete %al")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movzbq %al, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "dst")]))]),
      .expr (.call "ccam_x64_mark_initialized" [(.var "output"), (.field (.var "instruction") "dst"), (.len (.field (.var "fn") "register_types"))]),
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_JUMP")) [
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    jmp ") (.call "ccam_x64_instruction_label" [(.var "function_index"), (.field (.var "instruction") "target")]))]),
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_BRANCH")) [
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "lhs"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    cmpq $0, ") (.call "ccam_x64_slot" [(.field (.var "instruction") "lhs")]))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    jne ") (.call "ccam_x64_instruction_label" [(.var "function_index"), (.field (.var "instruction") "if_true")]))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    jmp ") (.call "ccam_x64_instruction_label" [(.var "function_index"), (.field (.var "instruction") "if_false")]))]),
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_CALL")) [
      .decl "site" (.call "ccam_x64_find_call_site" [(.var "fn"), (.var "instruction_index")]),
      .ite (.bin .or (.bin .or (.bin .or (.bin .lt (.field (.var "site") "instruction_index") (.int 0)) (.bin .lt (.field (.var "site") "callee_index") (.int 0))) (.bin .ge (.field (.var "site") "callee_index") (.len (.var "functions")))) (.bin .gt (.len (.field (.var "site") "argument_registers")) (.glob "CCAM_X64_MAX_ARGUMENTS"))) [
        .ret (.bool false)] [],
      .decl "argument_registers" .newList,
      .expr (.push (.var "argument_registers") (.str "%rdi")),
      .expr (.push (.var "argument_registers") (.str "%rsi")),
      .expr (.push (.var "argument_registers") (.str "%rdx")),
      .expr (.push (.var "argument_registers") (.str "%rcx")),
      .expr (.push (.var "argument_registers") (.str "%r8")),
      .expr (.push (.var "argument_registers") (.str "%r9")),
      .block [
        .decl "a" (.int 0),
        .loop (.bin .lt (.var "a") (.len (.field (.var "site") "argument_registers"))) [
          .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.index (.field (.var "site") "argument_registers") (.var "a")), (.len (.field (.var "fn") "register_types"))]),
          .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.bin .add (.str "    movq ") (.call "ccam_x64_slot" [(.index (.field (.var "site") "argument_registers") (.var "a"))])) (.str ", ")) (.index (.var "argument_registers") (.var "a")))])] [.update (.var "a") .add (.int 1)]],
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq cap_depth(%rip), %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    cmpq cap_max_depth(%rip), %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jae .Lcap_trap_call_depth")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    addq $1, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    movq %rax, cap_depth(%rip)")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    call ") (.call "ccam_x64_function_label" [(.field (.var "site") "callee_index")]))]),
      .ite (.field (.var "site") "has_destination") [
        .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    movq %rax, ") (.call "ccam_x64_slot" [(.field (.var "site") "destination_register")]))]),
        .expr (.call "ccam_x64_mark_initialized" [(.var "output"), (.field (.var "site") "destination_register"), (.len (.field (.var "fn") "register_types"))])] [],
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET")) [
      .expr (.call "ccam_x64_check_initialized" [(.var "output"), (.field (.var "instruction") "lhs"), (.len (.field (.var "fn") "register_types"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.bin .add (.str "    movq ") (.call "ccam_x64_slot" [(.field (.var "instruction") "lhs")])) (.str ", %rax"))]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    subq $1, cap_depth(%rip)")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    leave")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    ret")]),
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_RET_VOID")) [
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    xorq %rax, %rax")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    subq $1, cap_depth(%rip)")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    leave")]),
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    ret")]),
      .ret (.bool true)] [],
    .ite (.bin .eq (.field (.var "instruction") "op") (.glob "CCAM_OP_TRAP")) [
      .expr (.call "ccam_x64_line" [(.var "output"), (.str "    jmp .Lcap_trap_explicit")]),
      .ret (.bool true)] [],
    .ret (.bool false)]

def ccam_x64_output_data_label : Func where
  params := ["function_index", "instruction_index"]
  body := [
    .ret (.bin .add (.bin .add (.bin .add (.str ".Lcap_out_f") (.prim .intToStr [(.var "function_index")])) (.str "_i")) (.prim .intToStr [(.var "instruction_index")]))]

def ccam_direct_visit : Func where
  params := ["work", "seen", "pc"]
  body := [
    .ite (.bin .and (.bin .ge (.var "pc") (.int 0)) (.not (.index (.var "seen") (.var "pc")))) [
      .assign (.index (.var "seen") (.var "pc")) (.bool true),
      .expr (.push (.var "work") (.var "pc"))] []]

def native_binary_field : Func where
  params := ["value", "width"]
  body := [
    .decl "bytes" .newList,
    .ite (.bin .or (.bin .lt (.var "value") (.int 0)) (.bin .and (.bin .and (.bin .and (.bin .ne (.var "width") (.int 1)) (.bin .ne (.var "width") (.int 2))) (.bin .ne (.var "width") (.int 4))) (.bin .ne (.var "width") (.int 8)))) [
      .ret (.new "NativeBinaryField" [("ok", (.bool false)), ("bytes", (.var "bytes"))])] [],
    .ite (.bin .or (.bin .or (.bin .and (.bin .eq (.var "width") (.int 1)) (.bin .gt (.var "value") (.int 255))) (.bin .and (.bin .eq (.var "width") (.int 2)) (.bin .gt (.var "value") (.int 65535)))) (.bin .and (.bin .eq (.var "width") (.int 4)) (.bin .gt (.var "value") (.int 4294967295)))) [
      .ret (.new "NativeBinaryField" [("ok", (.bool false)), ("bytes", (.var "bytes"))])] [],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.var "width")) [
        .expr (.push (.var "bytes") (.bin .rem (.var "value") (.int 256))),
        .assign (.var "value") (.bin .div (.var "value") (.int 256))] [.update (.var "i") .add (.int 1)]],
    .ret (.new "NativeBinaryField" [("ok", (.bool true)), ("bytes", (.var "bytes"))])]

def ccam_direct_exit_syscall : Func where
  params := ["code"]
  body := [
    .expr (.push (.var "code") (.int 184)),
    .expr (.call "native_elf_field" [(.var "code"), (.int 60), (.int 4)]),
    .expr (.push (.var "code") (.int 15)),
    .expr (.push (.var "code") (.int 5)),
    .expr (.push (.var "code") (.int 15)),
    .expr (.push (.var "code") (.int 11))]

def ccam_direct_division : Func where
  params := ["code", "fixups", "remainder", "overflow", "divzero"]
  body := [
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 133)),
    .expr (.push (.var "code") (.int 201)),
    .expr (.call "ccam_direct_fixup" [(.var "code"), (.var "fixups"), (.int 132), (.var "divzero")]),
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 131)),
    .expr (.push (.var "code") (.int 249)),
    .expr (.push (.var "code") (.int 255)),
    .ite (.var "remainder") [
      .expr (.push (.var "code") (.int 117)),
      .expr (.push (.var "code") (.int 4)),
      .expr (.push (.var "code") (.int 49)),
      .expr (.push (.var "code") (.int 192)),
      .expr (.push (.var "code") (.int 235)),
      .expr (.push (.var "code") (.int 8))] [
      .expr (.push (.var "code") (.int 117)),
      .expr (.push (.var "code") (.int 19)),
      .expr (.call "ccam_direct_movabs" [(.var "code"), (.int 2), (.glob "CCAM_I64_MIN")]),
      .expr (.push (.var "code") (.int 72)),
      .expr (.push (.var "code") (.int 57)),
      .expr (.push (.var "code") (.int 208)),
      .expr (.call "ccam_direct_fixup" [(.var "code"), (.var "fixups"), (.int 132), (.var "overflow")])],
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 153)),
    .expr (.push (.var "code") (.int 72)),
    .expr (.push (.var "code") (.int 247)),
    .expr (.push (.var "code") (.int 249)),
    .ite (.var "remainder") [
      .expr (.push (.var "code") (.int 72)),
      .expr (.push (.var "code") (.int 137)),
      .expr (.push (.var "code") (.int 208))] []]

def native_alu64 : Func where
  params := ["op", "destination", "source"]
  body := [
    .decl "bytes" .newList,
    .ite (.bin .or (.bin .or (.bin .or (.bin .or (.bin .or (.bin .lt (.var "destination") (.int 0)) (.bin .gt (.var "destination") (.int 15))) (.bin .lt (.var "source") (.int 0))) (.bin .gt (.var "source") (.int 15))) (.bin .lt (.var "op") (.int 0))) (.bin .gt (.var "op") (.int 3))) [
      .ret (.new "NativeRel32Result" [("ok", (.bool false)), ("bytes", (.var "bytes"))])] [],
    .decl "opcode" (.int 1),
    .ite (.bin .eq (.var "op") (.glob "NATIVE_ALU_SUB")) [
      .assign (.var "opcode") (.int 41)] [],
    .ite (.bin .eq (.var "op") (.glob "NATIVE_ALU_CMP")) [
      .assign (.var "opcode") (.int 57)] [],
    .ite (.bin .eq (.var "op") (.glob "NATIVE_ALU_XOR")) [
      .assign (.var "opcode") (.int 49)] [],
    .expr (.push (.var "bytes") (.bin .add (.bin .add (.int 72) (.bin .mul (.bin .div (.var "source") (.int 8)) (.int 4))) (.bin .div (.var "destination") (.int 8)))),
    .expr (.push (.var "bytes") (.var "opcode")),
    .expr (.push (.var "bytes") (.bin .add (.bin .add (.int 192) (.bin .mul (.bin .rem (.var "source") (.int 8)) (.int 8))) (.bin .rem (.var "destination") (.int 8)))),
    .ret (.new "NativeRel32Result" [("ok", (.bool true)), ("bytes", (.var "bytes"))])]

def native_rel32_encode : Func where
  params := ["next_ip", "target"]
  body := [
    .decl "bytes" .newList,
    .ite (.bin .or (.bin .or (.bin .or (.bin .lt (.var "next_ip") (.int 0)) (.bin .lt (.var "target") (.int 0))) (.bin .gt (.var "next_ip") (.glob "NATIVE_REL32_IMAGE_LIMIT"))) (.bin .gt (.var "target") (.glob "NATIVE_REL32_IMAGE_LIMIT"))) [
      .ret (.new "NativeRel32Result" [("ok", (.bool false)), ("bytes", (.var "bytes"))])] [],
    .decl "displacement" (.bin .sub (.var "target") (.var "next_ip")),
    .ite (.bin .or (.bin .lt (.var "displacement") (.neg (.int 2147483648))) (.bin .gt (.var "displacement") (.int 2147483647))) [
      .ret (.new "NativeRel32Result" [("ok", (.bool false)), ("bytes", (.var "bytes"))])] [],
    .ite (.bin .lt (.var "displacement") (.int 0)) [
      .update (.var "displacement") .add (.int 4294967296)] [],
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.int 4)) [
        .expr (.push (.var "bytes") (.bin .rem (.var "displacement") (.int 256))),
        .assign (.var "displacement") (.bin .div (.var "displacement") (.int 256))] [.update (.var "i") .add (.int 1)]],
    .ret (.new "NativeRel32Result" [("ok", (.bool true)), ("bytes", (.var "bytes"))])]

def ccam_copy_call_site : Func where
  params := ["source"]
  body := [
    .decl "args" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "source") "argument_registers"))) [
        .expr (.push (.var "args") (.index (.field (.var "source") "argument_registers") (.var "i")))] [.update (.var "i") .add (.int 1)]],
    .ret (.new "CCAMCallSite" [("instruction_index", (.field (.var "source") "instruction_index")), ("callee_index", (.field (.var "source") "callee_index")), ("argument_registers", (.var "args")), ("destination_register", (.field (.var "source") "destination_register")), ("has_destination", (.field (.var "source") "has_destination"))])]

def ccam_copy_byte_data : Func where
  params := ["source"]
  body := [
    .decl "copied" .newList,
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.var "source"))) [
        .expr (.push (.var "copied") (.index (.var "source") (.var "i")))] [.update (.var "i") .add (.int 1)]],
    .ret (.var "copied")]

def ccam_register_has_type : Func where
  params := ["register_types", "index", "expected"]
  body := [
    .ite (.bin .or (.bin .lt (.var "index") (.int 0)) (.bin .ge (.var "index") (.len (.var "register_types")))) [
      .ret (.bool false)] [],
    .ret (.bin .eq (.index (.var "register_types") (.var "index")) (.var "expected"))]

def ccam_valid_target : Func where
  params := ["instructions", "target"]
  body := [
    .ret (.bin .and (.bin .ge (.var "target") (.int 0)) (.bin .lt (.var "target") (.len (.var "instructions"))))]

def ccam_valid_trap_reason : Func where
  params := ["reason"]
  body := [
    .decl "n" (.len (.var "reason")),
    .ite (.bin .or (.bin .eq (.var "n") (.int 0)) (.bin .gt (.var "n") (.int 64))) [
      .ret (.bool false)] [],
    .decl "first_ok" (.bool false),
    .decl "first" (.prim .slice [(.var "reason"), (.int 0), (.int 1)]),
    .block [
      .decl "code" (.int 97),
      .loop (.bin .le (.var "code") (.int 122)) [
        .ite (.bin .eq (.var "first") (.prim .charStr [(.var "code")])) [
          .assign (.var "first_ok") (.bool true)] []] [.update (.var "code") .add (.int 1)]],
    .ite (.not (.var "first_ok")) [
      .ret (.bool false)] [],
    .block [
      .decl "i" (.int 1),
      .loop (.bin .lt (.var "i") (.var "n")) [
        .decl "ch" (.prim .slice [(.var "reason"), (.var "i"), (.bin .add (.var "i") (.int 1))]),
        .decl "allowed" (.bool false),
        .block [
          .decl "code" (.int 97),
          .loop (.bin .le (.var "code") (.int 122)) [
            .ite (.bin .eq (.var "ch") (.prim .charStr [(.var "code")])) [
              .assign (.var "allowed") (.bool true)] []] [.update (.var "code") .add (.int 1)]],
        .block [
          .decl "code" (.int 48),
          .loop (.bin .le (.var "code") (.int 57)) [
            .ite (.bin .eq (.var "ch") (.prim .charStr [(.var "code")])) [
              .assign (.var "allowed") (.bool true)] []] [.update (.var "code") .add (.int 1)]],
        .ite (.bin .eq (.var "ch") (.str "_")) [
          .assign (.var "allowed") (.bool true)] [],
        .ite (.not (.var "allowed")) [
          .ret (.bool false)] []] [.update (.var "i") .add (.int 1)]],
    .ret (.bool true)]

def ccam_x64_instruction_label : Func where
  params := ["function_index", "instruction_index"]
  body := [
    .ret (.bin .add (.bin .add (.bin .add (.str ".Lcap_f") (.prim .intToStr [(.var "function_index")])) (.str "_i")) (.prim .intToStr [(.var "instruction_index")]))]

def ccam_x64_check_initialized : Func where
  params := ["output", "register_index", "register_count"]
  body := [
    .expr (.call "ccam_x64_line" [(.var "output"), (.bin .add (.str "    cmpq $0, ") (.call "ccam_x64_init_slot" [(.var "register_index"), (.var "register_count")]))]),
    .expr (.call "ccam_x64_line" [(.var "output"), (.str "    je .Lcap_trap_uninitialised")])]

def ccam_x64_find_call_site : Func where
  params := ["fn", "instruction_index"]
  body := [
    .block [
      .decl "i" (.int 0),
      .loop (.bin .lt (.var "i") (.len (.field (.var "fn") "call_sites"))) [
        .ite (.bin .eq (.field (.index (.field (.var "fn") "call_sites") (.var "i")) "instruction_index") (.var "instruction_index")) [
          .ret (.index (.field (.var "fn") "call_sites") (.var "i"))] []] [.update (.var "i") .add (.int 1)]],
    .ret (.new "CCAMCallSite" [("instruction_index", (.neg (.int 1))), ("callee_index", (.neg (.int 1))), ("argument_registers", .newList), ("destination_register", (.neg (.int 1))), ("has_destination", (.bool false))])]

def const_CCAM_OP_CALL : Expr := (.int 17)

def const_CCAM_TYPE_INT : Expr := (.int 1)

def const_CCAM_TYPE_BOOL : Expr := (.int 2)

def const_CCAM_I64_MAX : Expr := (.int 9223372036854775807)

def const_CCAM_OP_RET : Expr := (.int 13)

def const_CCAM_OP_RET_VOID : Expr := (.int 14)

def const_CCAM_RETURN_INT : Expr := (.int 1)

def const_CCAM_RETURN_BOOL : Expr := (.int 2)

def const_CCAM_RETURN_VOID : Expr := (.int 3)

def const_CCAM_MAX_OUTPUT_BYTES : Expr := (.int 1048576)

def const_CCAM_X64_MAX_NATIVE_INSTRUCTIONS : Expr := (.int 8192)

def const_CCAM_X64_MAX_NATIVE_REGISTERS : Expr := (.int 65536)

def const_CCAM_MAX_STEPS : Expr := (.int 10000000)

def const_CCAM_MAX_CALL_DEPTH : Expr := (.int 256)

def const_CCAM_X64_MAX_NATIVE_STACK_BYTES : Expr := (.int 33554432)

def const_CCAM_X64_EXIT_STATUS_MESSAGE : Expr := (.str "runtime check failed: main returned an exit status outside 0..255 [CWE-681 prevented]")

def const_CCAM_DIRECT_REGISTER_LIMIT : Expr := (.int 256)

def const_CCAM_DIRECT_CALL_REGISTERS : Expr := (.int 15)

def const_CCAM_DIRECT_INSTRUCTION_LIMIT : Expr := (.int 252)

def const_CCAM_OP_JUMP : Expr := (.int 11)

def const_CCAM_OP_TRAP : Expr := (.int 15)

def const_CCAM_DIRECT_CALL_DEPTH : Expr := (.int 16)

def const_CCAM_OP_CONST_I : Expr := (.int 1)

def const_CCAM_OP_CONST_B : Expr := (.int 2)

def const_CCAM_OP_MOVE : Expr := (.int 16)

def const_CCAM_OP_BRANCH : Expr := (.int 12)

def const_CCAM_OP_NOT_B : Expr := (.int 10)

def const_CCAM_OP_EMIT_BYTES : Expr := (.int 18)

def const_CCAM_OP_ADD_I : Expr := (.int 3)

def const_CCAM_OP_SUB_I : Expr := (.int 4)

def const_CCAM_OP_MUL_I : Expr := (.int 5)

def const_CCAM_OP_DIV_I : Expr := (.int 6)

def const_CCAM_OP_REM_I : Expr := (.int 7)

def const_CCAM_OP_EQ_I : Expr := (.int 8)

def const_CCAM_OP_LT_I : Expr := (.int 9)

def const_CCAM_MEM_MAX_REGIONS : Expr := (.int 8)

def const_CCAM_MEM_MAX_BYTES : Expr := (.int 4096)

def const_CCAM_MAX_FUNCTIONS : Expr := (.int 4096)

def const_CCAM_MAX_FUNCTION_NAME_BYTES : Expr := (.int 1024)

def const_CCAM_MAX_TOTAL_FUNCTION_NAME_BYTES : Expr := (.int 262144)

def const_CCAM_MAX_REGISTERS : Expr := (.int 4096)

def const_CCAM_MAX_TOTAL_REGISTERS : Expr := (.int 262144)

def const_CCAM_MAX_INSTRUCTIONS : Expr := (.int 65536)

def const_CCAM_MAX_CALL_ARGUMENTS : Expr := (.int 262144)

def const_CCAM_X64_MAX_ARGUMENTS : Expr := (.int 6)

def const_NATIVE_ALU_ADD : Expr := (.int 0)

def const_NATIVE_ALU_SUB : Expr := (.int 1)

def const_CCAM_I64_MIN : Expr := (.bin .sub (.neg (.int 9223372036854775807)) (.int 1))

def const_NATIVE_ALU_CMP : Expr := (.int 2)

def const_NATIVE_ALU_XOR : Expr := (.int 3)

def const_NATIVE_REL32_IMAGE_LIMIT : Expr := (.int 4294967296)

def func : String → Option Func
  | "ccam_call_machine_step" => some ccam_call_machine_step
  | "ccam_call_machine_create" => some ccam_call_machine_create
  | "ccam_x64_emit_linux_elf" => some ccam_x64_emit_linux_elf
  | "ccam_direct_elf_with_record" => some ccam_direct_elf_with_record
  | "ccam_call_machine_trap" => some ccam_call_machine_trap
  | "ccam_register_error" => some ccam_register_error
  | "ccam_register_read_int" => some ccam_register_read_int
  | "ccam_register_read_bool" => some ccam_register_read_bool
  | "ccam_registers_create" => some ccam_registers_create
  | "ccam_register_write_int" => some ccam_register_write_int
  | "ccam_register_write_bool" => some ccam_register_write_bool
  | "ccam_mem_unwind_frame" => some ccam_mem_unwind_frame
  | "ccam_machine_step" => some ccam_machine_step
  | "ccam_call_machine_create_with_output_budget" => some ccam_call_machine_create_with_output_budget
  | "ccam_validate_multi_function" => some ccam_validate_multi_function
  | "ccam_x64_line" => some ccam_x64_line
  | "ccam_x64_function_label" => some ccam_x64_function_label
  | "ccam_x64_emit_function" => some ccam_x64_emit_function
  | "ccam_x64_emit_output_literals" => some ccam_x64_emit_output_literals
  | "ccam_direct_error" => some ccam_direct_error
  | "ccam_direct_profile" => some ccam_direct_profile
  | "ccam_direct_stack_adjust" => some ccam_direct_stack_adjust
  | "native_elf_field" => some native_elf_field
  | "ccam_direct_call" => some ccam_direct_call
  | "ccam_direct_fixup" => some ccam_direct_fixup
  | "ccam_direct_jump" => some ccam_direct_jump
  | "ccam_direct_record" => some ccam_direct_record
  | "ccam_direct_exit" => some ccam_direct_exit
  | "ccam_direct_call_site" => some ccam_direct_call_site
  | "ccam_direct_slot" => some ccam_direct_slot
  | "ccam_direct_movabs" => some ccam_direct_movabs
  | "ccam_direct_write_result" => some ccam_direct_write_result
  | "ccam_direct_binary" => some ccam_direct_binary
  | "ccam_direct_terminal_trap" => some ccam_direct_terminal_trap
  | "native_link_image" => some native_link_image
  | "native_elf64_image_with_stack" => some native_elf64_image_with_stack
  | "ccam_register_int" => some ccam_register_int
  | "ccam_register_bool" => some ccam_register_bool
  | "ccam_mem_manager_valid" => some ccam_mem_manager_valid
  | "ccam_add" => some ccam_add
  | "ccam_machine_trap" => some ccam_machine_trap
  | "ccam_machine_advance" => some ccam_machine_advance
  | "ccam_sub" => some ccam_sub
  | "ccam_mul" => some ccam_mul
  | "ccam_div" => some ccam_div
  | "ccam_rem" => some ccam_rem
  | "ccam_empty_call_machine" => some ccam_empty_call_machine
  | "ccam_copy_function" => some ccam_copy_function
  | "ccam_mem_manager" => some ccam_mem_manager
  | "ccam_validation_error" => some ccam_validation_error
  | "ccam_validate_call_sites" => some ccam_validate_call_sites
  | "ccam_copy_instruction" => some ccam_copy_instruction
  | "ccam_validate_single_frame" => some ccam_validate_single_frame
  | "ccam_validate_function_control_flow" => some ccam_validate_function_control_flow
  | "ccam_validation_ok" => some ccam_validation_ok
  | "ccam_x64_init_slot" => some ccam_x64_init_slot
  | "ccam_x64_slot" => some ccam_x64_slot
  | "ccam_x64_mark_initialized" => some ccam_x64_mark_initialized
  | "ccam_x64_emit_instruction" => some ccam_x64_emit_instruction
  | "ccam_x64_output_data_label" => some ccam_x64_output_data_label
  | "ccam_direct_visit" => some ccam_direct_visit
  | "native_binary_field" => some native_binary_field
  | "ccam_direct_exit_syscall" => some ccam_direct_exit_syscall
  | "ccam_direct_division" => some ccam_direct_division
  | "native_alu64" => some native_alu64
  | "native_rel32_encode" => some native_rel32_encode
  | "ccam_copy_call_site" => some ccam_copy_call_site
  | "ccam_copy_byte_data" => some ccam_copy_byte_data
  | "ccam_register_has_type" => some ccam_register_has_type
  | "ccam_valid_target" => some ccam_valid_target
  | "ccam_valid_trap_reason" => some ccam_valid_trap_reason
  | "ccam_x64_instruction_label" => some ccam_x64_instruction_label
  | "ccam_x64_check_initialized" => some ccam_x64_check_initialized
  | "ccam_x64_find_call_site" => some ccam_x64_find_call_site
  | _ => none

def const : String → Option Expr
  | "CCAM_OP_CALL" => some const_CCAM_OP_CALL
  | "CCAM_TYPE_INT" => some const_CCAM_TYPE_INT
  | "CCAM_TYPE_BOOL" => some const_CCAM_TYPE_BOOL
  | "CCAM_I64_MAX" => some const_CCAM_I64_MAX
  | "CCAM_OP_RET" => some const_CCAM_OP_RET
  | "CCAM_OP_RET_VOID" => some const_CCAM_OP_RET_VOID
  | "CCAM_RETURN_INT" => some const_CCAM_RETURN_INT
  | "CCAM_RETURN_BOOL" => some const_CCAM_RETURN_BOOL
  | "CCAM_RETURN_VOID" => some const_CCAM_RETURN_VOID
  | "CCAM_MAX_OUTPUT_BYTES" => some const_CCAM_MAX_OUTPUT_BYTES
  | "CCAM_X64_MAX_NATIVE_INSTRUCTIONS" => some const_CCAM_X64_MAX_NATIVE_INSTRUCTIONS
  | "CCAM_X64_MAX_NATIVE_REGISTERS" => some const_CCAM_X64_MAX_NATIVE_REGISTERS
  | "CCAM_MAX_STEPS" => some const_CCAM_MAX_STEPS
  | "CCAM_MAX_CALL_DEPTH" => some const_CCAM_MAX_CALL_DEPTH
  | "CCAM_X64_MAX_NATIVE_STACK_BYTES" => some const_CCAM_X64_MAX_NATIVE_STACK_BYTES
  | "CCAM_X64_EXIT_STATUS_MESSAGE" => some const_CCAM_X64_EXIT_STATUS_MESSAGE
  | "CCAM_DIRECT_REGISTER_LIMIT" => some const_CCAM_DIRECT_REGISTER_LIMIT
  | "CCAM_DIRECT_CALL_REGISTERS" => some const_CCAM_DIRECT_CALL_REGISTERS
  | "CCAM_DIRECT_INSTRUCTION_LIMIT" => some const_CCAM_DIRECT_INSTRUCTION_LIMIT
  | "CCAM_OP_JUMP" => some const_CCAM_OP_JUMP
  | "CCAM_OP_TRAP" => some const_CCAM_OP_TRAP
  | "CCAM_DIRECT_CALL_DEPTH" => some const_CCAM_DIRECT_CALL_DEPTH
  | "CCAM_OP_CONST_I" => some const_CCAM_OP_CONST_I
  | "CCAM_OP_CONST_B" => some const_CCAM_OP_CONST_B
  | "CCAM_OP_MOVE" => some const_CCAM_OP_MOVE
  | "CCAM_OP_BRANCH" => some const_CCAM_OP_BRANCH
  | "CCAM_OP_NOT_B" => some const_CCAM_OP_NOT_B
  | "CCAM_OP_EMIT_BYTES" => some const_CCAM_OP_EMIT_BYTES
  | "CCAM_OP_ADD_I" => some const_CCAM_OP_ADD_I
  | "CCAM_OP_SUB_I" => some const_CCAM_OP_SUB_I
  | "CCAM_OP_MUL_I" => some const_CCAM_OP_MUL_I
  | "CCAM_OP_DIV_I" => some const_CCAM_OP_DIV_I
  | "CCAM_OP_REM_I" => some const_CCAM_OP_REM_I
  | "CCAM_OP_EQ_I" => some const_CCAM_OP_EQ_I
  | "CCAM_OP_LT_I" => some const_CCAM_OP_LT_I
  | "CCAM_MEM_MAX_REGIONS" => some const_CCAM_MEM_MAX_REGIONS
  | "CCAM_MEM_MAX_BYTES" => some const_CCAM_MEM_MAX_BYTES
  | "CCAM_MAX_FUNCTIONS" => some const_CCAM_MAX_FUNCTIONS
  | "CCAM_MAX_FUNCTION_NAME_BYTES" => some const_CCAM_MAX_FUNCTION_NAME_BYTES
  | "CCAM_MAX_TOTAL_FUNCTION_NAME_BYTES" => some const_CCAM_MAX_TOTAL_FUNCTION_NAME_BYTES
  | "CCAM_MAX_REGISTERS" => some const_CCAM_MAX_REGISTERS
  | "CCAM_MAX_TOTAL_REGISTERS" => some const_CCAM_MAX_TOTAL_REGISTERS
  | "CCAM_MAX_INSTRUCTIONS" => some const_CCAM_MAX_INSTRUCTIONS
  | "CCAM_MAX_CALL_ARGUMENTS" => some const_CCAM_MAX_CALL_ARGUMENTS
  | "CCAM_X64_MAX_ARGUMENTS" => some const_CCAM_X64_MAX_ARGUMENTS
  | "NATIVE_ALU_ADD" => some const_NATIVE_ALU_ADD
  | "NATIVE_ALU_SUB" => some const_NATIVE_ALU_SUB
  | "CCAM_I64_MIN" => some const_CCAM_I64_MIN
  | "NATIVE_ALU_CMP" => some const_NATIVE_ALU_CMP
  | "NATIVE_ALU_XOR" => some const_NATIVE_ALU_XOR
  | "NATIVE_REL32_IMAGE_LIMIT" => some const_NATIVE_REL32_IMAGE_LIMIT
  | _ => none

def program : Program := { func, const }

end CapstanVerification.Source.Evaluator
