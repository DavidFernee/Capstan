- Added `tests/helm/fresh.py`, a fresh, independent adversarial test of Schooner's isolation written
  without reading the existing `tests/helm/isolation.py`: 24 raw x86-64 and 15 raw aarch64 machine-code
  attackers and 9 Capstan-source attackers (the request, capability and scheduler surface) run beside an
  honest worker; a controller holding the motion gate's permission tries every joint-limit violation; and
  two co-operating programs probe for a scheduling timing channel. All attackers are contained on both
  emulated boards, the gate holds, and no usable scheduling timing channel is found.
