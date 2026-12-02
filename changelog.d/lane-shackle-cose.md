- Shackle SH2 (`lib/shackle/cose.cap`, `authdata.cap`, `clientdata.cap`): strict parsers for COSE
  ES256 and ES384 keys, U2F points, minimal-DER ECDSA signatures, authenticator data,
  `clientDataJSON` and base64url, tested against independent references with 7,900 fixed, random
  and mutated inputs. It reads CBOR only through SH1's checked accessors.
