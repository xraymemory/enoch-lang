# Cryptographic library and validation scope

**This is experimental code.** The native routines have Enoch contracts, example-based checks and interoperability results. They have no independent security audit or proof of side-channel resistance, secure erasure or full conformance for every input. Use an independently reviewed implementation and an appropriate key-management system for real secrets.

## Native interfaces

`Ђ "std/platform/crypto"` exposes the following functions. Keys, digests, signatures and messages are byte strings. The hex helpers in [digestwords.en](../std/platform/digestwords.en) and [byteshex.en](../std/py/byteshex.en) are for interchange and testing.

| Function | Result |
| --- | --- |
| `sha224`, `sha256`, `sha384`, `sha512`, `sha512_224`, `sha512_256` | SHA-2 bytes in standard order. [Secure Hash Standard](https://csrc.nist.gov/pubs/fips/180-4/upd1/final) |
| `hmac256(key,data)`, `hmac512(key,data)` | Full-length SHA-256 and SHA-512 [HMAC](https://www.rfc-editor.org/rfc/rfc2104.html). |
| `secureEqual(a,b)` | Returns true exactly for equal lengths and equal bytes at every index. [The implementation](../std/platform/hmac.en) checks every byte when the lengths match. Its proof concerns the result of the comparison. |
| `signingPublic(seed)` | The public key derived from a 32-byte Ed25519 seed, as an `Outcome`. |
| `sign(seed,data)` | A 64-byte PureEd25519 signature, as an `Outcome`. Empty messages are supported. |
| `verifySignature(publicKey,data,signature)` | Boolean verification, with canonical scalar, encoded equation and public-key subgroup checks. [RFC 8032](https://www.rfc-editor.org/rfc/rfc8032.html) |
| `seal(key,plaintext,context)` | A fresh 12-byte nonce, ciphertext of the same length as the plaintext and 16-byte [AES-GCM](https://csrc.nist.gov/pubs/sp/800/38/d/final) tag. The key is 16, 24 or 32 bytes. |
| `unseal(key,envelope,context)` | Checks the tag before returning any plaintext. The associated data must match. On failure, the data field is empty. |

The lower-level [AES](../std/platform/aes.en) operation implements the encryption direction required by GCM. The format uses a 96-bit IV and full-length tag. `sealWithNonce` is available for protocols that already manage unique IVs. Never reuse a nonce under one key. Random IVs also require a per-key invocation budget across instances. For this construction, [SP 800-38D sections 8.2 and 8.3](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38d.pdf) bound that total by 2³². The library does not track a global counter, rotate keys or prevent replay. The 32 MiB envelope bound leaves at most 33,554,404 plaintext bytes. Associated data and Ed25519 messages are separately limited to 32 MiB.

The [field arithmetic](../std/platform/edfield.en) uses the 16-limb representation and constants published in [TweetNaCl](https://raw.githubusercontent.com/dchest/tweetnacl-js/master/nacl.js). The [point](../std/platform/edpoints.en), [scalar](../std/platform/edscalar.en) and [signature](../std/platform/signature.en) code implements PureEd25519. Context and prehash modes are outside this API. Source contracts include carry identities, sizes, bounds and failure behavior. They leave mathematical and implementation assumptions for the complete protocol.

## Post-quantum encryption

`Ђ "std/platform/pq"` encrypts a message to a public key in a way that is designed to resist quantum computers. It combines ML-KEM-768 from [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) with AES-256-GCM.

```enoch
Ђ "std/platform/pq"
►() § ●==0||●==1{
 mine←pqSecret()
 △ ¬mine.ok{→ 1}
 public←pqPublic(mine.data)
 △ ¬public.ok{→ 1}
 box←pqSeal(public.data,"meet at dawn","letter 1")
 △ ¬box.ok{→ 1}
 note←pqOpen(mine.data,box.data,"letter 1")
 △ ¬note.ok{→ 1}
 ★note.data
 0
}
```

| Function | Result |
| --- | --- |
| `pqSecret()` | A new 64-byte secret key. Keep it private. |
| `pqPublic(secret)` | Its 1,184-byte public key |
| `pqSeal(public,text,context)` | An envelope 1,116 bytes longer than the text |
| `pqOpen(secret,envelope,context)` | The text, or a failure if anything was changed or the context differs |

An envelope does not say who sent it. Sign it with `sign`, or agree on a shared key, if that matters. Ed25519 signatures are not post-quantum. The envelope format is Enoch's own.

`std/platform/mlkem` has ML-KEM-768 itself: `kemKeys`, `kemWrap` and `kemUnwrap`, with deterministic `kemKeysFrom` and `kemWrapFrom` for testing. `std/platform/sha3` has `sha3_256`, `sha3_512`, `shake128` and `shake256` from [FIPS 202](https://csrc.nist.gov/pubs/fips/202/final).

The contracts prove sizes, coefficient ranges and failure behavior. They do not prove that the code computes ML-KEM. That rests on tests: key generation, encapsulation, decapsulation and the rejection of a damaged ciphertext matched [kyber-py](https://github.com/GiacomoPope/kyber-py) on 400 random inputs, and the OpenSSL-backed [cryptography](https://cryptography.io) package matched the first three on 60. [mlkem-vectors.en](../tests/mlkem-vectors.en) prints the values to compare for any seeds. The code uses division and branches on secret values, so it is **not constant time**. Someone who can measure many decryptions under one key precisely may learn about that key. Secrets are not wiped from memory.

## Independent checks

```sh
bin/enoch test std/platform/crypto.en
bin/enoch run tests/digests.en
bin/enoch run tests/platform-aes.en
bin/enoch run tests/platform-gcm.en
bin/enoch run tests/platform-pq.en
bin/enoch run tests/platform-ed25519.en
make test-provider OPENSSL=/absolute/path/to/openssl
```

The tests use [FIPS 197](https://csrc.nist.gov/pubs/fips/197/final), [NIST GCM examples](https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Standards-and-Guidelines/documents/examples/AES_GCM.pdf), [RFC 4231](https://www.rfc-editor.org/rfc/rfc4231.html) and [the RFC 8032 test vectors](https://www.rfc-editor.org/rfc/rfc8032.html#section-7.1). The optional [provider comparison](../tests/signature-provider.en) checks public keys, signatures, cross-verification and refusal on changed data for seven synthetic messages.

The separate [OpenSSL test adapter](../std/platform/signatureprovider.en) uses [RFC 8410](https://www.rfc-editor.org/rfc/rfc8410.html) encodings and [pkeyutl](https://docs.openssl.org/3.6/man1/openssl-pkeyutl/). It sends the key over the runtime's unlinked input file and creates private temporary message and signature files. An interruption can leave named message or signature files behind. Use public test data. The tested OpenSSL CLI rejected a zero-length input in one-shot mode, so the empty-message test runs against the RFC vector directly in Enoch.
