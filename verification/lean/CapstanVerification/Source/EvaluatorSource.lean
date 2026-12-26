-- verification/ccam_core.cap is git blob a929d58bc48e3917c454b7a24af685b5c94e2db8
-- verification/ccam_calls.cap is git blob a3a80966b0176e5a248653aca0167e25fdd08d7f
import CapstanVerification.Source.Lang

/-! Written by `source_export.cap` from the CCAM evaluator's Capstan source. Do not edit:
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

def const_CCAM_OP_CALL : Expr := (.int 17)

def const_CCAM_TYPE_INT : Expr := (.int 1)

def const_CCAM_TYPE_BOOL : Expr := (.int 2)

def const_CCAM_I64_MAX : Expr := (.int 9223372036854775807)

def const_CCAM_OP_RET : Expr := (.int 13)

def const_CCAM_OP_RET_VOID : Expr := (.int 14)

def const_CCAM_RETURN_INT : Expr := (.int 1)

def const_CCAM_RETURN_BOOL : Expr := (.int 2)

def const_CCAM_RETURN_VOID : Expr := (.int 3)

def const_CCAM_OP_EMIT_BYTES : Expr := (.int 18)

def const_CCAM_OP_MOVE : Expr := (.int 16)

def const_CCAM_OP_CONST_I : Expr := (.int 1)

def const_CCAM_OP_CONST_B : Expr := (.int 2)

def const_CCAM_OP_ADD_I : Expr := (.int 3)

def const_CCAM_OP_SUB_I : Expr := (.int 4)

def const_CCAM_OP_MUL_I : Expr := (.int 5)

def const_CCAM_OP_DIV_I : Expr := (.int 6)

def const_CCAM_OP_REM_I : Expr := (.int 7)

def const_CCAM_OP_EQ_I : Expr := (.int 8)

def const_CCAM_OP_LT_I : Expr := (.int 9)

def const_CCAM_OP_NOT_B : Expr := (.int 10)

def const_CCAM_OP_JUMP : Expr := (.int 11)

def const_CCAM_OP_BRANCH : Expr := (.int 12)

def const_CCAM_OP_TRAP : Expr := (.int 15)

def const_CCAM_MEM_MAX_REGIONS : Expr := (.int 8)

def const_CCAM_MEM_MAX_BYTES : Expr := (.int 4096)

def const_CCAM_I64_MIN : Expr := (.bin .sub (.neg (.int 9223372036854775807)) (.int 1))

def func : String → Option Func
  | "ccam_call_machine_step" => some ccam_call_machine_step
  | "ccam_call_machine_trap" => some ccam_call_machine_trap
  | "ccam_register_error" => some ccam_register_error
  | "ccam_register_read_int" => some ccam_register_read_int
  | "ccam_register_read_bool" => some ccam_register_read_bool
  | "ccam_registers_create" => some ccam_registers_create
  | "ccam_register_write_int" => some ccam_register_write_int
  | "ccam_register_write_bool" => some ccam_register_write_bool
  | "ccam_mem_unwind_frame" => some ccam_mem_unwind_frame
  | "ccam_machine_step" => some ccam_machine_step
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
  | "CCAM_OP_EMIT_BYTES" => some const_CCAM_OP_EMIT_BYTES
  | "CCAM_OP_MOVE" => some const_CCAM_OP_MOVE
  | "CCAM_OP_CONST_I" => some const_CCAM_OP_CONST_I
  | "CCAM_OP_CONST_B" => some const_CCAM_OP_CONST_B
  | "CCAM_OP_ADD_I" => some const_CCAM_OP_ADD_I
  | "CCAM_OP_SUB_I" => some const_CCAM_OP_SUB_I
  | "CCAM_OP_MUL_I" => some const_CCAM_OP_MUL_I
  | "CCAM_OP_DIV_I" => some const_CCAM_OP_DIV_I
  | "CCAM_OP_REM_I" => some const_CCAM_OP_REM_I
  | "CCAM_OP_EQ_I" => some const_CCAM_OP_EQ_I
  | "CCAM_OP_LT_I" => some const_CCAM_OP_LT_I
  | "CCAM_OP_NOT_B" => some const_CCAM_OP_NOT_B
  | "CCAM_OP_JUMP" => some const_CCAM_OP_JUMP
  | "CCAM_OP_BRANCH" => some const_CCAM_OP_BRANCH
  | "CCAM_OP_TRAP" => some const_CCAM_OP_TRAP
  | "CCAM_MEM_MAX_REGIONS" => some const_CCAM_MEM_MAX_REGIONS
  | "CCAM_MEM_MAX_BYTES" => some const_CCAM_MEM_MAX_BYTES
  | "CCAM_I64_MIN" => some const_CCAM_I64_MIN
  | _ => none

def program : Program := { func, const }

end CapstanVerification.Source.Evaluator
