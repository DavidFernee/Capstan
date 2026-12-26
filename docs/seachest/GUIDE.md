# Seachest: a programmer's guide

Seachest is Capstan's cryptographic module. Every cryptographic operation a Capstan program
performs goes through it: the `hash()` and password builtins, and the services in
[`lib/seachest/api.cap`](../../lib/seachest/api.cap). It is designed for FIPS 140-3
validation ([design](../architecture/SEACHEST-CRYPTO-MODULE.md)); this guide is for the
programmer using it. For the validation view, see the [Security Policy draft](SECURITY-POLICY.md)
and [ACVP](ACVP.md).

## In one minute

```capstan
import "lib/seachest/api.cap";

void main() {
    SeachestModule m = seachest_open();
    match (seachest_digest(m, SEACHEST_SHA256, text_bytes("abc"))) {
        case Ok(digest, approved) { println(to_text(digest.len()) + " bytes, approved " + to_text(approved)); }
        case Error(why) { println("Seachest refused: " + why); }
    }
}
```

- **Open one module handle** in `main` and pass it to whatever needs cryptography.
- **Every service returns an enum** with an `Error` variant. Capstan makes you handle every
  variant, so an ignored failure is a compile error, not a silent bug.
- **Every `Ok` carries `approved`**, the approved-service indicator (below).
- **Keys are opaque.** You can hold a key, pass it to services and zeroise it, but you can
  never read its bytes.

Seachest works with bytes as `List<Tainted int>` (each element 0..255). A byte of a message, a
key or a ciphertext is input or a secret, so it stays labelled all the way through: a decision
made on it is labelled too, and only a verification's own answer is not. A list of the program's
own numbers is labelled as it is built. The examples use this helper:

```capstan
List<Tainted int> text_bytes(string s) {
    List<Tainted int> out = new List<Tainted int>();
    for (int i = 0; i < s.len(); i += 1) { out.push(s.at(i)); }
    return out;
}
```

## Which algorithm to use

The defaults are the hybrids, which stay secure as long as either half does: one classical
algorithm and one post-quantum algorithm.

| You want to | Use | Notes |
| --- | --- | --- |
| Hash data | `seachest_digest` with `SEACHEST_SHA256`, `_SHA384`, `_SHA512`, `_SHA3_256` or `_SHA3_512` | Or the `hash()` builtin, which records its scheme. Not for passwords. |
| Store a password | the `hash_password()`, `verify_password()` and `needs_rehash()` builtins | PBKDF2-HMAC-SHA-256, 600,000 iterations, fresh 16-byte salt. The record names its scheme, so it can be upgraded. |
| Authenticate a message | `seachest_cmac_key_generate` (or `_import`), `seachest_cmac`, `seachest_cmac_verify` | AES-256-CMAC with 128-bit tags. Verification is constant-time. Use this. |
| Authenticate a message under an AEAD key | `seachest_gmac`, `seachest_gmac_verify` | AES-GMAC: GCM with no plaintext. The result is the module's IV and the tag (28 bytes); each GMAC counts with the key's seals, and is approved on the same terms. |
| Authenticate a message (withdrawn) | `seachest_mac_key_generate` (or `_import`), `seachest_mac`, `seachest_mac_verify` | HMAC-SHA-256/384/512. Withdrawn on 8 December 2026 (CRYPTOGRAPHIC-ADMISSIBILITY §1.2), and removed once its users have moved to CMAC. |
| Encrypt | `seachest_aead_key_generate`, `seachest_aead_seal`, `seachest_aead_open` | AES-256-GCM. Seachest chooses the IV; you cannot. |
| Sign | `seachest_signing_key_generate(m, SEACHEST_SIG_HYBRID)`, `seachest_sign`, `seachest_verify` | Hybrid ECDSA P-384 + ML-DSA-87 by default. |
| Check someone else's RSA signature | `seachest_rsa_verify(m, SEACHEST_RSA_PKCS1_SHA256, n, e, msg, sig)` (or `_SHA384`, `_SHA512`, `SEACHEST_RSA_PSS_SHA256`…) | Verification only, for signatures made elsewhere, such as RS256 and PS256 ID tokens. Moduli of 2048 to 4096 bits; approved at 2048, 3072 and 4096. At SECRET and above, require at least 3072 bits yourself (ISM-1765). Removed at the end of 2030. |
| Agree a key | `seachest_kem_key_generate(m, SEACHEST_KEM_HYBRID)`, `seachest_kem_encapsulate`, `seachest_kem_decapsulate` | Hybrid ECDH P-384 + ML-KEM-1024 by default. You get a derived key, never a raw shared secret. |
| Encrypt to a public key | `seachest_kem_encapsulate_aead`, `seachest_aead_seal`; the receiver `seachest_kem_decapsulate_aead`, `seachest_aead_open` | Key agreement straight into AES-256-GCM. The key stays in the module, and sealing under it is approved. |
| Store keys at rest | `seachest_wrap_key_generate` (or `_import`), `seachest_aead_key_wrap`, `seachest_aead_key_unwrap`; `seachest_wrap_key_wrap`, `seachest_wrap_key_unwrap` for a key hierarchy | AES-256 KW (SP 800-38F). A wrapped key is 48 bytes and comes back only as an opaque key. |
| Derive keys | `seachest_kdf` | The SP 800-56C one-step KDF with SHA-384: a shared secret and your context (`fixed_info`) give a key of 16–1024 bytes. Use this. |
| Derive keys (withdrawn) | `seachest_hkdf` | HKDF with SHA-256/384/512. Withdrawn on 8 December 2026 (CRYPTOGRAPHIC-ADMISSIBILITY §1.2), and removed once its users have moved to `seachest_kdf`. |
| Derive a key from a password | `seachest_pbkdf2` | SHA-256 or SHA-512, at least 1,000 iterations. For storing passwords, use the builtins instead. |
| Random bytes | `seachest_random` | From the module's CTR_DRBG (AES-256), up to 65,536 bytes a call. |

P-256 (`SEACHEST_ECDSA_P256`, `SEACHEST_ECDH_P256`) is there for interoperability at 128-bit
strength. The standalone P-384, ML-DSA-87 and ML-KEM-1024 kinds are available when a peer
needs one algorithm only.

## The module handle and its states

`seachest_open()` returns a handle. Opening it:

1. checks that the process is not already in the error state;
2. runs the **integrity test** in the native build: the code and constant data of the
   module are hashed and compared with the SHA-256 digest the compiler sealed into the
   executable when it was built (in a C build there is no seal, and the status says so);
3. seeds the DRBG from the entropy source, after the SP 800-90B start-up health tests.

Each algorithm's **known-answer self-test** runs the first time that algorithm is used, and
the result is remembered. `seachest_self_test(m)` reruns all of them, and the integrity test.

`seachest_status(m)` reports:

| Field | Meaning |
| --- | --- |
| `name`, `version` | `Seachest`, `0.3.0` |
| `operational` | false once the module is in the error state or zeroised |
| `approved_mode` | true for a handle from `seachest_open()` in a build whose integrity test verified |
| `integrity` | `verified`, `not applicable: ...` (C build), or `failed` |
| `random_available` | whether the DRBG is seeded |
| `reason` | why the module is not operational, if it is not |

### The error state

If any self-test, pairwise-consistency test, entropy health test or the integrity test
fails, **the whole process** enters the error state. From then on every service, on every
handle, returns `Error`, and the `hash()` and password builtins stop the program. Nothing
resets the error state: only a new process does. This is deliberate; FIPS 140-3 requires
that a module that has failed a self-test gives no cryptographic output.

What to do: report the reason (`seachest_status(m).reason`) and exit. Don't retry in a
loop.

### Zeroisation

- `seachest_mac_key_zeroise(k)`, `seachest_aead_key_zeroise(k)`,
  `seachest_signing_key_zeroise(k)` and `seachest_kem_key_zeroise(k)` wipe one key.
  Afterwards the key is refused.
- `seachest_secret_zeroise(s)` wipes one secret handle (see "Key schedules" below).
- `seachest_zeroise(m)` wipes the DRBG state and every secret handle the module made, and
  puts the handle out of service. Keys made by that handle are refused from then on.

### The approved-service indicator

Every `Ok` result carries `approved: bool`. It is true when the result came from an
approved algorithm, in an approved handle, in a build whose integrity test verified. In
practice:

- **native build, `seachest_open()`:** approved;
- **C build:** never approved. A C build could never be the validated module, because there
  is no sealed image to check;
- **`seachest_open_known_answer_test(entropy, nonce)`:** never approved, and for tests only. That
  handle seeds its DRBG from caller bytes so tests are reproducible, and it reports itself as a
  test handle. Only Seachest's pinned tests, built with `--seachest-tests` by the test toolchain,
  may open it (CWE-489): an ordinary program cannot, so no program's keys come from entropy it
  chose;
- **parameters outside those validated:** not approved, though the service still answers.
  The one-step KDF and HKDF are approved with 28 to 8,192 bytes of shared secret and at
  most 256 bytes of output. PBKDF2 is approved with an 8–128-byte password, a 16–512-byte salt, at most
  512 bytes of output, and at most 600,000 iterations for an output of up to 32 bytes or
  37,500 for a longer one (the ranges registered for algorithm testing:
  [ACVP.md](ACVP.md));
- **sealing under an imported AEAD key:** not approved (below);
- **a zeroised handle, or any handle once the process is in the error state:** its status
  reports neither approved mode nor random bytes available.

The hash and password builtins (`hash()`, `hash_verify()`, `hash_password()`,
`verify_password()`, `needs_rehash()`) return plain values, so they have no `approved` field.
Their indicator is `seachest_builtins_approved()`, from `lib/seachest/api.cap`, called after
the builtin: true in a native build once the integrity test has verified, the module is not in
the error state, and no builtin has served a request outside the module's CAVP registration
(for example a password shorter than 8 bytes). It is false before any builtin has run the
integrity test, and always false in a C build. Once false for being outside the registration,
it stays false for the rest of the process.

If your program must use only approved services, check `approved` (or, after a builtin,
`seachest_builtins_approved()`) and treat `false` as an error. `approved = true` means an approved algorithm in an approved handle of a build whose
integrity test verified. It does not mean validated cryptography: Seachest has not been
validated (see the Security Policy draft, §13).

### Keys belong to the handle that made them

Each handle has a random identity, and every key records the handle that made or imported
it. A key used with another handle is refused ("the key belongs to another module
handle"). This stops, for example, an approved key from being driven through a test
handle whose DRBG the caller seeded.

## Examples

### Encrypting

```capstan
void encrypt_example(SeachestModule m) {
    match (seachest_aead_key_generate(m)) {
        case Ok(key, _approved) {
            match (seachest_aead_seal(m, key, text_bytes("header"), text_bytes("secret message"))) {
                case Ok(sealed, _a_seal) {
                    // sealed = 12-byte IV || ciphertext || 16-byte tag. Store or send all of it.
                    match (seachest_aead_open(m, key, text_bytes("header"), sealed)) {
                        case Ok(plain, _a) { println("round trip: " + to_text(plain.len()) + " bytes"); }
                        case Error(why) { println("open failed: " + why); }
                    }
                }
                case Error(why) { println("seal failed: " + why); }
            }
            seachest_aead_key_zeroise(key);
        }
        case Error(why) { println("no key: " + why); }
    }
}
```

`seachest_aead_open` returns `Error` and no plaintext if anything was changed: the
ciphertext, the tag, the IV or the associated data.

A key may seal at most 2^32 messages (random 96-bit IVs, SP 800-38D §8.3), and the module
can count only the seals it sees:

- **A key from `seachest_aead_key_generate` or `seachest_kem_encapsulate_aead`:** the module
  counts every seal, refuses the 2^32+1th, and reports each seal approved.
- **A key from `seachest_kem_decapsulate_aead`:** it opens, and never seals. The sender holds
  the same key and counts its seals; only one side's count can be complete.
- **A key from `seachest_aead_key_import`:** it may already have sealed, in this process
  under another import or in another process, where the module could not count. Its seals
  work but report `approved = false`; opening under it is approved. If you seal under an
  imported key, keeping it within 2^32 seals in all is your responsibility.

### Signing and verifying

```capstan
void sign_example(SeachestModule m) {
    match (seachest_signing_key_generate(m, SEACHEST_SIG_HYBRID)) {
        case Ok(key, _approved) {
            List<Tainted int> public_key = seachest_signing_public_key(key);
            List<Tainted int> context = text_bytes("invoice v1");
            match (seachest_sign(m, key, text_bytes("pay 10"), context)) {
                case Ok(sig, _a) {
                    match (seachest_verify(m, SEACHEST_SIG_HYBRID, public_key, text_bytes("pay 10"), context, sig)) {
                        case Ok(valid, _b) { println("valid: " + to_text(valid)); }
                        case Error(why) { println("verify refused: " + why); }
                    }
                }
                case Error(why) { println("sign failed: " + why); }
            }
        }
        case Error(why) { println("no key: " + why); }
    }
}
```

- The **context** (0–255 bytes) binds a signature to its purpose: a signature made with
  one context does not verify with another. ECDSA alone takes no context; pass an empty list.
- `seachest_verify` returns `Ok(false)` for anything that does not verify, including a
  public key or signature of the wrong length. It returns `Error` for an unknown kind or
  when the module cannot serve, and also for invalid inputs: messages over 64 MiB, contexts
  over 255 bytes, a nonempty ECDSA context, or lists containing values outside the byte range.
- The hybrid signature is the ECDSA signature followed by the ML-DSA signature. Both sign
  `"Seachest hybrid signature v2: ECDSA P-384 + ML-DSA-87" || SHA-384(public key) ||
  len(context) || context || message`, so neither half can be lifted into another context
  or onto another key.

### Agreeing a key

```capstan
void kem_example(SeachestModule m) {
    match (seachest_kem_key_generate(m, SEACHEST_KEM_HYBRID)) {
        case Ok(recipient, _approved) {
            List<Tainted int> public_key = seachest_kem_public_key(recipient);
            // The sender: a ciphertext for the recipient, and a 32-byte key.
            match (seachest_kem_encapsulate(m, SEACHEST_KEM_HYBRID, public_key, text_bytes("session"), 32)) {
                case Ok(ciphertext, sender_key, _a) {
                    // The recipient derives the same key from the ciphertext.
                    match (seachest_kem_decapsulate(m, recipient, ciphertext, text_bytes("session"), 32)) {
                        case Ok(recipient_key, _b) {
                            // Equal to sender_key. Use it, then let it go out of scope.
                            println("agreed " + to_text(recipient_key.len()) + " bytes; sender has " + to_text(sender_key.len()));
                        }
                        case Error(why) { println("decapsulate failed: " + why); }
                    }
                }
                case Error(why) { println("encapsulate failed: " + why); }
            }
        }
        case Error(why) { println("no key: " + why); }
    }
}
```

The derived key comes from the SP 800-56C one-step KDF with SHA-384 over the shared
secret(s): ECDH's and ML-KEM's together for the hybrid. The fixed info is the service's
own label and the kind, the length, the recipient's public key, the ciphertext and your
`info`, so keys for different purposes or lengths are unrelated. ECDH here is
ephemeral-static: the sender's fresh key against the recipient's static key, with the
recipient's public key fully validated.

### Encrypting to a public key

To send someone a message, agree a key straight into AES-256-GCM rather than taking it as
bytes and importing it. The key never leaves the module, so its seals can be counted and
are approved. A key imported from `seachest_kem_encapsulate`'s bytes works too, but its
seals are not approved.

```capstan
void kem_seal_example(SeachestModule m) {
    match (seachest_kem_key_generate(m, SEACHEST_KEM_HYBRID)) {
        case Ok(recipient, _approved) {
            List<Tainted int> public_key = seachest_kem_public_key(recipient);
            // The sender: a ciphertext for the recipient, and a key that seals.
            match (seachest_kem_encapsulate_aead(m, SEACHEST_KEM_HYBRID, public_key, text_bytes("mail v1"))) {
                case Ok(ciphertext, sender_key, _a) {
                    match (seachest_aead_seal(m, sender_key, text_bytes("to: Ann"), text_bytes("secret message"))) {
                        case Ok(sealed, _s) {
                            // The recipient: the same key, for opening only.
                            match (seachest_kem_decapsulate_aead(m, recipient, ciphertext, text_bytes("mail v1"))) {
                                case Ok(recipient_key, _b) {
                                    match (seachest_aead_open(m, recipient_key, text_bytes("to: Ann"), sealed)) {
                                        case Ok(text, _o) { println("opened " + to_text(text.len()) + " bytes"); }
                                        case Error(why) { println("open failed: " + why); }
                                    }
                                }
                                case Error(why) { println("decapsulate failed: " + why); }
                            }
                        }
                        case Error(why) { println("seal failed: " + why); }
                    }
                }
                case Error(why) { println("encapsulate failed: " + why); }
            }
        }
        case Error(why) { println("no key: " + why); }
    }
}
```

The recipient's key cannot seal. To reply, the recipient encapsulates to the sender's own
public key. The AES key is derived like `seachest_kem_encapsulate`'s, under its own label,
so no service gives it out as bytes.

### Keeping keys at rest

A key-wrapping key (KEK) turns the module's keys into 48-byte blobs that can be stored in
a file or database, and turns the blobs back into opaque keys. Destroying the KEK
(`seachest_wrap_key_zeroise`, or deleting the hardware key it came from) makes every blob
wrapped under it unreadable at once.

```capstan
void wrap_example(SeachestModule m) {
    match (seachest_wrap_key_generate(m)) {
        case Ok(kek, _approved) {
            match (seachest_aead_key_generate(m)) {
                case Ok(key, _a) {
                    match (seachest_aead_key_wrap(m, kek, key)) {
                        case Ok(blob, _w) {
                            // Store blob. Later, perhaps in another process:
                            match (seachest_aead_key_unwrap(m, kek, blob)) {
                                case Ok(_back, _u) { println("wrapped key: " + to_text(blob.len()) + " bytes, unwrapped"); }
                                case Error(why) { println("unwrap failed: " + why); }
                            }
                        }
                        case Error(why) { println("wrap failed: " + why); }
                    }
                }
                case Error(why) { println("no key: " + why); }
            }
            seachest_wrap_key_zeroise(kek);
        }
        case Error(why) { println("no key-wrapping key: " + why); }
    }
}
```

- **Integrity.** Unwrapping checks the blob in constant time and fails closed: a blob that
  was changed, cut short, wrapped under another KEK or holding another type of key gives
  `Error` and no key.
- **Typed blobs.** The wrapped payload starts with an 8-byte header naming the key's type,
  authenticated with it, so an AES-256-GCM key cannot come back as a KEK, and a key that
  could only open (from `seachest_kem_decapsulate_aead`) stays open-only.
- **Hierarchies.** `seachest_wrap_key_wrap` wraps one KEK under another, for example a
  database KEK under a device KEK, or the device KEK under a recovery KEK.
- **Approval.** An unwrapped AES-256-GCM key counts as imported: it opens with approval,
  but its seals are not approved, because the module cannot count seals made before the
  key was wrapped.
- **Who can read the blobs.** Whoever holds the KEK's bytes can unwrap the blobs outside
  the module. Keys stay opaque only under a KEK the module generated, or one that never
  leaves protected hardware.
- **Deterministic.** Wrapping the same key under the same KEK gives the same blob, so
  equal blobs reveal equal keys.

### Authenticating a message

```capstan
void mac_example(SeachestModule m) {
    match (seachest_mac_key_generate(m, SEACHEST_SHA256)) {
        case Ok(key, _approved) {
            match (seachest_mac(m, key, text_bytes("amount=10"))) {
                case Ok(tag, _a) {
                    match (seachest_mac_verify(m, key, text_bytes("amount=10"), tag)) {
                        case Ok(valid, _b) { println("tag valid: " + to_text(valid)); }
                        case Error(why) { println("verify refused: " + why); }
                    }
                }
                case Error(why) { println("mac failed: " + why); }
            }
        }
        case Error(why) { println("no key: " + why); }
    }
}
```

Imported MAC keys must be 14–1024 bytes (at least 112 bits).
`seachest_mac_key_import_truncated` gives shorter tags, of at least 16 bytes.

### Passwords

```capstan
// main reads the password, with secret_env("APP_PASSWORD", 256), and hands it on: secret_env
// is callable only in main or a test, so no other code reads the environment.
void password_example(Secret pw) {
    string record = hash_password(pw);
    println("stored: " + to_text(record.len()) + " characters");
    if (verify_password(pw, record) && needs_rehash(record)) {
        // A record made under an older scheme: hash it again with the current one.
        println("upgrade the record");
    }
}
```

A record looks like `cap1$pbkdf2-sha256$600000$<salt>$<key>`. `verify_password` accepts
records of any scheme still in the table, and `needs_rehash` tells you when to upgrade.
Never use `hash()` for passwords: it is fast and unsalted, and the compiler rejects it when
it can see a password flowing in.

### Key schedules: secrets that stay in the module

A protocol that derives keys from keys, such as a ratchet (`lib/aldis/`), holds every
intermediate key as a `SeachestSecret` handle. No service gives a secret's bytes back, and a
secret cannot be compared, ordered, printed or used as a map key: the compiler refuses all of
them. Each secret has a usage, fixed when it is made, and each service takes only its own:

| Usage | Made by | Used by |
| --- | --- | --- |
| `Shared` | `seachest_kem_encapsulate_secret`, `seachest_kem_decapsulate_secret`, `seachest_key_agree_secret` | input of `seachest_hkdf_secrets` |
| `Root` | `seachest_hkdf_secrets` | input or salt of `seachest_hkdf_secrets` |
| `Chain` | `seachest_hkdf_secrets`, `seachest_hmac_secret` | key of `seachest_hmac_secret` |
| `Header` | `seachest_hkdf_secrets` | `seachest_aead_key_from_secret` (an AES-256-GCM key) |
| `Message` | `seachest_hkdf_secrets`, `seachest_hmac_secret` | `seachest_aead_key_derive` (one AES-256-GCM key) |
| `Media` | `seachest_hkdf_secrets` | `seachest_frame_sender`, `seachest_frame_receiver` |

So the same bytes never key two primitives (an HMAC chain and GCM, say). A derivation names
the usage and length of each output (`SeachestPart`), so one HKDF call can give a root key, a
chain key and a header key at once.

Each output's usage, length and position are bound into its own derivation, so two requests
that differ in any of them never give the same bytes, and no output is a prefix of another:

- `seachest_hkdf_secrets` runs HKDF-Extract once, then one HKDF-Expand per part `i` (from 0)
  with info `info || "Seachest secret v1" || code || L || i`;
- `seachest_hmac_secret` computes HMAC over `msg || "Seachest secret v1" || code || L || 0`;
- `seachest_aead_key_derive` uses HKDF with info `info || "Seachest secret v1" || 6 || 32 || 0`;

where `"Seachest secret v1"` is those 18 ASCII bytes, `code` is one byte (1 Root, 2 Chain,
3 Header, 4 Message, 6 an AES-256-GCM key, 7 Media), `L` is the output length as two bytes,
big-endian, and the index is one byte. The suffix has a fixed length (22 bytes), so it reads
unambiguously from the end. A protocol that specifies its own HKDF or HMAC inputs therefore
gets different bytes from these services than from a plain HKDF or HMAC: its specification
must say so (Aldis's does). Every secret is 32 or 48 bytes, a `Header` secret exactly
32; an HMAC step's output is the hash's full length (SHA-256 or SHA-384), and an HKDF output
at most 255 times it. Nothing is truncated or padded: a wrong length is refused. 

Secrets belong to a **session**, opened with `seachest_session_open(m)`. Open one for each
conversation or connection and give it to every service that makes a secret; a secret is
refused in any other session. A session holds at most 8,192 live secrets, and a session that
is full refuses the next one by name and changes nothing else, so a peer that makes one
conversation use many secrets cannot take what is set aside for another. A module handle has at most 1,024
sessions open and holds at most 65,536 secrets: 32 set aside for each of those sessions, opened or not
yet, and 32,768 that the sessions share. So a session can always be opened and can always make its first
32 secrets, and only those are sure. Limit how many sessions a stranger can open.

Keep what a conversation cannot do without under 32. `seachest_session_reserve(session, n)` sets room for
n more aside between steps, so that no other session takes it, and `seachest_session_reserve(session, 0)`
gives it back as the step begins. `seachest_session_has_room(session, n)` says whether n more would fit,
for a caller that can give some up (as Aldis does with the keys of late messages), and
`seachest_session_live(session)` how many a session holds.
Zeroise the secrets you no longer need, and call `seachest_session_close(session)` when the
conversation ends: it wipes every secret the session still holds.

Every AES-256-GCM key a module handle makes from a secret counts its seals on one count for
the whole handle, against the 2^32 limit for random IVs. Derivation is deterministic, so the
same key bytes can be reached again (the secret again, a copy, the same HKDF inputs, the same
KEM ciphertext, the same HMAC step); one count for all of them means no route restarts any
key's count. The trade-off: every key made from a secret under one module handle shares
2^32 seals in all, not 2^32 each. After that, sealing under any key made from a secret on
that handle fails closed, and a program needs a new module handle (and new keys) to go on.
That is a limit on availability, not on safety: no key is used beyond the limit for random
IVs by this module handle. A peer holding the same secret (the other end of a ratchet)
seals under its own count, which this handle cannot see; that is why seals under keys made
from secrets are not approved, like seals under an imported AEAD key ("The approved-service
indicator" above).
Such a key cannot be wrapped. A known-answer test handle serves none of these services outside
Seachest's own tests (`--seachest-tests`): its DRBG is seeded from the caller's bytes, so
every key would be a constant of the program.

`info`, salts and HMAC messages are public (`List<Tainted int>`). A secret is refused in any
other session, on any other module handle, after `seachest_secret_zeroise`, after its session is closed, and after its module is zeroised;
`seachest_secret_copy` gives an independent second handle. There is no way to import bytes
as a secret in a program: `seachest_secret_import_for_test` exists for Seachest's own
known-answer tests and is refused without `--seachest-tests` (CWE-489), so a hard-coded key
can never become a secret (CWE-321).

**Key agreement between two long-lived key pairs.** Use the KEM services to send to a public key.
A protocol whose key schedule needs one key pair in several agreements, as Aldis's does, calls
`seachest_key_agree_secret(session, own, peer_public, info, length)`, with an ECDH P-384 key the
module holds. The other side gets the same `Shared` secret from its own key. The one-step KDF with
SHA-384 takes the shared point with fixed information `"Seachest key agreement v1" || 12 || L ||
the two public keys, the lesser first in byte order || info`. The peer's key is validated in full,
and `own`'s own public key is refused. The result is never approved: the module's validated scheme
makes its ephemeral key itself and uses it once.

### Media frames for calls

A call sends many small packets, and some are lost or late. `seachest_frame_sender(m, base)` and
`seachest_frame_receiver(m, base)` take the same `Media` secret, one for each direction of a call.
`seachest_frame_seal(m, sender, metadata, media)` gives the next frame, and
`seachest_frame_open(m, receiver, metadata, frame)` opens it. `metadata` is authenticated and not
sent. The format is SFrame (RFC 9605) with cipher suite 5, AES_256_GCM_SHA512_128.

- **No nonce is the caller's.** The module numbers the frames and draws a random 62-bit key id for
  each sender. SFrame binds the key id into the key, so a second sender from the same secret has a
  key of its own.
- **Each frame opens once.** The receiver refuses a repeated frame, one more than 1,024 behind the
  newest, one from another sender, and any header not in its shortest form. A refusal changes
  nothing.
- A receiver remembers frames for as long as it exists. Make one for each secret; a second one
  would accept the same frames again.
- Zeroise both when the call ends (`seachest_frame_sender_zeroise`,
  `seachest_frame_receiver_zeroise`). They are separate from the secret they were made from.

Frames are never approved, like everything sealed under a key made from a secret.

## What you cannot do, by design

- **Read a key's bytes.** Keys are `opaque`. To move a key between processes, agree a new
  one with a KEM, or wrap it under a key-wrapping key both can use.
- **Choose a GCM IV.** Reused IVs break GCM, so Seachest makes them.
- **Get a raw ECDH or ML-KEM shared secret.** It goes through the KDF first.
- **Read, compare or print a `SeachestSecret`**, or make one from bytes outside Seachest's
  tests.
- **Call Seachest's internals.** Only `lib/seachest/api.cap` is public. Its own helpers are
  `private`, and the other files' functions are refused outside `lib/seachest/` (CWE-284).
- **Draw OS randomness yourself.** `os_random_bytes` is reserved for Seachest; use
  `seachest_random`.
- **Recover from the error state** without a new process.

## Limits

| Input | Limit |
| --- | --- |
| Digest input, signed message | 64 MiB |
| AEAD plaintext and associated data | 64 MiB each; 2^32 seals per key (counted for generated keys) |
| CMAC key | 32 bytes; tag 16 bytes; message up to 64 MiB |
| GMAC | 28 bytes (IV and tag); message up to 64 MiB |
| MAC key (HMAC, withdrawn) | 14–1024 bytes; tag at least 16 bytes |
| One-step KDF secret and fixed info | up to 64 KiB each; output 16–1024 bytes |
| HKDF input, salt, info (withdrawn) | up to 64 KiB each; output 16–1024 bytes |
| KEM `info` | up to 1024 bytes; derived key 16–1024 bytes |
| `SeachestSecret` | 32 or 48 bytes (`Header` exactly 32); 1–8 inputs and 1–8 outputs per HKDF call, info up to 1024 bytes; 8,192 live per session, 65,536 per handle, 32 of them set aside for each open session |
| Media frame | up to 16 MiB, metadata up to 1,024 bytes; 2^32 frames per sender |
| Signature context | up to 255 bytes |
| RSA public key | modulus 2048–4096 bits, odd; exponent odd, 2^16 < e < 2^256; signature exactly as long as the modulus |
| Random bytes | up to 65,536 per call |
| Key-wrapping key; wrapped key | 32 bytes; 48 bytes |
| PBKDF2 | at least 1,000 iterations; salt 16–1024 bytes; password up to 256 bytes |

Over a limit, the service returns `Error` with the reason. It doesn't truncate.

**Memory.** Each module handle, and each call to `hash_password()`, builds its own 64 MiB working set for its noise source (the CPU-jitter source walks memory larger than the cache). While the set is filled, peak use is about twice that: opening the module measured 125 MiB peak resident memory in the native build and 131 MiB in a C build (one Linux machine; [ENTROPY.md](ENTROPY.md)). A program run with `CAPSTAN_MAX_HEAP` below 128M cannot open the module in the native build (112M fails, 128M succeeds; a C build needs about 112M). The default limit, three quarters of physical memory, is enough on any machine with 256 MiB or more. A server that calls `hash_password()` concurrently pays the 64 MiB for each call in flight, so serialise those calls or size the heap for them. `seachest_zeroise()` releases a handle's working set; prefer one long-lived handle to many.

## The C build and the native build

Both compile Seachest from the same source, and the results agree (the test suite checks
this). Only the **native** build is the module intended for validation: it carries the sealed
digest the integrity test checks. A C build works, but its status reports integrity "not
applicable" and every result carries `approved = false`.
