- **Capstan has a network stack of its own**, in `lib/net/`: Ethernet and IPv6 packets, UDP, TCP for the side that
  calls, DNS answers, TLS 1.3, certificates, and HTTP requests and answers. There is no IPv4, no plain HTTP, no older
  TLS, no RSA, and no setting that turns a check off.
- **Nothing sent to the machine can make those parts fail.** `tools/hol_net_check.py` writes down why each operation
  that could stop a program cannot, and the HOL kernel proves it: 1,226 statements. It is proved too that TLS keeps
  nothing for the program until the connection is marked open, and that the marks for certificates, signature and
  Finished come first. `docs/net/SECURITY-PROOF.md` says what is claimed, trusted and left out.
- **Seachest holds the keys of a TLS 1.3 connection** (`seachest_tls_start` and the steps after it), including the
  key exchange with ML-KEM-1024. A step out of its turn ends the connection. No result is called approved.
- **A client for Linux**, `lib/net/https.cap`, asks a site for a page; `examples/net/fetch.cap` shows it.
- **Schooner's programs can fetch from the sites their plan names**, and from no others: the network program
  (`kernel/network_stack.cap`) carries their requests over HTTPS, on the ARM board with a card. A browser's window for
  other sites opens one approved site for each start.
