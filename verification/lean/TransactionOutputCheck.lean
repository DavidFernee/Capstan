import CapstanVerification.TransactionReturn

open CapstanVerification CapstanVerification.TransactionOutput

-- Generate a Capstan regression test beside ccam_core.cap. The evaluator
-- receives only the reply bytes. Check before and after RET_VOID.
def main : IO Unit := do
  IO.println r#"import "ccam_core.cap";

bool check_reply(int n, int extra, int mask, int fuel, int budget, string trap, int steps, int size, int expected) {
    List<int> types = new List<int>();
    List<CCAMInstruction> code = new List<CCAMInstruction>();
    int bits = mask;
    for (int i = 0; i < n; i += 1) {
        CCAMInstruction inst = ccam_instruction(CCAM_OP_EMIT_BYTES);
        inst.byte_data.push(bits % 2);
        bits = bits / 2;
        code.push(inst);
    }
    code.push(ccam_instruction(CCAM_OP_RET_VOID));
    CCAMMachineCreateResult created = ccam_machine_create_validated_with_output_budget(
        types, code, fuel, CCAM_RETURN_VOID, budget);
    if (!(created.ok)) { return false; }
    CCAMMachineState state = created.state;
    for (int i = 0; i < n + extra; i += 1) { ccam_machine_step(state); }
    if (!(!state.halt_has_value && state.trap_code == trap && state.steps == steps)) { return false; }
    if (!(state.halted == (extra == 1 || trap != "") && state.output_bytes.len() == size)) { return false; }
    int value = 0;
    for (int i = 0; i < size; i += 1) {
        if (!(state.output_bytes[i] == 0 || state.output_bytes[i] == 1)) { return false; }
        value = value * 2 + state.output_bytes[i];
    }
    return value == expected;
}
"#
  for n in [:5] do
    for mask in [:2^n] do
      IO.println <| s!"test \"reply length {n} mask {mask}\" " ++ "{"
      let rs : List TransactionObservations.Request := (List.range n).map fun i =>
        (if mask / 2^i % 2 == 1 then .write else .commit, 0)
      for fuel in [:6] do
        for budget in [:6] do
          let result := (batch (fun _ => true) ⟨.open,0,0⟩
            ⟨emptyByteTrace budget,0,fuel⟩ rs).2
          for extra in [:2] do
            let outcome := if extra == 0 then result else TransactionReturn.finish result
            let (trap, st) := match outcome with
              | .advanced t => ("", t)
              | .trapped .instructionLimit t => ("step_limit_exceeded", t)
              | .trapped .outputLimit t => ("output_limit", t)
            let value := st.trace.bytes.foldl (fun x b => 2*x + b.toNat) 0
            IO.println s!"    assert(check_reply({n}, {extra}, {mask}, {fuel}, {budget}, \"{trap}\", {st.steps}, {st.trace.bytes.length}, {value}));"
      IO.println "}"
