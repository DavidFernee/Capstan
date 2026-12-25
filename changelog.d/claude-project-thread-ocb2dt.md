- Helm: the processor schedule as tested Capstan code (`kernel/helm/sched.cap`, KC-D4): a fixed frame of
  domain slots, budgets inside each domain, and admission only of threads certain to meet their deadlines.
- Schooner for robots: a design draft (`docs/schooner/RFC-schooner-robot.md`), the motion gate that
  guards the motors (`kernel/robot/motion_gate.cap`), and an image that runs both in kernel mode in QEMU
  on a simulated clock and arm. There is still no user mode, timer or isolation.
