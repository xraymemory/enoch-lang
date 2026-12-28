# Checking integer routines directly from executable bytes

`enoch-proof replay-image` checks two equations. The instructions at the reported address must compute the value of the source body. The value of that body must satisfy the stated postcondition. Both proofs are relative to the same input equalities and to signed 64-bit arithmetic with wraparound. The reader does not invoke a solver, recompile the program or execute the supplied image.

## Try it

```sh
make tools evidence-tools
mkdir -p build/terms
src=examples/terms/algebra.en
exe=build/terms/algebra
bin/enoch build "$src" -o "$exe" --keep-all
bin/enoch-witness "$src" "$exe" "$exe.ewt" --keep-all
bin/enoch-proof prove-image "$src" retract "$exe" "$exe.ewt" "$exe.proof"
bin/enoch-proof replay-image "$src" retract "$exe" "$exe.ewt" "$exe.proof"
```

Compilation and witness creation both require Z3. You can then copy the Enoch source and its dependencies, the executable, the witness and the proof to a machine with only the appropriate native `enoch-proof` binary. Use the same arguments to `replay-image`. The reader supports all three target formats from any of the three hosts. It checks the actual words using the [packet decoder](../bootstrap/certpackets.en). A successful replay prints the half-open byte range of the routine in the supplied file and the number of checked word updates.

Try `distribute`, `cube`'s wrapper `cubic` and `localCopy` in [algebra.en](../examples/terms/algebra.en). [The native examples](../examples/terms/native.en) also exercise argument equality, immediates, ten parameters, spilling, negation and overflow. `halve` is an intentional example where ordinary compiler verification succeeds but this narrower checker cannot produce a derivation.

## From bytes to equations

1. [The reader](../tools/prooftrace.en) loads and type-checks the source. [The extractor](../tools/proofsource.en) resolves parameter and local slots in a pure integer function. It translates the body and postcondition to one ordered graph of constants, inputs and binary operations. The only hypotheses are equalities between input parameters.
2. The [witness parser](../bootstrap/evidencepacket.en) validates the header and reconstructs the proposed instruction boundaries. The reader checks the syntax and image digests, physical sections, loader information, packet widths, labels and actual bytes. It requires a leaf entry, matched frame allocation and release, a single unconditional transfer across the default return, and a return instruction. Calls, conditional paths and unexpected memory access are rejected.
3. [The packet model](../tools/proofpacket.en) maps instructions to word updates. Integer inputs come from the immutable argument area. The current frame holds temporary spills. An ARM64 multiply-add or add/subtract immediate uses a private intermediate location. The checked `wpSingle`, `wpFused` and `wpFusedState` laws relate these updates to the packet operations and preservation of other locations.
4. The proof builder proposes symbolic names for the words after each operation. The reader compares every event with the decoded instruction sequence. [The word kernel](../std/proofcpu.en) checks the initial argument pointer, each read and write, unchanged locations, the term for the return value, and both equational proofs. An undefined register or spill read cannot supply a term. `wordValues` and `wordInstance` construct a valuation from the given arguments. `wordRun` executes from arbitrary scratch contents. `wordTraceSound` proves the relation to concrete states by induction. `wordCompute` checks both equations at the result.
5. [The proof interface](../tools/proofmachine.en) regenerates both statements and the image binding before checking any proposed steps. Changing the function, byte range, executable, source or proof requires a fresh successful check. Proof search can fail on a true statement. Any script accepted by the reader must replay with the reconstructed terms, independently of search.

The implementation uses the [equational kernel](PROOFS.md) for both derivations. The reader permits at most 32 terms across the two expressions and machine temporaries, 32 inputs, a 2,048-byte local frame, 2,048 body packets and 4,096 updates. The first version requires a witness with no loop maps. A symbol removed from a compact image has no address to check. Rebuild both the image and its witness with `--keep-all` to retain the symbol.

## What the proof means

The statement is local to the decoded code at the displayed byte range. It assumes the Enoch calling convention, valid disjoint frame and argument storage, normal execution, and the modeled meanings of the decoded instructions. The register proof assumes immutable arguments and a valid entry pointer. It makes no assertion that an OS will start a process, that another routine calls this one, or that the rest of the program is safe. Use [the separate whole-image audit](EVIDENCE.md) for the program, including other functions, startup, imports and runtime boundaries. A leaf receipt cannot authorize an Enoch build or take the place of an ordinary program proof.

The proof reader, type checker, extractor, decoder, frame interpretation, equational rules and host that runs them remain trusted. The reader itself is written in Enoch and goes through ordinary source obligations and machine validation when built. Its proofs about the word model do not constitute a mechanized proof of the CPU decoder or of the correctness of the compiler used to build it.

## Regressions

`make test-evidence` exercises 14 functions per architecture, 42 translations in all. It includes both compact and retained images. [The native tests](../tests/native-terms.en) reject incomplete scripts, unknown rules, wrong names, bad headers, cross-wired images and unsupported operations. [The substitution tests](../tests/evidence.en) compute a new transport checksum for two different images paired with addition source. The reader accepts the equivalent reversed addition and refuses subtraction. Neither substituted program is run.

A separate 96 MiB Linux guest with no Z3 replayed all 42 proofs using the ARM64 reader, then all 42 with the x86-64 reader under user-mode emulation. The guest size includes the kernel and emulator, so a single process requires less memory.
