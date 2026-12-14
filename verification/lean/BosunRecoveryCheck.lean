import CapstanVerification.BosunRecovery
open CapstanVerification.BosunRecovery

def code : Phase → Nat
  | .fresh => 0
  | .active => 1
  | .preparing => 2
  | .decided => 3
  | .durable | .acknowledged => 4
  | .aborting => 5
  | .aborted => 6

def literal (s : State) : String :=
  let p := s.phase
  "new BLTxnState{ " ++ s!"phase: {code p}, remaining_operations: {s.remaining}, " ++
    s!"commit_record_durable: {visible p}, writes_visible: {visible p}, " ++
    s!"acknowledged: {p == .acknowledged}" ++ " }"

def main : IO Unit := do
  IO.println r#"import "bosuns_locker_protocol.cap";

bool same_snapshot(BLTxnState a, BLTxnState b) {
    return a.phase == b.phase && a.remaining_operations == b.remaining_operations &&
           a.commit_record_durable == b.commit_record_durable &&
           a.writes_visible == b.writes_visible && a.acknowledged == b.acknowledged;
}
"#
  let phases : List Phase := [.fresh,.active,.preparing,.decided,.durable,.acknowledged,.aborting,.aborted]
  for p in phases do
    for n in [0,1,17] do
      for e in [Event.persist,.acknowledge,.recover false,.recover true] do
        let s : State := ⟨p,n⟩
        let (ok, after) := step s e
        IO.println <| s!"test \"Bosun Lean {repr p} {n} {repr e}\" " ++ "{"
        IO.println s!"    BLTxnState prior = {literal s};"
        match e with
        | .recover found =>
          IO.println s!"    BLRecoveryResult result = bl_recover(prior, {found});"
          IO.println s!"    assert(result.valid == {ok});"
        | _ =>
          let action := if e == .persist then 6 else 7
          IO.println s!"    BLTxnTransition result = bl_txn_step(prior, {action});"
          IO.println s!"    assert(result.accepted == {ok});"
        IO.println s!"    assert(same_snapshot(result.state, {literal after}));"
        IO.println s!"    assert(same_snapshot(prior, {literal s}));"
        IO.println "}"
  for commit in [0,1,2,17,9223372036854775807] do
    for durable in [0,1,2,17,9223372036854775807] do
      if durable ≤ commit || commit == 0 then
        let limit := max commit durable
        let ok := found commit durable
        IO.println <| s!"test \"Bosun log {commit} durable {durable}\" " ++ "{"
        IO.println <| "    BLStorageState log = new BLStorageState{ " ++
          s!"next_lsn: {limit}, durable_lsn: {durable}, page_lsn: 0, page_persisted: false, " ++
          s!"commit_lsn: {commit}, acknowledged: false" ++ " };"
        IO.println "    assert(bl_storage_invariant(log));"
        IO.println "    bool present = bl_storage_commit_survives_crash(log);"
        IO.println s!"    assert(present == {ok});"
        IO.println "    BLStorageTransition ack = bl_storage_step(log, BL_STORAGE_ACK_COMMIT, 0);"
        IO.println s!"    assert(ack.accepted == {ok} && ack.state.acknowledged == {ok});"
        IO.println s!"    BLRecoveryResult rec = bl_recover({literal ⟨.decided,0⟩}, present);"
        IO.println "    assert(rec.valid);"
        IO.println "    BLTxnTransition reply = bl_txn_step(rec.state, 7);"
        IO.println s!"    assert(reply.accepted == {ok} && reply.state.acknowledged == {ok});"
        IO.println "}"
