- T1: `declassify(t, "reason")`, the standard library's audited way to turn untrusted bytes into
  trusted text. It's accepted only in files loaded through the std root, with a literal reason,
  and is `error[CWE-20]` anywhere else (a library file named directly included). Unlike `trust()`
  it reports nothing, so release builds accept it. The C and native backends, stage 0 and the
  language server agree (`tests/stdroot/`).
