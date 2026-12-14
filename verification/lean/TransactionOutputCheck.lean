import CapstanVerification.TransactionOutput

open CapstanVerification CapstanVerification.TransactionOutput

-- Generate a Capstan regression test beside ccam_core.cap. The evaluator
-- receives only the reply bytes. Stop before RET_VOID, which costs extra fuel.
def main : IO Unit := do
  IO.println r#"import "ccam_core.cap";

void check_reply(int n, int mask, int fuel, int budget, string trap, int steps, int size, int expected) {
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
    assert(created.ok);
    CCAMMachineState state = created.state;
    for (int i = 0; i < n; i += 1) { ccam_machine_step(state); }
    assert(state.trap_code == trap && state.steps == steps);
    assert(state.halted == (trap != "") && state.output_bytes.len() == size);
    int value = 0;
    for (int i = 0; i < size; i += 1) {
        assert(state.output_bytes[i] == 0 || state.output_bytes[i] == 1);
        value = value * 2 + state.output_bytes[i];
    }
    assert(value == expected);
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
          let (trap, st) := match result with
            | .advanced t => ("", t)
            | .trapped .instructionLimit t => ("step_limit_exceeded", t)
            | .trapped .outputLimit t => ("output_limit", t)
          let value := st.trace.bytes.foldl (fun x b => 2*x + b.toNat) 0
          IO.println s!"    check_reply({n}, {mask}, {fuel}, {budget}, \"{trap}\", {st.steps}, {st.trace.bytes.length}, {value});"
      IO.println "}"
