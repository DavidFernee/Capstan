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
