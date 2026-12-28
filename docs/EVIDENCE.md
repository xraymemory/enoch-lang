# Checking an executable independently

An Enoch witness (`.ewt`) describes where instructions begin in a supplied executable. It can propose a loop's register assignments. The reader treats both as untrusted input. It runs neither the executable nor the compiler that produced it.

## Try it

```sh
make evidence-tools
mkdir -p build/check-image
bin/enochc build examples/web.en -o build/check-image/web
bin/enoch-witness examples/web.en build/check-image/web build/check-image/web.ewt
bin/enoch-audit examples/web.en build/check-image/web build/check-image/web.ewt
```

The source file and all imported modules, plugins and transformer files must be available to the reader. It needs Z3. A machine reading a Linux ARM64 executable can itself be a macOS ARM64 system. No target emulator is needed for this check.

For an unpruned cross-build, select the same options for compilation and witness production.

```sh
bin/enochc build bench/kernels/loop.en --target linux-amd64 --keep-all -o build/check-image/loop
bin/enoch-witness bench/kernels/loop.en build/check-image/loop build/check-image/loop.ewt --target linux-amd64 --keep-all
bin/enoch-audit bench/kernels/loop.en build/check-image/loop build/check-image/loop.ewt
```

The [producer](../tools/witness.en) reconstructs the image from the specified source, checks byte identity, creates the witness and verifies the serialized evidence before saving it. `--exact` selects the more precise source encoding for byte strings. The [reader](../tools/audit.en) takes the target and options from the witness. It supports regular compact and unpruned executables. Coverage-instrumented images have a different startup protocol and are outside this file format.

## How to interpret success

[Leaf proofs](LEAF-PROOFS.md) reuse the binary witness and physical packet decoder for a separate solver-free check of pure integer routines. The full audit continues to verify the entire program.

| Check | Question |
| --- | --- |
| `enoch-closed SOURCE IMAGE WITNESS` | Does this input-free [entry computation](CLOSED.md) have the declared output and exit status in the physical image? |
| `enochc attest SOURCE --image IMAGE` | Does this compiler, with these options and current sources, regenerate every byte of this image? |
| `enoch-audit SOURCE IMAGE WITNESS` | Do the source proofs, closed tests, packet checks and semantic comparison against the supplied bytes all succeed? |
| `enoch-replay REQUEST.smt2` | Does Z3 answer each supplied query with its recorded polarity? |
| `enoch-proof replay SOURCE NAME PROOF` | Does a solver-free equational proof derive the specified goal for a supported integer function? |

The reader follows [source verification](../bootstrap/evidencesource.en) through expansion, plugin checks, type and effect checks, contract verification and every closed test. It computes a fingerprint of the complete expanded syntax and repeats link projection if requested. [Packet decoding](../bootstrap/evidencewire.en) reconstructs the label table from instruction widths. [The image check](../bootstrap/evidencecheck.en) requires complete coverage of the runtime prefix, startup, private actor kernels and each function in source order. It checks the bytes in the supplied image and solves the function and shared-runtime challenges again. The reader's import graph excludes the instruction selector, optimizer, instruction encoders, executable writer and register-allocation proposal generator.

The producer and reader share the front end, semantics, [machine validation rules](BACKEND-PROOF.md), runtime models, source solver interface and hash implementation. The tool is independent of emission. It still relies on the correctness of those shared components, the initial reader binary, Z3, the target model, adequate resources and the [external request assumptions](EFFECTS.md). Witnesses carry no public-key authentication or proof of who built a binary. They do not authorize running a program in a privileged environment.

## Binary layout, version 1

Integer fields are little endian. All three input files are subject to Enoch's read limits. A witness has a 128-byte header, zero or more tables as specified below, and no trailing padding.

| Offset | Bytes | Meaning |
| ---: | ---: | --- |
| 0 | 8 | ASCII `ENOCHW01` |
| 8 | 1 | 1 for Darwin ARM64, 2 for Linux ARM64, 3 for Linux x86-64 |
| 9 | 1 | Bit 0 retains all functions. Bit 1 uses exact byte-string verification |
| 10 | 6 | Reserved zero bytes |
| 16 | 4 | Instruction count including zero-width labels |
| 20 | 4 | Text byte count |
| 24 | 4 | Read-only payload byte count |
| 28 | 4 | Loop proposal count |
| 32 | 32 | Expanded source fingerprint |
| 64 | 32 | SHA-256 of the whole executable |
| 96 | 32 | SHA-256 of bytes 0–95 followed by bytes 128 through the end |

Each instruction is 13 bytes. The first five bytes describe the operation, three operands and the proposed width. A signed eight-byte immediate follows. The actual text bytes supply the instructions being checked. The checker validates every proposed displacement, packet and target. Each loop entry starts with a four-byte declaration ID and two one-byte counts, followed by at most 14 proposed register names and 12 constants as eight-byte words. Repeated IDs are rejected. Entry and inductive back-edge equations have to establish the register correspondence.

The fingerprint includes the root ID, node count and SHA-256 of each consecutive group of up to 1,024 encoded nodes. A node records length-prefixed kind and text, its source byte offset, its child count and ordered child IDs. Offsets matter. Source edits that change them can require fresh evidence.

## Rejection tests

`make test-evidence` exercises [source and image substitutions](../tests/evidence.en) on all three targets. The test repairs checksums after changing selected fields. A subtraction compiled with its own valid specification is rejected when paired with the original addition contract. A different instruction sequence for the commuted addition can pass the semantic check. Truncation, appended bytes, corrupted packet widths and missing declarations must be detected. A failed producer must leave an earlier witness intact.
