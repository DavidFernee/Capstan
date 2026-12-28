- Shackle now checks signatures: sign-ins with P-256 and P-384 security keys and passkeys, and packed
  self-attestations, are verified by Seachest instead of always being refused. Tested against the
  W3C's published WebAuthn Level 3 examples. Statements signed by a certificate are still refused.
- Schooner: added a draft RFC for signing in with a phone, on televisions and on devices with no
  screen (`docs/schooner/RFC-schooner-phone-signin.md`), recording David's decision of 27 December
  2026 to build Schooner's own phone app as an extra that no machine depends on.
- Schooner: added the exchange between a machine and an enrolled phone (`lib/schooner/phone.cap`), both
  ends, tested in software against replayed, redirected, altered and forged messages. A new phone is
  added only after the person compares six digits on both screens. Its sign-in,
  one-use and phone-adding properties are proved in Lean for a model of it, not for the code. There is
  no app or radio yet. Recorded David's decisions that Schooner has no PIN anywhere, and that a
  television with nobody signed in plays broadcast channels only.
- Schooner: a phone can approve opening one untrusted site: it shows the site's whole name and signs for that site
  alone (`lib/schooner/phone.cap`). The rules of the approver, the one program that may say yes
  to the desktop's requests, are in `lib/schooner/approver.cap`. Both are tested in software. The phone's part is proved
  in Lean for a model. The approver runs as a program on the emulated ARM board (`kernel/approver.cap`), with
  simulated phones and no picture yet. What it will show, with the QR code for the phone, is in
  `lib/schooner/approver_screen.cap` and `lib/schooner/scan_code.cap`.
- Schooner: added a draft RFC for a silent call for help when somebody is forced to open a machine
  (`docs/schooner/RFC-schooner-duress.md`). It is a design only, and may change with usability.
