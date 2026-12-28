# Memory and executable size

## What a program needs at startup

A new Enoch process starts with a **1,024-byte arena in its entry stack frame**. That includes the block header and the platform literal descriptors. A separate 128-byte process context holds the cursors, argument pointers and runtime state. The operating system also maps the executable, initial stack and other process metadata. There is no fixed private heap mapping at startup.

New allocations use eight-byte alignment. When a request does not fit, the runtime asks the OS for whole pages. Ordinary blocks double up to 64 KiB. A larger single request gets the aligned space it needs. Linux and Darwin use 4 KiB and 16 KiB allocation granularity respectively. Moving to a new block preserves addresses in older blocks. A scalar return restores the caller's mark. The next reservation unlinks newer blocks and can keep one spare of up to 64 KiB for reuse.

* [sysarena.en](../bootstrap/sysarena.en) defines the allocator, page rounding and size obligations.
* [sysretain.en](../bootstrap/sysretain.en) preserves returned string views and moves fresh bytes before releasing temporary storage. Overlapping copies move toward lower addresses.
* [localarena.en](../bootstrap/localarena.en) decides whether a loop can rewind its temporaries. It refuses the optimization for suspensions, pending task operations and writes that could let a reference escape. The direct input of an iterable stays alive.
* [linksource.en](../bootstrap/linksource.en) removes unused declarations and test-only literals from the default native image after verifying all source. This also reduces the number of descriptors allocated on startup. Use `--keep-all` when auditing all native bodies.
* [linkreach.en](../bootstrap/linkreach.en) omits unused named runtime routines. Calls, materialized function addresses and fall-through edges all contribute to the reachability check.
* [sysrepeat.en](../bootstrap/sysrepeat.en) implements the direct repeated-string path for joining a fresh vector with a uniform fill and no updates. The compiler retains the evaluation order of the size, fill and separator.
* [stream.en](../bootstrap/stream.en) discharges proofs in groups of up to 32 units during routine compilation. The checker retains one annotated program, releases group-local data and runs all closed tests. The diagnostic `smt` command uses the same group boundaries. Exports preserve every query and may retain the final serialized text until the file is written.

### Region isolation

`isolate(expr)`, also written `¤expr` or `🝾expr`, evaluates its operand once. Scalar values can release all intermediate storage. A byte string takes the usual return-value path. For an aggregate, [the compiler](../bootstrap/lowerisolate.en) emits a copier specialized to the checked layout. It can copy records, fixed arrays and vectors recursively, including strings, ownerless views and nested fields. Copied vectors start ownerless so a later append takes a new backing store. The original graph stays alive until the copy succeeds.

[The runtime](../bootstrap/sysisolate.en) reclaims whole blocks after the entry block. If the entry block has at least 32 KiB free, the runtime saves that space for the result and directs new temporary storage into a separate block. If the operand only borrows existing data, the original cursor is restored. Without such a reservation, regions under 32 KiB keep the original graph. Otherwise the copier can spend at most half the retired suffix size on aligned result bytes. This bound excludes page rounding and the temporary overlap of both graphs. A failed charge rolls back the partial copy without evaluating the operand again.

When retiring a block, the allocator may keep one spare of at most 64 KiB for reuse. The [memory API](../std/platform/memory.en) reports `activeHeapBytes` and `cachedHeapBytes` separately. `memoryTrim()` releases cached mappings and returns `MemoryRelease{ok,releasedBytes}`. A successful second call without intervening allocations normally returns zero. It cannot move or free active data. [The trim test](../tests/memory-trim.en) checks that 128 retained values still have their original contents. See [the copy proofs](ISOLATION.md) and [raw allocator measurements](../bench/memory/README.md).

The loop check also recognizes one surviving string binding in supported conditions and collection loops. Each backedge can retain the new view while retiring the rest of the iteration. It avoids this transformation for multiple surviving references, aggregate writes, suspension or unknown slots. [Carry tests](../tests/loop-carry.en) check slices, a borrowed iteration input and values that must escape together.

### External buffers

File and process reads use the remaining file length as a hint when the descriptor is seekable. The same bounded loop handles pipes, growth and short reads. Earlier scratch blocks are released once their live prefix has moved. One extra byte distinguishes an exact 32 MiB payload from an oversized one. [Socket buffering](../bootstrap/sysmesh.en) grows as data arrives.

A long-lived program retaining objects, extending a collection, or repeatedly reassigning an aggregate in an outer scope can still use substantial memory. Enoch has no general tracing garbage collector. The compiler cannot guarantee that arbitrary programs fit in a specific physical-memory budget. The proofs describe size arithmetic and selected machine paths. They do not establish whole-runtime memory safety or freedom from resource exhaustion.

### TCP server memory

A worker serving `serve(port,workers,limit,handler)` starts with 16 slots, one for its listener. All clients share one request workspace of `limit` bytes and one 16 KiB response batch. A slot costs 8 bytes in the poll array and 64 bytes in the client table. The worker requests `72 × slots + limit + 16,384` bytes before OS page rounding. With the default 8 KiB HTTP request cap that is 25,728 bytes initially.

The table doubles on a full accept, up to 4,096 entries including the listener. It halves at one-quarter occupancy, down to 16 entries. A resize first maps the new storage, copies the live entries, and releases the old mapping. Failed growth closes only the incoming socket. Failed shrinkage leaves the old table intact. Removing a peer moves the final live descriptor and poll row together.

An idle client owns no separate mapping. A response beyond the 16 KiB batch uses temporary arena storage, then flushes before another handler runs. A partial request or a blocked write saves only the pending bytes. Up to 16 bytes fit in the client record. Longer tails use a mapping sized for the unread input followed by the unsent output. Subsequent short writes advance an offset into that mapping. The worker releases it on completion, timeout, disconnect or shutdown. Both small and large pending replies survive a move of the table.

[The native runtime](../bootstrap/sysweb.en) runs the handler synchronously within a worker. [Buffer laws](../bootstrap/certweb.en) check the address ranges, the pairing of descriptors after removal, capacities, batching and byte offsets. A separate `web_bad` challenge accompanies verified server code. The physical instruction stream must match the reviewed runtime table. The proof assumes the documented OS socket semantics and memory availability.

| 64-client phase, Linux ARM64 | Previous virtual | Shared virtual | Previous resident | Shared resident |
| --- | ---: | ---: | ---: | ---: |
| Before connections | 248 KiB | 208 KiB | 44 KiB | 44 KiB |
| Idle clients | 70,648 KiB | 216 KiB | 304 KiB | 48 KiB |
| One pending byte each | 70,648 KiB | 216 KiB | 308 KiB | 52 KiB |
| 16 pending bytes each | 70,648 KiB | 216 KiB | 308 KiB | 52 KiB |
| 17 pending bytes each | 70,648 KiB | 472 KiB | 308 KiB | 308 KiB |
| After large responses | 248 KiB | 208 KiB | 52 KiB | 68 KiB |

These [paired readings](../bench/memory/server.tsv) use the [same handler and client](../tests/web-buffers.en) in a 128 MiB Linux guest. Only the new ARM64 server was subject to the 16 MiB address-space limit. A 17-byte tail illustrates the OS page cost. See [the protocol](../bench/memory/README.md#server-buffers) for the cases and field definitions.

### Memory during verification

The [native gate](../bootstrap/native.en) computes the image and its proof request together. Only that pair needs to survive until the solver is started. [The image checker](../bootstrap/cert.en) still reads the supplied image, checks startup and physical machine packets, and derives the proof obligations before the solver is invoked. The isolated allocator can release instruction and layout data before the compiler and solver need to be resident together. The [ownership proofs](ARENA-PROOF.md) run separately during bootstrap.

The macOS [per-process samples](../bench/memory/compiler.tsv) compare two strict builds of one frozen source tree. Each produced the same 2,163,200-byte compiler. Peak compiler RSS while a solver was active fell from 179,856 KiB to 130,560 KiB. Peak combined RSS fell from 275,536 KiB to 234,528 KiB. Standalone compiler high water stayed close to 182 MiB. Sampling can miss short-lived peaks.

## Measurements during development

Measurements on macOS ARM64 and a Linux ARM64 guest describe individual builds. Virtual size includes the program's mappings. Resident memory counts the pages actually resident at the measurement point. Executable file size is a third quantity.

| Experiment | Observation |
| --- | --- |
| Linux ARM64 [arithmetic loop](../bench/kernels/footprint.en) | The original fixed mapping put `VmSize` at 4,194,488 KiB. The small ELF build measured 152 KiB virtual and 8–12 KiB resident across three fresh boots. Both versions printed `8159387576931508842`. |
| Linux x86-64 Hello World | QEMU user-mode syscall tracing showed two writes followed by exit, with zero heap mappings. |
| Hello World image | A compact-layout build produced 4,590 bytes on Linux x86-64, 16,878 bytes on Linux ARM64 and 49,664 bytes on macOS ARM64. File sizes change with code generation. |
| macOS [loop-local temporaries](../tests/loop-storage.en) | 16,384 iterations constructed more than 512 MiB cumulatively, with 1,228,800 bytes maximum resident set size. Escaping string, record and vector values survived. |
| macOS compiler compiling itself | The same development sequence reduced measured peak RSS from 1,895,038,976 bytes to 413,745,152 bytes after grouping proof generation. Compiler revisions have since added code and obligations. |
| Strict compilation of an identical compiler source snapshot | Releasing the complete inventory's temporary graph before compact linking reduced peak RSS from 364,527,616 to 276,004,864 bytes. Both runs emitted the same 1,915,520-byte compiler image. |
| Solver process for the machine proof builder | Separating service, collection, string and serialization checks reduced the measured peak from 466,878,464 bytes to 44,810,240 bytes. Both figures concern this set of proof contexts alone. |
| Eight active Linux ARM64 tasks | [Native thread measurements](TASKS.md) show 64 KiB of additional anonymous resident memory across eight workers in the short-stack fixture. The parent returned to its prior anonymous resident usage after all joins. |
| Persistent TCP session | Linux ARM64 client and server passed under independent 16 MiB address-space limits in a 128 MiB guest. The [stream test](../tests/platform-stream.en) exchanges 1,310,724 binary bytes across several reads and checks timeout recovery. |

Use `/proc/PID/smaps_rollup` for the live resident sample in Linux. The faster `VmRSS` field in `/proc/PID/status` undercounted short-running programs in these experiments. A VM's configured RAM is shared with the guest kernel, file cache and other processes. In particular a 64 MiB LinuxKit VM sometimes ran the full runtime suite and sometimes killed a process under pressure. A 128 MiB guest passed the memory, loop, string, actor and socket checks with a **16 MiB address-space limit per process**. The separate test for 32 MiB I/O limits needs more memory.

## Development comparisons

These macOS ARM64 measurements use fixed snapshots. They will change with compiler source, solver version and available memory. RSS includes executable and stack pages. The OS can report a high-water mark for a solver child that exceeds the parent compiler's own peak. The largest single process is different from the sum of simultaneously resident processes.

| Trial | Earlier | Later | Check |
| --- | ---: | ---: | --- |
| Source SMT export, same 1,393-function input | 1,153,843,200 B | 336,363,520 B | All 20,929 request labels and polarities matched in order |
| Source verification with exported proof, same input | 512,589,824 B | 387,104,768 B | 111 closed tests passed and all 20,035 obligations plus 894 consistency checks were discharged |
| Self-build after adding aggregate isolation, active arena after checking types | 278,953,984 B | 46,972,928 B | Instrumented snapshots of successive compiler revisions |
| String-loop fixture, 4,096 condition iterations and 8,192 collection iterations | 410,386,432 B | 5,488,640 B | Same output, including retained aliases |
| Linux ARM64 image importing the HTTP client and using only IP formatting | 154,332 B | 18,704 B | Full inventory versus default reachability |
| Linux ARM64 HTTP client test executable | 156,897 B | 96,278 B | Full inventory versus default reachability |

The [memory report](../std/platform/memory.en) samples the process high-water mark through [Linux getrusage](https://man7.org/linux/man-pages/man2/getrusage.2.html) or [Darwin getrusage](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_resource.c) and normalizes it to bytes. The active heap count excludes the entry stack. The sample occurs before allocation of its own response. [A test](../tests/memory-report.en) measured zero initial heap mappings, then 2,113,536 mapped bytes for a 2 MiB string on macOS. The program and `/usr/bin/time -l` both reported 3,260,416 peak resident bytes on that run. Linux may delay accounting on short-lived programs.

A later compiler rebuilt itself twice for each Linux architecture inside a 448 MiB LinuxKit guest. Linux ARM64 ran under hardware virtualization and x86-64 under user-mode emulation. The guest allocation is a test setting shared by the OS, compiler, solver and emulator.

## Reproduction

```sh
make test-memory
bin/enoch build bench/kernels/footprint.en -o build/footprint
bin/enoch build tests/loop-storage.en -o build/loop-storage
bin/enoch build examples/hello.en --target linux-amd64 -o build/hello-x86
bin/enoch build examples/hello.en --target linux-arm64 -o build/hello-arm
wc -c build/hello-x86 build/hello-arm
```

On a native macOS host, run `/usr/bin/time -l build/loop-storage`. On Linux, read process accounting while the arithmetic program is alive.

```sh
build/footprint &
pid=$!
grep -E '^(VmSize|VmPeak|VmStk|VmData):' "/proc/$pid/status"
grep -E '^(Rss|Pss):' "/proc/$pid/smaps_rollup"
wait "$pid"
build/proof-check/memory/probe --proc 8192
build/proof-check/memory/probe --proc-regions 8192
```

Run application binaries directly. Timing `enoch run` also measures the compiler, proof solver, image writer and process launcher.
