- Schooner: add the networking RFC (`docs/schooner/RFC-schooner-networking.md`), turning NS1–NS8 and
  DS1–DS11 into one stack design: enrolment and key schedule, authenticate-before-parse framing,
  layer-by-layer profiles, gateways for hosts outside Schooner, names, time and updates over
  authenticated channels, the egress policy and the security response, with open points for David.
- Schooner: record networking decisions NW-D1 to NW-D3: port 80 closed entirely (egress on 443 only),
  IPv6 only, and six connections per site as the starting limit.
- Schooner: networking RFC records for consideration tag-checking edge gateways, optional moving
  addresses, a signed load signal and load-triggered rotation, with David's preference for isolating
  attacking hosts.
- Schooner: AC-D14, prevention first: every NIST CSF 2.0 Protect outcome and preventive control is to
  be switched on by design (work package AC-4).
