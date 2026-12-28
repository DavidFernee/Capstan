# Aldis theorem register

Status, 7 December 2026: 67 theorems. 48 have machine-checked proofs: the 15 symbolic theorems and
all 33 computational theorems; 5 more have their symbolic part proved
and await the proof on the code; 14 have not been started (12 code theorems, and P5.11 and P5.12).
P5.11, P5.12 and P6.9 were added after the December research review.

Computational statuses: **Proved** means the theorem is stated about the protocol's own key
schedule or data format (P4's five compromise scenarios, the ratchet chain, the file and archive
formats) or is a general cryptographic result (the hybrid combiners, hybrid signatures).
**Proved, step model** means the theorem is proved for the generic cryptographic step the
protocol performs (for example "a KEM to a fresh key, then KDF with the old state"); that the
protocol performs exactly that step is a modelling claim, argued in the drafts, not proved. P4 is also proved against an active attacker over many sessions; for the rest,
`aldisMulti: many_sessions` lifts a one-session bound to any number of independent sessions.
The limits are listed in [hol4/README.md](hol4/README.md).

Methods: **Symbolic** is proved in a symbolic (Dolev-Yao) model; **Computational** needs a
game-based reduction to the security of the primitives; **Code** is proved on the Capstan
implementation; **Symbolic + code** needs both. HOL4 theorem names are `theory: theorem` in
[hol4/](hol4/), whose README lists what the models assume.

| ID | Property | Statement | Method | Status | HOL4 theorem |
| --- | --- | --- | --- | --- | --- |
| P1.1 | No identifier required | Registration completes with nothing but key material and a proof of work | Code | Not started | |
| P1.2 | Account ownership | No entry for an account reaches the log without its identity key's signature | Symbolic | Proved | aldisDevices: P1_2_account_ownership |
| P1.3 | Contact only by invitation | Without the owner's own invitation, no sequence of messages makes anybody a contact or has a first message read | Code | In progress | Capstan HOL kernel, not HOL4: `lib/hol/aldis_contact.cap`, uninvited_run_shut (the state machine) |
| P1.4 | One invitation, one person | An invitation that was used, withdrawn or has ended lets nobody in | Code | In progress | Capstan HOL kernel: closed_run (the state machine) |
| P2.1 | Consent | No device is added unless the user confirmed matching check phrases on the primary device | Symbolic + code | In progress | aldisDevices: P2_1_consent |
| P2.2 | No outside entry | The linking state is reachable only from the settings action, never from a scanned code, link or message | Code | Not started | |
| P2.3 | No man in the middle | If the phrases match, the two devices share the link key and the server learned nothing it can use | Computational | Proved | aldisIntegrity: P2_3_no_mitm |
| P2.4 | Activation delay | No message or history reaches a new device before its activation time, and a cancel before then removes it | Symbolic + code | In progress | aldisDevices: P2_4_activation_delay |
| P2.5 | Server cannot add devices | Contacts encrypt only to devices in a list signed by the identity key and present in key transparency | Symbolic | Proved | aldisDevices: P2_5_server_cannot_add_devices |
| P2.6 | Removal | After a removal list is published, no contact who has seen it encrypts to the removed device | Symbolic | Proved | aldisDevices: P2_6_removal |
| P2.7 | Identity key stays home | The identity signing key never leaves the primary device | Code | Not started | |
| P3.1 | Append-only | No accepted tree head removes or changes an earlier entry | Symbolic | Proved | aldisLog: P3_1_append_only |
| P3.2 | No split views | If one auditor is honest, two users cannot both accept heads that disagree | Symbolic | Proved | aldisLog: P3_2_no_split_views (assumes an honest auditor in both quorums) |
| P3.3 | Owner detection | Any key or device added to an account without its primary device is reported to the owner at the next check | Symbolic | Proved | aldisLog: P3_3_owner_detection |
| P3.4 | Proof before use | No app encrypts to a key that lacks a valid inclusion proof in a countersigned head | Code | Not started | |
| P3.5 | Label privacy | The log reveals no account name to someone who does not already know it | Computational | Proved, step model | aldisShare: P3_5_label_privacy |
| P3.6 | Verification warnings | A changed key always clears its verified mark and warns those who verified it | Code | Not started | |
| P4.1 | Session-key secrecy | The session key is secret unless the adversary holds the private keys a matching compromise pattern requires | Computational | Proved | aldisP4: P4_dh1, P4_dh2, P4_dh3, P4_kem; active, many sessions: aldisActive: P4_active_pq, aldisODH: P4_active_classical |
| P4.2 | Harvest now, decrypt later | A passive adversary who later breaks every elliptic-curve key learns nothing of the session key unless Bob's KEM prekey secret leaks | Computational | Proved | aldisP4: P4_kem |
| P4.3 | Bob authenticated to Alice | Only the holder of Bob's prekey secrets can compute the session key, classically and post-quantum | Computational | Proved | aldisP4: P4_dh3, P4_kem; active: aldisActive: P4_active_pq |
| P4.4 | Transcript agreement | If Bob accepts, he and Alice agree on every key, the ciphertext and the key ids in the transcript | Symbolic | Proved | aldisHandshake: P4_4_transcript_agreement |
| P4.5 | No re-encapsulation or key confusion | A ciphertext or key cannot be moved between sessions or roles without changing the session key | Symbolic | Proved | aldisHandshake: P4_5_binding |
| P4.6 | Forward secrecy | After one-time and ephemeral secrets are erased, later compromise of identity keys does not reveal the session key | Computational | Proved | aldisP4: P4_dh4, P4_dh3; active: aldisODH: P4_active_classical |
| P4.7 | Replay rejection | An initial message is accepted at most once | Symbolic | Proved | aldisHandshake: P4_7_replay_rejection |
| P4.8 | Fail closed | No run of the protocol completes without an ML-KEM contribution to the session key | Symbolic | Proved | aldisHandshake: P4_8_fail_closed_alice, P4_8_fail_closed_bob |
| P5.1 | Message secrecy | Each message is secret unless the adversary holds the state that encrypted or decrypted it | Computational | Proved, step model | aldisUse: P5_1_message_secrecy |
| P5.2 | Integrity and authenticity | A message is accepted only if the peer sent it in this session, unchanged | Symbolic | Proved | aldisRatchet: P5_2_integrity (one receiving chain) |
| P5.3 | Forward secrecy | Compromise of today's state reveals no earlier message whose key was erased | Computational | Proved | aldisChain: chain_forward_secrecy (aldisSteps: P5_3_forward_secrecy) |
| P5.4 | Classical post-compromise security | After a full compromise, secrecy returns once each side completes an elliptic-curve step the adversary did not actively observe | Computational | Proved, step model | aldisSteps: P5_4_classical_pcs |
| P5.5 | Post-quantum post-compromise security | The same holds against a quantum adversary after one complete KEM epoch | Computational | Proved, step model | aldisSteps: P5_5_pq_pcs |
| P5.6 | Post-quantum authentication of Alice | From Bob's first reply on, only the holder of Alice's identity KEM secret can follow the session | Computational | Proved, step model | aldisSteps: P5_6_pq_auth_alice |
| P5.7 | Nonce uniqueness | No AES-GCM key and nonce pair is ever used twice | Code | Not started | |
| P5.8 | No state change on failure | Rejected messages leave the state exactly as it was | Symbolic + code | In progress | aldisRatchet: P5_8_no_state_change_on_failure |
| P5.9 | Bounded state | Stored keys never exceed the stated limits | Code | Not started | |
| P5.10 | Replay rejection | Each message is accepted at most once | Symbolic | Proved | aldisRatchet: P5_10_replay_rejection (one receiving chain) |
| P5.11 | No default keys | No message key is ever derived from an unset or default chain key; derivation fails closed | Symbolic + code | Not started | |
| P5.12 | Session binding | A message is accepted only by the session whose transcript it was encrypted under | Symbolic | Not started | |
| P6.1 | Group secrecy | Only current members can read messages sent in an epoch, classically and post-quantum | Computational | Proved, step model | aldisSteps: P6_1_group_secrecy |
| P6.2 | Membership agreement | All members who accept an epoch agree on exactly who is in it | Symbolic | Proved | aldisGroups: P6_2_membership_agreement |
| P6.3 | Sender authentication | A message is accepted only if the named member sent it in that epoch | Computational | Proved, step model | aldisSig: hybrid_signature_unforgeable |
| P6.4 | No server additions | No one becomes a member without a commit signed by an authorised member | Symbolic | Proved | aldisGroups: P6_4_no_server_additions |
| P6.5 | Removal | A removed member learns nothing sent from the next epoch on | Computational | Proved, step model | aldisSteps: P6_5_removal |
| P6.6 | Post-compromise security | After a compromised member refreshes their keys, the group is secure again | Computational | Proved, step model | aldisSteps: P6_6_group_pcs |
| P6.7 | Forward secrecy | Erased epoch secrets protect earlier messages after a later compromise | Computational | Proved | aldisSteps: P6_7_group_forward_secrecy |
| P6.8 | Label enforcement | No member's app accepts a commit that breaks the group's label rules | Code | Not started | |
| P6.9 | Cross-group healing | After a device refreshes its keys, every group it belongs to is secure again | Computational | Proved, step model | aldisSteps: P6_9_cross_group_healing |
| P7.1 | Sender anonymity | Given relayed connections, the server cannot link a sealed message to its sender's account | Computational | Proved, step model | aldisShare: P7_1_sender_anonymity |
| P7.2 | Size hiding | Messages of different lengths within one size bucket are indistinguishable to the server | Computational | Proved, step model | aldisUse: P7_2_size_hiding |
| P8.1 | Consent before sound | No audio or video leaves a device before its user accepts the call | Symbolic + code | In progress | aldisCalls: P8_1_consent_before_sound |
| P8.2 | Nothing parsed before acceptance | No media connection exists, and no media packet is processed, before acceptance | Code | Not started | |
| P8.3 | Totality | Every call state has a defined response to every message; unexpected messages change nothing | Code | Not started | |
| P8.4 | Call binding | A message for one call can never affect another | Symbolic + code | In progress | aldisCalls: P8_4_call_binding |
| P8.5 | Call-key secrecy | Relays and the server learn nothing about the call key, classically or post-quantum | Computational | Proved | aldisCCA: P8_5_call_key_secrecy_cca |
| P8.6 | Forward secrecy per call | After a call ends and its keys are erased, compromise of either phone reveals nothing of it | Computational | Proved, step model | aldisSteps: P8_6_call_forward_secrecy |
| P8.7 | Group rekeying | A member who leaves cannot decrypt media sent after the next epoch | Computational | Proved, step model | aldisSteps: P8_7_call_rekeying |
| P8.8 | Camera consent | Video is sent only after the user turned the camera on in that call | Code | Not started | |
| P9.1 | File integrity | A file is accepted only whole, unaltered and in order | Computational | Proved | aldisIntegrity: P9_1_file_integrity |
| P9.2 | File secrecy | The storage server learns nothing but the padded size | Computational | Proved, step model | aldisUse: P9_2_file_secrecy |
| P9.3 | Hidden data stripped | No photo or video leaves the phone with location data unless the user chose to send the original | Code | Not started | |
| P10.1 | Locked seizure | Nothing is readable from a locked phone without its passcode or the security chip's cooperation | Computational | Proved, step model | aldisUse: P10_1_locked_seizure |
| P10.2 | Deletion | A deleted message is unrecoverable after the next key rotation | Computational | Proved | aldisSteps: P10_2_deletion |
| P10.3 | Emergency wipe | After the wipe destroys the wrapping key, no data Aldis held can be recovered without breaking AES-256 | Computational | Proved, step model | aldisUse: P10_3_emergency_wipe |
| P11.1 | No single recoverer | No party holding fewer than all chosen factors can restore an account | Computational | Proved (two factors) | aldisShare: P11_1_no_single_recoverer |
| P11.2 | Visible recovery | Every recovery is announced in key transparency at least the chosen waiting period before it completes | Symbolic | Proved | aldisLog: P11_2_visible_recovery |
| P12.1 | Transport neutrality | No choice of transport or disguise weakens any protocol above it | Computational | Proved, step model | aldisShare: P12_1_transport_neutrality |
| P13.1 | Archive integrity | No entry can be altered, removed or reordered without the hash chain showing it | Computational | Proved | aldisIntegrity: P13_1_archive_integrity |
| P13.2 | Release threshold | No group of custodians smaller than the chosen number can open the archive | Computational | Proved | aldisThreshold: P13_2_threshold, P13_2_release (replicated sharing; aldisSharen: P13_2_all_custodians) |
| P13.3 | Destruction | Once an entry's key is destroyed in every key store, the entry cannot be opened | Computational | Proved, step model | aldisUse: P13_3_destruction |
| C.1 | Composition | The protocols remain secure when run together, sharing keys, because every derivation uses a distinct label | Computational | Proved | aldisRF: C_1_composition |
