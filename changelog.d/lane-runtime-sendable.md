- Concurrency A4: the checker classifies every type as Static, Copy, Move or NotSendable for sending
  between actors (fail closed: an unclassified type is NotSendable; Grant, function values, lockable
  and linear structs, and host authorities inside structs or collections are never sendable; heap
  strings are Copy and only string literals Static, per D24). `capstanc check --sendable` reports the
  class of every parameter and local; `tests/sendable/table.cap` covers every type kind. Not yet
  stable; nothing is sent until actors exist, and stage 0 performs no sendable checks.
