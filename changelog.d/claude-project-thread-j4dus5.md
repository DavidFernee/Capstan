- The implicit-flow stack (#1109 to #1128) joined with number types read from bytes: a `ByteInt`
  counts as a labelled number, so comparing one gives a `Tainted bool`; a `Tainted int` converts to a
  `ByteInt` and neither converts to `int`. A generic function or method used on types that hold input
  returns labelled numbers and Booleans, and an `impl` method may return the labelled form of what
  its interface declares.
