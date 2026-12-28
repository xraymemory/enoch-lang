# Short-lived allocation stress

[The region producer](regions.en) creates a temporary byte string 128 times. Each call returns a record containing a view of the last 128 bytes. The program keeps all 128 records and checks their contents in reverse order. Length, record order, first and last payload bytes and the final checksum must agree. [The controller](sweep.en) runs each case seven times and reports medians. It can also check one binary against the regression bounds with `--check`.

The [raw results](regions.tsv) are from a macOS ARM64 Apple M1 Pro. Timings cover the producer loop, excluding process startup and the later verification of the retained values. Peak resident bytes cover the whole child up to the sample. Active and spare bytes count mapped arena blocks separately. Neither includes the initial stack block or the executable.

| Temporary size | Original active heap | Final active heap | Final spare | Original median | Final median |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 32 KiB | 4,669,440 B | 114,688 B | 49,152 B | 728 µs | 371 µs |
| 64 KiB | 8,568,832 B | 114,688 B | 65,536 B | 1,346 µs | 1,548 µs |
| 2 MiB | 128,958,464 B | 114,688 B | 65,536 B | 41,256 µs | 40,358 µs |

The 64 KiB row shows a cost of tighter allocation. The final version maps fewer bytes and takes longer for that case. This workload measures repeated isolation with a small retained result. Live working sets and heavily shared graphs can have very different behavior.

The data contains five development variants, in the order tested.

| Recorded name | Policy |
| --- | --- |
| `original` | 1 MiB growth cap, copy whole-block suffixes from 128 KiB |
| `small` | 64 KiB growth cap with the original copy policy |
| `reserved` | Preserve a useful free tail in the parent block for the returning value |
| `correct` | Lower the whole-block threshold to 32 KiB as well |
| `spare` | Reuse one detached block of at most 64 KiB across successive copies |

The regression gate permits at most 1 MiB active across 32 blocks and at most 64 KiB cached for these inputs. These are test bounds for this specific program. No application is assigned a fixed heap budget.

```sh
mkdir -p build/memory
bin/enoch build bench/memory/regions.en -o build/memory/regions
bin/enoch build bench/memory/sweep.en -o build/memory/sweep
build/memory/sweep --check build/memory/regions
build/memory/sweep build/memory/regions
```


## Server buffers

[server.tsv](server.tsv) contains Linux ARM64 samples from two native builds of [the same Enoch application](../../tests/web-buffers.en). One worker served local clients. The earlier implementation reserved 1,114,160 bytes plus the 8,192-byte input limit per connection. The later implementation uses [shared workspaces](../../docs/MEMORY.md#tcp-server-memory) and a compact table.

Read `VmSize` in `/proc/PID/status`, and `Rss` and `Anonymous` in `/proc/PID/smaps_rollup`. Count open descriptors under `/proc/PID/fd`. The listener and standard streams give four descriptors initially. Each group opens 64 additional connections. Measurements require all 68 descriptors present. The guest kernel and the clients use their own memory. Only the server process is sampled. Resident readings vary with page faults. They are observations, not a bound on other programs.

```sh
mkdir -p build/buffers
bin/enoch build tests/web-buffers.en --require-equivalence -o build/buffers/web-buffers
sh tests/web-buffers.sh build/buffers
```

The script tests 96 simultaneous tagged clients and an overlapping stress client. To reproduce the separate sampling campaign, start `web-buffers serve`, read its ephemeral port, then launch 64 instances with `MODE PORT ID DELAY_MS [BYTES]`. ID ranges from 1 through 64. The sampled run staggered each delay by `900 + (17 × ID) % 600` ms. Use `hold` for idle clients and `partial` for a one-byte prefix. Use `tag` with 16 bytes for `tag`, 17 bytes for `mapped` and `4 + (7 × ID) % 67` bytes for `mixed`. Each client checks its own reply. Wait for each group to finish before starting the next one. The `stress PORT` command sends 2,049 small frames, requests at the 16 and 64 KiB boundaries, and a pipeline of MiB-sized responses with delayed reads and an abrupt disconnect. The final sample follows a successful small request.


## Compiler and proof solver

[compiler.tsv](compiler.tsv) contains macOS ARM64 samples around two successive strict builds of the same compiler source. For each process, an OS sampler collected the resident size reported by `ps` approximately every 150 ms. The third measurement is the sum at that instant. A solver value of zero means no active Z3 child was observed at that sample. The numbers can double-count shared pages. The earlier build used compiler SHA-256 `93bb679cb133d91b0278cb827bc8c9e58713dd9a340992cacf35221038808498`. The later one used `3dd3115c8b51e6a12305f9047c89e7dbb9d7a2f49260f6f35de21eb7ccaa1bf2`. Both produced the latter image.

[solver.tsv](solver.tsv) records alternating first-phase budgets for the same 24-function machine group from [the call regression](../../tests/backend-calls.en). It used Z3 4.14.1 with a ten-second timeout per challenge. The original group has SHA-256 `bb002539f678e1cd6d4ceef2dd4d6a0d9bb574abbca47c447883f3890e4647d5`, including its trailing group delimiter. Each independent process received the same assertions, with its own exit command. The first phase attempts equality propagation. Undecided goals proceed to bit-vector expansion. The 900 ms setting returned the expected transcript in all six trials. One 300 ms run was unresolved. A timing result has no role in deciding correctness. The gate still checks every answer against the expected polarity.
