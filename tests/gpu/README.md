# CUDA differential checks for native Enoch

Enoch runs on the CPU. A separate PyTorch CUDA implementation computes the
expected values and compares **every signed 64-bit word** on the device. This
is a differential test, not a claim that Enoch targets CUDA, that GPU execution
replaces Z3 proofs, or that the two timings are a throughput benchmark.

From the repository root, build the proof-gated executables for a Linux x86-64
GPU host. `verify` optionally saves each SMT request for replay; `build` runs
its own gate regardless.

```sh
set -e
mkdir -p build/oracle/linux
for f in words ring; do
  bin/enochc verify tests/gpu/$f.en -o build/oracle/$f.smt2
  bin/enochc build tests/gpu/$f.en --target linux-amd64 -o build/oracle/linux/$f
done
```

The host only needs the two executables (with execute permission), `check.py`,
Python 3 and CUDA-enabled PyTorch. With the same paths on the GPU host:

```sh
python3 tests/gpu/check.py --bin-dir build/oracle/linux --smoke --devices all > build/oracle/smoke.json
# Check exit status and `ok` before scaling up.
python3 tests/gpu/check.py --bin-dir build/oracle/linux --full --devices all > build/oracle/full.json
```

`--devices 0,1` chooses visible CUDA indices. Each gets a separate process,
seed stream and native workload. `--workers 4` (default) sets native actor
lanes per process. `--seed 20261227` sets the starting seed, `--repeat N`
runs N distinct large seeds per device, and `--workload words` or
`--workload ring` isolates a fixture. Packed outputs use temporary directories
under `build/oracle` and are removed after comparison.

For a CPU-only smoke check, build for the local machine, then explicitly ask
for the independent Python scalar oracle. GPU modes never fall back to it.

```sh
mkdir -p build/oracle
for f in words ring; do
  bin/enochc build tests/gpu/$f.en -o build/oracle/$f || exit 1
done
python3 tests/gpu/check.py --smoke --scalar
```

## What a pass means

- `--smoke` checks the CUDA oracle itself against arbitrary-precision Python
  arithmetic with explicit wrapping, and a literal FIFO actor queue. It then
  compares the native results. Cases include signed extrema, zero-trip loops,
  ring ties and wraparound, and the same actor input at different lane counts.
- `--full` repeats that preflight first. Each additional large seed checks
  4,194,301 independent lanes at 257 iterations, then 524,287 actors for 17
  rounds and 262,144 actors for 23 rounds. Including preflight, the default
  full run checks 4,986,104 words, 29,664,055 delivered turns and 1,582,247,904
  native mix iterations per GPU. Each native invocation starts a fresh arena;
  the arithmetic loop allocates nothing, and the biggest inbox has 1,048,574
  messages.
- `words` exercises signed comparisons, data-dependent branches, masked shifts,
  wrapping multiply/add/subtract, bitwise operations and truncating division
  and remainder. It saves one little-endian result per lane, not a checksum.
- `ring` checks all eight `ActorReport` counters/fields in declaration order,
  then every final state in actor ID order. One tag sends a pair of messages
  to the successor and mirror; the other emits nothing and may restart. The
  two messages reaching an actor can have arrived in either order. CUDA inverts
  the two permutations, rather than running the native scheduler. Even seeds
  exercise stop and subsequent drops; odd seeds leave a pending batch.

A nonzero exit signals an error. For differing data the JSON includes the
case parameters, source of the disagreement, mismatch count, and first word
index, field, expected and actual values. SHA-256 values identify the binaries
and outputs; they are not used for comparison. `native_seconds` includes process
startup and file output. `cuda_oracle_seconds` is synchronized wall time for the
reference calculation; `read_compare_seconds` includes reading the native file,
uploading it and checking the result. These checks cover observable outputs,
not all internal states or possible actor schedules.
