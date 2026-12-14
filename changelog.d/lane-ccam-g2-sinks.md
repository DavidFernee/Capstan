- CCAM v0.2-M amendment 1, G2-6 part a (approved, decision 2 of 14 December 2026): sink types
  (`CSource`, `CChunk`, `Url`, `RelPath`, `PathName`, `NetAddress`, `Arg`) are records marked
  `sink`, opaque, with only immutable fields, one descriptor per kind, and declared only by a
  reserved module, so only that module's pinned code (G2-4c) builds or reads one; a program
  cannot declare its own. The canonical fragment includes the `sink` field. Vectors with the
  production table and with a pinned `lib/sink_vector`. The effects that take them come with
  G2-2.
  After review: a sink record is deeply immutable, not only its own fields.
