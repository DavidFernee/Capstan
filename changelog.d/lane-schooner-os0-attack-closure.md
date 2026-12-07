- Schooner: add the attack-class closure RFC (`docs/schooner/RFC-schooner-attack-class-closure.md`),
  which maps every class of successful attack on operating systems, from the CVE record and
  2024–2026 research, to the Schooner mechanism that closes, contains or narrows it, with new proof
  obligations and the order of the Schooner RFC suite; and the OS0 study (`tools/os0/`,
  `docs/schooner/OS0-ATTACK-STUDY.md`), which classifies every operating-system entry in CISA's
  Known Exploited Vulnerabilities catalogue and every operating-system CVE published since 2025.
- Schooner: record David's decisions of 7 December 2026 (AC-D1 to AC-D7): no symbolic links or
  junctions, no string-executing system interface, allow-list boot with hardware version counters,
  mandatory flushing on domain switch, ECC in certified hardware, independent relabelling before
  publishing OS0 figures, and software before hardware.
- Schooner: the attack-class closure RFC gains section 7a on denial of service: how the 30 exploited
  attacks worked, mechanisms DS1 to DS5 (including a no-run-time-trap proof obligation, CO-NOTRAP),
  and the residue that no operating system can close.
- Schooner: record David's decision that Schooner accepts authenticated connections only (DS2):
  every peer is enrolled beforehand, so an unknown sender's packet is dropped after one table lookup.
- Schooner: botnet defence in the attack-class closure RFC (DS6 to DS9): the enrolled-endpoint
  allow-list pushed upstream, moving keyed addresses, private links, and egress limits.
- Schooner: public-internet egress limited to ports 80 and 443, with per-destination rate caps and
  isolation on burst behaviour (DS10, AC-D10).
- Schooner: a hijacked endpoint can do nothing a person could not (DS11, AC-D11, CO-EGRESS): all
  outgoing web traffic comes from the system HTTP and TLS client, as complete, well-formed requests
  within human-scale limits, ruling out Slowloris, HTTP/2 rapid reset and similar techniques.
- Schooner: AI agents may run on Schooner as ordinary applications under the egress limits (AC-D12).
- Schooner: every exploited operating-system case reviewed individually (RFC §3a): 21 of 33
  undisclosed cases resolved from the CVE List and published analyses; denial of service split into
  crash or hang (closed by proof), exhaustion (closed by construction) and unstated; 599 of 601
  exploited attacks with a known weakness now fall in closed classes. Adds AC-D13: every new
  vulnerability is reviewed individually.
