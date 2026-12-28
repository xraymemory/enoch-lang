# Parallel proof checking

By default Enoch starts **one solver at a time**. A large verification can use two, three or four independent Z3 processes. Pass the global flag before the command.

~~~sh
bin/enoch --jobs 3 verify bootstrap/main.en
bin/enoch -j 4 build bootstrap/main.en --require-equivalence -o build/parallel
bin/enoch --jobs 2 certificate bootstrap/main.en -o build/parallel.smt2
bin/enoch-replay build/parallel.smt2
make rebootstrap PROOF_JOBS=3
~~~

The option applies to build, trace, snapshot, verification, coverage, expansion, run, interpretation, certificate and attestation requests. Options after a script's filename stay application arguments. Each proof request can still use its own memory in the solver. Leave the setting at one for minimum working memory. No workers stay alive after a group completes.

## What is parallel

[The source checker](../bootstrap/stream.en) generates goals from a single annotated tree. Source windows contain up to 32 units. Machine windows contain up to 24 eligible functions. The final machine window also carries the shared runtime checks. Windows retain independent consistency queries and complete solver contexts. The compiler can send adjacent windows to separate processes. The source and machine gates still run in order, including all declared tests and complete machine coverage.

The parent reads the replies in the same order as the original requests. Each one must match its own expected transcript. A solver counterexample, missing answer, diagnostic, interrupted child or exhausted retry fails the build. Only an exact `unknown` response in an otherwise well-formed transcript can request another proof attempt. Exported replays retain the windows and retry choices in source order. Retry choices can vary with timeouts.

The [command-line regression](../tests/proof-cli.en) generates 137 arithmetic functions and an entry point. It compares the sources of both proof requests and the executable bytes with one through four workers. It also corrupts contracts in several later windows and exercises a failing closed test. An unsuccessful request must leave existing outputs unchanged.

## Request boundaries

[The dispatcher](../bootstrap/proofjobs.en) constructs one concatenation of the input scripts and an eight-byte little-endian length for each. A checked prefix array witnesses that the exact original request occupies each interval. Before calling the operating system, the dispatcher chooses serial execution for a singleton, very large reply counts or a submission over 32 MiB. Once the workers start, a failed batch is rejected.

[The native runtime](../bootstrap/sysproofbatch.en) validates the complete partition, allocates one shared 64 KiB reply slot per job and forks workers. Each worker inherits an immutable view of its own input and calls the normal solver routine. It can publish a reply of 1–65,528 bytes. The parent tracks each child by PID, retries interrupted waits, remembers failures and drains the remaining workers before releasing the mapping. Success requires all statuses to be zero and the unmap to succeed. The fixed-size staging area is requested only when multiple jobs actually launch.

## Proof boundary

[The packet checker](../bootstrap/certproofbatch.en) reconstructs requests, launch arguments, PID and payload addresses, branch predicates, result copies, waits and cleanup from the 187 decoded operations of this routine. Its [SMT obligations](../bootstrap/certproofbatchfacts.en) join the existing `io_bad` challenge for images containing the routine. [Separate laws](../bootstrap/certproofbatchlaw.en) check the framing, disjoint slot bounds and sticky failure state of the wait loop. These laws are part of the mandatory [ownership proof](ARENA-PROOF.md). The [packet tests](../tests/proof-steps.en) change 29 fields on each target and require a structural refusal or a concrete solver counterexample.

The proof assumes normal kernel semantics for mappings, fork, wait, exit and file operations, a stable environment, adequate resources, solver correctness and eventual progress of the workers. An OS process that never returns is outside this guarantee. The [runtime tests](../tests/proof-batch.en) also exercise closed standard streams, broken headers, independent answer order and recovery after a failed child.
