- Schooner: add the memory and resource accounting RFC (`docs/schooner/RFC-schooner-resources.md`):
  linear hierarchical budgets for every resource kind, clients paying for service work (including
  donated memory for per-client state), no overcommit and no out-of-memory killer, complete
  reclamation, no swap at first, and proof obligations CO-RES, CO-DON and CO-RECL.
- Schooner: record approval of MR-D1 to MR-D5 and add MR-D6: every program has a fixed memory
  budget set in advance, computed by the compiler where possible and otherwise declared and tested.
