- Seachest's constants (its name, its version string, which also goes into the DRBG's
  personalisation input, and its status strings) now lie in the module's sealed data range in a
  native build, so changing one fails the integrity test (third audit, L-1). Their initialisers
  run in a separate routine emitted inside Seachest's block, before the program's constants.
