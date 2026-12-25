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
- HOL: `lib/hol/authority.cap` proves, for a model of the kernel, that a system started within its
  programs' roles stays within them, so only the motion gate can ever reach the motors. Tests check
  the model's assumption against the kernel's code.
