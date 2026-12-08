- Seachest: AES-256-CMAC (SP 800-38B; `seachest_cmac_key_generate`/`_import`, `seachest_cmac`,
  `seachest_cmac_verify`, `seachest_cmac_key_zeroise`) and AES-GMAC (`seachest_gmac`,
  `seachest_gmac_verify`, under an AEAD key, counted and approved like sealing), Capstan's MACs
  under the strict ASD list (CRYPTOGRAPHIC-ADMISSIBILITY §1.2). New CMAC self-test, CMAC-AES and
  ACVP-AES-GMAC registrations, NIST and local vector sets, a MAC test and policy manifest entries.
  HMAC stays as the withdrawn `seachest_mac_*` services until their users move.
