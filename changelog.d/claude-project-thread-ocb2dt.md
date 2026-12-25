- Helm: the processor schedule as tested Capstan code (`kernel/helm/sched.cap`, KC-D4): a fixed frame of
  domain slots, budgets inside each domain, and admission only of threads certain to meet their deadlines.
- Helm: kernel objects, capabilities, messages and revocation as tested Capstan code
  (`kernel/helm/objects.cap`, KC-1), without address spaces, mappings or faults.
- Schooner: a system starts only from a checked plan (`kernel/helm/plan.cap`). A plan has no field that
  weakens security, and one that gives a program more than its role allows is refused.
- Schooner for robots: a design draft (`docs/schooner/RFC-schooner-robot.md`), the motion gate that
  guards the motors and lowers a balancing robot when it stops (`kernel/robot/motion_gate.cap`), and an
  image that runs it all in kernel mode in QEMU on a simulated clock and arm. There is still no user
  mode, timer or isolation.
- HOL: `lib/hol/authority.cap` and `lib/hol/authority_kernel.cap` prove that a Schooner system started
  within its programs' roles stays within them, so only the motion gate can ever reach the motors. The
  proof is about the kernel's operations as `tools/hol_kernel_ops.py` reads them from
  `kernel/helm/objects.cap`; tests check that reading against the running kernel.
- Schooner: before a system runs, `starts_safely` checks what came up against the kernel's own records.
  `lib/hol/plan_start.cap` proves, for every plan, that it is either refused or starts within its roles
  and stays there, and that a robot starts with its safety parts connected.
- Helm: page tables that give each program its own memory (`kernel/helm/space.cap`,
  `kernel/helm/system_space.cap`), with DEP and ASLR that nothing can turn off, and the motors' registers
  only for the program that holds them. They are tested on QEMU's processor; Schooner does not load them yet.
