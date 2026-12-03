- The HOL 32-bit words define rotation as FIPS 180-4 does, `(x >> n) OR (x << 32 - n)`, with a
  left shift `SHL`, so rotation is proved below 2^32 for any argument (it was exact only for
  words below 2^32 and had no bound); the tests pin the comparison, division and subtraction
  evaluators' exact statements.
