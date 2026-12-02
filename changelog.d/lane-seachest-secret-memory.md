- The C runtime keeps no stale copy of a program's data: a growing list clears its old storage at
  once, and the collector clears every block it frees (not only secret blocks), as the native
  runtime already did. Copies of keys held in Seachest's lists no longer linger in freed memory.
