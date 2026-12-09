- HOL kernel: `k_find`, which follows the links between identity records the kernel has compared
  and found equal, now links every record it passes straight to the representative (path
  compression). Before, comparing a constant with successive copies of its definition walked a
  chain that grew by one with each copy, so n comparisons took about n*n/2 steps; specialising a
  quantified theorem at every bit of a SHA-256 compression did that. The representative returned
  is the same record as before and no record changes class, so the kernel accepts and refuses
  exactly what it did. A kernel test builds a chain of 300 copies and checks both.
