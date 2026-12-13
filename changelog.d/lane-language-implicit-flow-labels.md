- Labelled scalars `Tainted int` and `Tainted bool` (IMPLICIT-FLOW-V0.1 R2, decision 9 of 13
  December 2026): an unlabelled scalar converts to a labelled one and never back; operators keep
  the label; comparing `Tainted` text with anything but fixed text gives `Tainted bool`; `char_str`
  of a labelled integer is `Tainted`. Stage 0 accepts and erases the label. First step of the
  implicit-flow stack; the label sources (`at`, `len`, validators) follow with the decoder boundary.
