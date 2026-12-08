- Standard library: Chronometer moves from `lib/chronometer/chronometer.cap` to
  `lib/std/chronometer.cap`, unchanged, and is loaded with `import std "chronometer";`. Its tests and
  scenario now import it that way, on both backends, so they are the first users of the std root.
