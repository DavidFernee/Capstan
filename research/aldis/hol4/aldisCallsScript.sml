(* ========================================================================= *)
(* Aldis P8: the callee's call state machine.                                *)
(*                                                                           *)
(* Inputs from the network and inputs from the user are different kinds of *)
(* input: the network can never produce UserAccept.  Media is sent only in  *)
(* the Active state.  The function is total: every state has a defined     *)
(* response to every input, and anything unexpected changes nothing.       *)
(* ========================================================================= *)
Theory aldisCalls
Ancestors
  list

Datatype:
  cstate = Idle | Ringing num | Connecting num | Active num | Ended
End

Datatype:
  cin = Offer num            (* network: an offer for call id c           *)
      | NetMsg num           (* network: any other signalling for call c  *)
      | MediaUp num          (* network: media path for call c is ready   *)
      | UserAccept           (* user taps Accept                          *)
      | UserDecline          (* user taps Decline                         *)
      | Timeout
      | Hangup
End

Definition step_def:
  (step Idle (Offer c) = Ringing c) /\
  (step (Ringing c) UserAccept = Connecting c) /\
  (step (Ringing c) UserDecline = Ended) /\
  (step (Ringing c) Timeout = Ended) /\
  (step (Connecting c) (MediaUp c') = if c = c' then Active c else Connecting c) /\
  (step (Connecting c) Hangup = Ended) /\
  (step (Active c) Hangup = Ended) /\
  (step st _ = st)
End

Definition sends_media_def:
  sends_media st <=> ?c. st = Active c
End

(* Run a sequence of inputs, keeping the (state, input) pairs seen. *)
Definition exec_def:
  (exec st [] = (st, [])) /\
  (exec st (i::is) =
     let (fin, log) = exec (step st i) is in (fin, (st, i) :: log))
End

Definition current_def:
  (current (Ringing c) = SOME c) /\
  (current (Connecting c) = SOME c) /\
  (current (Active c) = SOME c) /\
  (current _ = NONE)
End

Definition call_of_def:
  (call_of (Offer c) = SOME c) /\
  (call_of (NetMsg c) = SOME c) /\
  (call_of (MediaUp c) = SOME c) /\
  (call_of _ = NONE)
End

(* The only way into Connecting or Active for call c, from outside them, *)
(* is the user's tap on Accept while call c rings.                       *)
Theorem step_into:
  (step st i = Connecting c \/ step st i = Active c) ==>
  st = Connecting c \/ st = Active c \/ (st = Ringing c /\ i = UserAccept)
Proof
  Cases_on `st` >> Cases_on `i` >> rw[step_def]
QED

Theorem exec_consent:
  !is st c. (FST (exec st is) = Connecting c \/ FST (exec st is) = Active c) ==>
            st = Connecting c \/ st = Active c \/
            MEM (Ringing c, UserAccept) (SND (exec st is))
Proof
  Induct >> rw[exec_def] >> pairarg_tac >> fs[] >>
  first_x_assum (qspecl_then [`step st h`, `c`] mp_tac) >> simp[] >>
  metis_tac[step_into]
QED

(* ---- P8.1 Consent before sound ------------------------------------------ *)
(* From an idle phone, no input sequence whatever leads to media being sent *)
(* in a call unless the user tapped Accept while that call was ringing.    *)
Theorem P8_1_consent_before_sound:
  exec Idle is = (fin, log) /\ sends_media fin ==>
  ?c. fin = Active c /\ MEM (Ringing c, UserAccept) log
Proof
  rw[sends_media_def] >>
  qspecl_then [`is`, `Idle`, `c`] mp_tac exec_consent >> simp[]
QED

(* ---- P8.4 Call binding --------------------------------------------------- *)
(* A network message for any call other than the current one changes      *)
(* nothing.                                                               *)
Theorem P8_4_call_binding:
  current st = SOME c /\ call_of i = SOME c' /\ c' <> c ==> step st i = st
Proof
  Cases_on `st` >> Cases_on `i` >> rw[current_def, call_of_def, step_def]
QED

(* A network message can never itself move a ringing call forward: only   *)
(* the user's tap can.                                                     *)
Theorem network_cannot_answer:
  call_of i <> NONE ==> step (Ringing c) i = Ringing c
Proof
  Cases_on `i` >> rw[call_of_def, step_def]
QED
