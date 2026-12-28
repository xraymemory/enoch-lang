# Reproduce the compiler

[bootstrap/main.en](../bootstrap/main.en) is the compiler entry point. The seed, compiler, runtime, assembler and [build controller](../tools/rebuild.en) all run as native Enoch programs. The three release targets are Darwin ARM64, Linux ARM64 and Linux x86-64. Enoch writes the executable and its relocation targets directly. On macOS, Enoch also produces the ad hoc code signature.

## Requirements

Start with a trusted source directory and an executable Enoch seed for the host. Install Z3, tested at version 4.14.1, at one of `/opt/homebrew/bin/z3`, `/usr/local/bin/z3`, `/usr/bin/z3` or `/bin/z3`. The source proof and native translation checks both use it. A generated ordinary application needs Z3 only when it explicitly requests solver services.

Make and standard Unix tools handle file staging, hash checks and publication. The wrapper optionally invokes `codesign --verify --strict` on macOS. No source translation through Go, Rust, C or Python takes place. No external assembler or linker participates. The early historical seed came from Go. The starting executable and its provenance remain trust assumptions.

```sh
make
make rebootstrap
make test
make replay
make ports
```

To choose a particular trusted image, use `make rebootstrap SEED=/absolute/path/to/enochc`. Without an explicit seed the [wrapper](../bootstrap/rebuild.sh) first considers `bin/enochc`. On a clean checkout it selects the native executable from [bootstrap/seeds](../bootstrap/seeds/) and checks its SHA-256 manifest. A digest helps detect accidental damage. Distribute the manifest through a channel you trust.

## Gates before publication

1. Stage the compiler modules in a private directory and use the seed to compile the controller. The controller invokes explicit executable paths with `PATH=/nonexistent`.
2. Compile that snapshot three times. The seed produces stage 1, stage 1 produces stage 2, and stage 2 produces stage 3. Both fixed-point builds use `--require-equivalence` for the complete inventory and linked program. The first invocation can use a previous-generation compiler. Require nonempty stage 2 and stage 3 images with identical bytes.
3. Ask stage 3 to verify the original snapshot and export source proof requests. Require separate [arena and file ownership](ARENA-PROOF.md) and [instruction-set proofs](ISA-PROOF.md) with nonempty closed tests on this same frozen copy. Generate and check the executable-specific machine proof and retain its coverage report. Build and run [Hello World](../examples/hello.en) and check the exact output.
4. Recheck the names and contents of the staged source files. Install the checked image only after the gates pass. An unsuccessful attempt leaves the previous compiler available. Make also builds the live controllers and the proof tools.
5. `make mutation-test` changes the version string in a private source copy, exercises the changed compiler, and checks that a well-typed false contract prevents replacement of the previous image. The [driver](../tests/selfhost.en) is Enoch.

`build/bootstrap/` contains `stage1`, `stage2`, `stage3`, `rebuild`, `compiler.smt2`, `machine.smt2`, `machine.txt`, `ownership.smt2`, `ownership.txt`, `isa.smt2` and `isa.txt`. The replay files contain solver inputs. The report must contain no uncovered native functions.

```sh
cmp build/bootstrap/stage2 build/bootstrap/stage3
cmp bin/enochc build/bootstrap/stage3
bin/enoch-replay build/bootstrap/compiler.smt2
bin/enoch-replay build/bootstrap/machine.smt2
bin/enoch-replay build/bootstrap/ownership.smt2
bin/enoch-replay build/bootstrap/isa.smt2
bin/enochc attest bootstrap/main.en --image bin/enochc
```

To inspect every function, including definitions pruned from the installed image, use `bin/enochc certificate bootstrap/main.en --keep-all -o build/inventory.smt2` and `bin/enoch-replay build/inventory.smt2`.

The last command in the block checks the current source against the installed binary. It must fail after an image-changing source edit until the compiler is rebuilt. Replay consumes complete solver contexts in windows, with a 32 MiB bound for one context. A replay of exported requests checks the solver answers only. It cannot authorize compilation, substitute for closed tests, authenticate a file or validate the completeness of a request supplied by someone else.

## Cross-build from another verified Enoch host

```sh
mkdir -p build/seeds
bin/enochc build bootstrap/main.en --require-equivalence --target linux-amd64 -o build/seeds/enochc-linux-amd64
bin/enochc build bootstrap/main.en --require-equivalence --target linux-arm64 -o build/seeds/enochc-linux-arm64
bin/enochc build bootstrap/main.en --require-equivalence --target darwin-arm64 -o build/seeds/enochc-darwin-arm64
```

On the destination use the matching image as `./seed` with the identical `bootstrap/*.en`, `bootstrap/rebuild.sh`, `tools/rebuild.en` and `examples/hello.en`. Copy the complete checkout for application tests. A minimal check is

```sh
chmod 755 ./seed
sh bootstrap/rebuild.sh ./seed
cmp ./seed ./bin/enochc
env -i PATH=/nonexistent ./bin/enochc -e '§●==0;♪55;★※☴²↑6'
```

The first comparison expects a seed from the same fixed point. [tests/guest.en](../tests/guest.en) provides a Linux guest driver for repeated reproduction, exact Hello output and refusal before overwriting an existing program. When using an emulator for another ISA, identify that execution environment in the evidence. Guest RAM includes the OS, initial filesystem, compiler, external solver and any emulator. See [memory measurements](MEMORY.md) for the separate application footprint.

## What the checks establish

A fixed point demonstrates determinism and self-application under the tested conditions. It leaves the initial seed, checker, solver, runtime, OS and hardware as assumptions. The source gate covers all imported and generated definitions. [Projection](../bootstrap/linksource.en) runs only after source verification. The backend checks every emitted instruction and applies [semantic comparison](BACKEND-PROOF.md) to its supported declarations. The fixed-point builds require coverage of every compiler declaration. The proof is conditional on the model's [external call contracts](EFFECTS.md), immutable object layouts and [memory assumptions](ISOLATION.md). See [the detailed rules](VERIFICATION.md) and [comparison with Rattle](RATTLE.md).

`std/platform/` contains current Enoch library code. `make versus` uses Rust only for comparison subjects. `make test-provider` uses an explicitly selected OpenSSL executable for additional interoperability tests. Neither command is needed to bootstrap Enoch.
