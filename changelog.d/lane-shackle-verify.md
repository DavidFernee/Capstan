- Shackle SH3 (`lib/shackle/verify.cap`, `json.cap`, `seachest_port.cap`): WebAuthn relying-party
  verification of registration and assertion (client data, origin, RP ID hash, UP/UV/BE/BS, sign
  count, attestation formats none, packed and fido-u2f), with every signature check failing closed
  until Seachest provides ECDSA; one negative test per step and 3,000 mutated responses. The sign
  count is checked only after the signature, as the Shackle RFC orders it (§5.3 steps 10 and 12), so
  an unsigned response cannot raise the "possibly cloned" flag; the rule itself is tested directly.
