- Aldis: the messenger's handshake and ratchet run on real key agreement. Seachest's new
  `seachest_key_agree_secret` does ECDH P-384 between two held key pairs, straight into a secret that
  stays in the module. Until now every Aldis handshake refused, and its tests used a stand-in.
- Aldis: calls between two people (P8, `lib/aldis/call.cap`). Each call has fresh P-384 and
  ML-KEM-1024 keys, tied to the conversation. A ringing call has no keys and cannot take media; video
  is refused until the user turns the camera on in that call. The state changes only through the
  proved call state machine.
- Seachest: media frames for calls (`seachest_frame_sender`, `seachest_frame_receiver`,
  `seachest_frame_seal`, `seachest_frame_open`) in SFrame's format (RFC 9605, AES-256-GCM with
  SHA-512). The module numbers the frames, so no caller can repeat a nonce, and each frame opens once.
- Aldis: `tests/net/aldis_phones.py` runs two phones as separate processes that meet, exchange texts
  and hold a call over TCP and UDP, through a server that tampers with what it carries.
- Aldis: the call state machine's native code comparison and its corpus check run in `tests/run.sh`.
- Aldis: each side of a conversation now replaces its own ML-KEM key after 50 messages or 24 hours.
  Before, a side whose peer opened every epoch kept one key for the whole conversation. Late-message
  keys come from at most 200 chains, and a last-resort prekey accepts at most 10,000 first messages.
- Seachest: the error state wipes every secret held in the module's sessions.
- Aldis: prekeys rotate (`aldis_prekeys_rotate`). The old signed and last-resort prekeys go on answering
  messages already on their way, with their own list of what they accepted, and every prekey is refused
  30 days after it expires (up to 180 in field mode) and then erased.
- Aldis: only people you invited can reach you (P1, `lib/aldis/invitation.cap`, `contacts.cap`). An
  invitation is for one person, works once and ends. The handshake now takes an admission that only an
  open invitation can make, so a program cannot read a stranger's first message, and a refused one gives
  no reason. The specification no longer has message requests, usernames to look up or group links. That
  nobody becomes a contact without an invitation, and that each opens once, is proved for the state
  machine down to its machine code (`docs/architecture/ALDIS-CONTACT.md`).
