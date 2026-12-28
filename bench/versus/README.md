# Native Enoch versus optimized Rust

See the [strict-bootstrap results and raw pairs](results-strict/README.md). The [earlier 0.2 run](results-0.2/README.md) is retained for comparison.

The question is whether the **bootstrapped Enoch compiler's native programs** match
optimized Rust on two scalar loops and a balanced actor ring. [run.en](run.en) is
the controller: it launches the two programs, times them, checks every answer and
computes the summaries in Enoch. Its [order-statistics library](../../std/py/statisticsorder.en)
is Enoch source, despite the `py` directory name.

## Reproduce

From the repository root, use an otherwise idle host, a current self-hosted
`bin/enochc` with `capture` and `wallMicros`, Z3 for Enoch proofs, and Rust 1.73+
for the comparison programs. `make versus` builds `run.en` with the self-hosted
compiler and runs the correctness smoke before the full suite. Keep both
`build/versus/smoke.tsv` and `build/versus/results.tsv`.

The equivalent direct commands follow. Only the Rust programs use `rustc`; there is
no Go seed, Python controller or Cargo dependency in this path.

```sh
set -e
mkdir -p build/versus
bin/enochc build bench/kernels/loop.en       -o build/versus/loop-enoch
bin/enochc build bench/versus/mandelbrot.en -o build/versus/mandelbrot-enoch
bin/enochc build bench/versus/actors.en     -o build/versus/actors-enoch
bin/enochc build bench/versus/run.en        -o build/versus/controller
rustc -C opt-level=3 -C target-cpu=native bench/kernels/loop.rs       -o build/versus/loop-rust
rustc -C opt-level=3 -C target-cpu=native bench/versus/mandelbrot.rs -o build/versus/mandelbrot-rust
rustc -C opt-level=3 -C target-cpu=native bench/versus/actors.rs     -o build/versus/actors-rust
build/versus/controller --smoke > build/versus/smoke.tsv
build/versus/controller --full  > build/versus/results.tsv
```

The controller uses these six fixed executable paths. It does not rebuild programs,
identify stale binaries or infer the compiler that produced them. Record the source
revision, compiler identity, `rustc -vV`, CPU and OS with any published timings.
Do not treat a partial TSV or an unsuccessful exit as a result.

## Fixed cases and answers

Each mode runs all eight cases: the two scalar programs, then each actor workload
at **1, 2 and 4** workers including the caller. Here `w` is the worker count.
The actor answers below are the final ordered state checksums, not timings.

| Case | Smoke arguments → answer | Full arguments → answer |
| --- | --- | --- |
| `loop` | `101` → `1567058926` | `60000000` → `550067040` |
| `mandelbrot` | `13 17` → `1045` | `768 384` → `40812850` |
| `actors-cpu` | `7 3 w 13` → `3027618913780893581` | `2048 32 w 1024` → `-746800334756166845` |
| `actors-light` | `7 5 w 0` → `3068226707795311445` | `2048 2048 w 0` → `5875726984878374912` |

`loop` uses the existing dependent integer mix from seed 12345. `mandelbrot` sums
escape counts over a square grid using signed fixed point (one unit = 65536), a
radius check before each update, and the indicated iteration limit. Actor arguments
are `actor_count rounds workers mixing_steps_per_turn`.

The expected byte strings are **hard-coded** in `workload` and `actorAnswer`.
Smoke answers were checked against a separate sequential model, including every
final state. Full answers are regression fixtures from prior matching Enoch and Rust
outputs, not a proof of equivalence. No earlier report is read at runtime. Both
programs must independently match the entire expected output including the final
newline. The actor fields are status, workers, rounds, delivered, sent, dropped,
restarts, pending, state count and signed 64-bit checksum. Small runs append all
seven states. Full runs omit bulk state printing, so checksum collisions cannot be
ruled out. Smoke exercises correctness, **not** representative performance.

## Timing and TSV

* Per case: one Rust-first `warmup` (pair 0), then ten `sample` pairs. Odd pairs
  run Enoch first, even pairs Rust first. All use the same numeric arguments, one
  fresh process at a time. No timing is dropped and only the warmup is excluded
  from the `median` row. A complete file has a header and 8 × 12 data rows.
* `wallMicros()` brackets `capture(path,args)`, not compilation, answer checking
  or TSV formatting. Wall time includes capture setup, process launch, input and
  worker setup, computation, printing, teardown, waiting and reading combined
  stdout/stderr. No shell runs inside the interval. A child failure, output mismatch,
  negative start, non-increasing clock or interval over 4,000,000,000,000 µs aborts
  the suite. That last bound protects arithmetic; it is **not** a child timeout.
  The clock is `gettimeofday`, not monotonic. Clock adjustments, placement, CPU
  frequency, thermal conditions and other system load can affect the results.
* `argv` is comma-separated; `workers=0` denotes a scalar case. `first` records the
  execution order. `enoch_output` and `rust_output` preserve the observed decimal
  lines on each pair row, with newlines escaped as `\n`. `-` means not applicable.
* `enoch_us` and `rust_us` are microseconds per process. Each median is the exact
  mean of the fifth and sixth sorted samples, retaining half-microseconds.
  `e_over_r_ppm` is `floor(1,000,000 × enoch_us / rust_us)` **per pair**; its summary
  is the median of those ten integers, not the ratio of the two time medians.
  Below 1,000,000 favors Enoch. Inspect the pairs before interpreting close results.
* `enoch_turns_s` and `rust_turns_s` are delivered messages per second, rounded
  down. The summary uses the median process time. To measure scaling within one
  language and case, divide its one-worker median time by its `w`-worker median.

## Actor semantics and implementation differences

State starts at the actor ID. First comes one clockwise message per actor in ID
order, then one counterclockwise message per actor. Initial sender is −1, tags are
`±(steps + 1)` and payloads are `ID + 17` and `ID + 71`. Each turn combines current
state, payload, sender and tag, runs the requested number of dependent multiply/add/XOR
iterations and stores the result. Arithmetic wraps at 64 bits; right shifts are
arithmetic. A reply carries the same tag and the new state plus the sender's ID
to the neighbor in that direction. Replies enter the next round in input order,
not completion order. Each actor sees its two arrivals FIFO and stays live. Status 2
means the round limit was reached, `pending = 2 × actor_count`, and both sent and
delivered equal `pending × rounds`: 131,072 turns in the full CPU case, 8,388,608
in the full light case. Drops and restarts must both be zero.

* **Enoch** constructs immutable inputs with `indices` and `push`, validates mail,
  shares actor cells and queues across the caller and `w − 1` persistent worker
  processes and gathers a result vector. ARM64 batch rounds use release/acquire
  counters, with socket wakeup and a fallback to blocking coordination under
  contention. General receivers use socket pairs.
  On AArch64, the checked scalar, action-zero, one-reply callback here is eligible
  for the compiler's [batch path](../../bootstrap/flat.en) for **one through four**
  requested workers. This is structural, not a filename or benchmark-name switch.
  The generated loop inlines the handler and writes the new state and four reply
  words directly. One worker can replace a consumed slot in place. With multiple
  workers, each lane scans the entire input FIFO but processes only its contiguous
  actor-ID range, writing replies at their original indices in the other bank.
  Banks swap at the round barrier. The extra scans trade off against partitioning
  and merging. Other callback shapes, larger pools and x86-64 use the general
  scheduler. See [batch laws and their limits](../../docs/BATCH-LAWS.md).
* **Rust** implements this one-reply, always-live workload directly, not a general
  actor library. It owns a flat `Vec<i64>` of states and a preallocated four-word
  `Mail` queue. One worker replaces slots in place. For multiple workers the caller
  groups `(input index, Mail)` copies in FIFO order by disjoint state ranges. It
  handles lane zero and exchanges reusable batches with `w − 1` persistent scoped
  threads via bounded channels, one batch each way per thread per round. It restores
  replies by index before the next round. No per-message channel, thread creation or
  allocation is needed. It omits unused action and envelope-validation paths.

These are end-to-end measurements on one balanced ring. The CPU case emphasizes
handler work; the light case makes scheduling and queue costs more visible. Neither
isolates dispatch latency or establishes general language or actor-runtime parity.
