- CCAM v0.2-M review follow-ups: a vector checks the bytes `bytes_from_byte` produces (read back
  and compared, at the boundaries 0 and 255). The profile and the validator's question list now
  record Q-L6 and Q-L7 as decided (decisions 9 I3 and I8, 11 and 19 of 13 December: integers drawn
  from input carry a label, a labelled number turned into text is tainted, and CCAM mirrors the
  implicit-flow rule in the same release as the source), and describe today's behaviour
  (unlabelled integers, `int_to_bytes` trusted, implicit flow accepted) as a known open gap closed
  with the implicit-flow stack; the vector asserting that `int_to_bytes` of a tainted byte is
  trusted will then be reversed. No change to the validator's behaviour.
