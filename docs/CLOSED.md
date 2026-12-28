# An independent check from program entry to output

`enoch-closed` compares a deterministic source execution with a bounded trace through the actual instruction bytes of the supplied program. The checker can run without Z3. It never launches the file it reads. This is useful when the program has a fixed answer, or when reviewing what an optimizer did to a small computation.

## Example

The [short-spell example](../examples/closed/spell.en) fixes both the return value and its printed result.

```enoch
§●==0
♪55
★※☴²↑6
```

It prints 55 and a newline, and exits with status zero. The compiler fuses the sequence, map and sum in this example to scalar arithmetic in a loop. The reader checks that loop and its output against the source.

```sh
make evidence-tools
mkdir -p build/entry
src=examples/closed/spell.en
exe=build/entry/spell
bin/enoch build "$src" -o "$exe" --require-equivalence
bin/enoch-witness "$src" "$exe" "$exe.ewt"
printf '55\n' > build/entry/expected
bin/enoch-closed "$src" "$exe" "$exe.ewt" --expect build/entry/expected
```

Compilation and witness creation use the ordinary proof gate. For a separate offline check, bring just the source closure, program, witness, optional expected bytes and matching native `enoch-closed` reader. A reader built for one host can check any of the three supported formats. A successful invocation reports the target, exit status, print count, byte count, trace length and SHA-256 of the expected standard output. The optional `--expect` input must match the entire output, including newlines, empty strings and embedded NULs.

More examples include [a nonzero status and binary output](../examples/closed/count.en), [recursion, signed wraparound and division](../examples/closed/arithmetic.en) and [a longer loop with a nested print contract](../examples/closed/loop.en).

## What is checked

1. [The source checker](../tools/closedsource.en) parses and checks the dependency closure. It requires an exact `§●==N` on `main` for a canonical decimal literal from 0 through 255. If the program prints, `main` must declare the ordered events with `emits`. All closed tests must pass.
2. The ordinary [source evaluator](../bootstrap/reduce.en) computes the entry result with no arguments and an empty environment tape. It checks reached preconditions, postconditions, assertions, invariants and decreases. Each declared output must match the recorded type, value, count and order. Printing the string `"1"` cannot satisfy `♪ 1`.
3. The [common executable reader](../bootstrap/evidencecheck.en) binds that source to the witness, reconstructs packet boundaries and label addresses, and validates the physical image, runtime, initial entry transfer and literal table. The witness supplies hints. The bytes determine which instructions those hints can describe.
4. [The packet checker](../tools/closedops.en) and [word model](../tools/closedword.en) distinguish initialized integers, private frame locations, immutable arguments, and offsets into the literal descriptor table. A guessed address, an uninitialized read or a write outside the current frame fails the check. The [control-flow checker](../tools/closedblock.en) validates frame entry and return and confines each taken local jump to the current routine.
5. [The call checker](../tools/closedexec.en) reconstructs each callee's argument interval and private frame. On return, all scratch registers except the result become unknown. Each modeled print must consume the next matching source event. Acceptance requires the exact result and complete event trace. The trace budget counts checked user operations and control markers. It has no interpretation as a hardware instruction count or time limit.

## Scope of the claim

This is a concrete proof by checked evaluation for one input-free entry. It covers scalar integer and boolean operations, literal references, ordinary calls, bounded recursion, branches, loops, frame spills, selected ARM64 fused instructions and the supported print operations. It handles both retained and projected images. It rejects unsupported reached packets. Some source-level constructs can qualify when optimization removes their storage or higher-level operations.

The source must have no input, network, host, clock, target query, task, generator or macro/plugin dependency. Unsupported operations include arbitrary heap manipulation by application code and floating-point output. Current budgets are 50 million source evaluation fuel units, 250,000 trace steps, 64 call levels, 64 arguments per call, 4 KiB per frame, 4,096 print events, up to 1 MiB per string event and 16 MiB of output. Exceeding a budget produces a refusal.

The result assumes the decoded instruction meanings, Enoch ABI, sufficient memory, a working loader, normal process startup and successful writes. The reviewed runtime implements formatting and output under those assumptions. No step proves the physical OS or CPU. A successful entry check says nothing about uncalled routines invoked with arbitrary inputs. Keep the [full source and executable audit](EVIDENCE.md) for those obligations. For parameterized straight-line word functions, [leaf proofs](LEAF-PROOFS.md) independently quantify over all allowed arguments. Neither offline reader can authorize an ordinary build.

`make test-evidence` checks compact and unpruned variants of five programs on three targets, compares actual native output on the host, and rejects altered exit values, arithmetic substitutions, mismatched expected bytes, missing output declarations and input-dependent programs. See [the integration driver](../tests/closed-image.en).

## Working memory

The source evaluator releases intermediate storage after each batch of 64 loop iterations. The next batch inherits the full continuation, including the loop counter, pending output and remaining fuel. [The differential tests](../tests/eval-iterations.en) exercise counted loops, conditional loops and early returns around batch boundaries. The machine reader separately releases temporary work every 256 steps.

In a macOS ARM64 development comparison, both readers accepted the same [8,192-iteration loop](../examples/closed/loop.en) with 24,604 trace steps, exit code zero and five bytes of output. Peak resident size measured with `/usr/bin/time -l` fell from 38,977,536 to 2,211,840 bytes after batching the source evaluation. The number of trace steps depends on the target instructions. For example, an x86-64 version took 40,991 steps.

In a separate 96 MiB Linux guest without Z3, an ARM64 reader and an emulated x86-64 reader each checked 15 compact images spanning five programs and three targets. All 30 checks passed. The guest allocation covered the operating system, readers and emulator. Ordinary builds still require Z3.
