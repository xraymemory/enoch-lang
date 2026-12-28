# Compiler coverage in Enoch

Run `bin/enochc coverage FILE` to require that the closed tests of a program enter every routine and take both outcomes of every decision in its body. A missing entry or outcome makes this command fail. For a small complete example, try `bin/enochc coverage tests/coverage.en`.

A compiler needs extra evidence because its entry point, file operations and solver calls are unavailable to closed tests. The coverage tools keep the ordinary closed-test total visible even when a separate experiment reaches one of those routines. Coverage measures execution. The proof checker still has to discharge the contracts and the closed tests still have to pass.

## Reproduce a campaign

Use the repository root, a compiler built from the source revision under measurement and a fresh private directory. The tools themselves are Enoch programs. The compiler's normal solver must be available. The shell expands the list of test files. The Enoch runner verifies the source, runs the cases, validates their maps and merges the results.

```sh
cc=bin/enochc
work=build/coverage-local
mkdir -p "$work/run"
"$cc" build tools/coverage.en -o "$work/cov"
"$cc" build tools/coverage-run.en -o "$work/run-suite"
"$cc" build tools/coverage_native.en -o "$work/native"
"$cc" build tools/world.en -o "$work/world"
"$work/run-suite" "$cc" "$work/cov" bootstrap/main.en "$work/run" \
  tests/closed/*.en --exercise "$work/native" "$work/world"
```

Omit `--exercise` and its two paths for a closed-test campaign including the separately labeled larger-budget fixtures. Add `--strict` to return failure after writing the audit when any ordinary closed entry or decision outcome remains missing. An audit succeeds only when all requested producers and tests succeed and all the maps are valid. The integrated runner normally exits successfully with an incomplete percentage so that the caller can examine the data.

The destination is a disposable directory. The native producer creates and replaces several executables, test sources, proof scripts and bitmaps there. Its tests of `run`, `-e` and direct invocation also create the compiler's ordinary content-addressed `build/run-*` images. Use one directory per campaign and keep the sources fixed until the campaign completes.

| Output in the run directory | Meaning |
| --- | --- |
| `summary.txt` | Entry and decision totals for each requested channel and the deduplicated unions |
| `manifest.tsv` | Channel, actual bitmap path and input or producer for this run |
| `closed.tsv` | Every miss in the strict closed-test total |
| `combined.tsv` | Every miss after the requested channels are combined |
| `base.hits`, `closed-N.hits` | Tests in the source closure and ordinary supplemental tests |
| `extended-N.hits` | Tests run with a larger explicit budget |
| `world.hits`, `native.hits` | Validated, separate external evidence produced by `--exercise` |
| `*.hits.id` | Channel, source-tree identity and exact sparse copy of the bitmap |

The gap files have no header. Each row gives the declaring function, byte offset in its original source file, construct and missing outcome. An absent entry uses `function` and `unentered`. A single decision can occupy two rows. Byte offsets are local to the declaring module. Look up the function before using the offset.

The runner begins by marking the summary and manifest incomplete. It rejects duplicate input paths, unreadable or empty files, malformed declarations, wrong test expectations, failed reductions, changed test contents during a trace and incompatible maps. Each invocation uses an explicit list of outputs. Leftover numbered maps from an earlier campaign are never added automatically. The runner rechecks the contents of every shard before publishing the report.

The world, reachability and finite-domain tools independently require the same source checks as `enochc verify`. They use [grouped verification](../bootstrap/stream.en) so a large import closure can exceed the capacity of a single solver script. The compiler checks every declaration group against the same annotated tree, then runs the tree's closed tests. A failed group prevents the scenario or analysis from publishing evidence.

### Locate outcomes by source

[The file report](../tools/coverage-files.en) checks the manifest, sidecars and saved totals, then assigns each decision to the module that supplied its syntax nodes. It includes every imported file. A module with no executable declarations has a row of zeroes.

```sh
"$cc" build tools/coverage-files.en -o "$work/files"
"$work/files" bootstrap/main.en "$work/run" > "$work/by-file.tsv"
"$work/files" bootstrap/main.en "$work/run" --gaps > "$work/site-gaps.tsv"
```

The file totals give the ordinary closed count, combined count and full denominator for functions and outcomes separately. `--gaps` prints each ordinary miss with its exact slot, owning file, declaration, source-local byte offset, decision type, missing outcome, combined status and a short source excerpt. The arrow marks the reported offset. Expanded declarations can share source offsets. Use the slot key, which also appears in the evidence report, to distinguish them.

The integrity regression exercises rejection with small real programs. It deliberately leaves its own private directory marked incomplete after a rejected test. Use a fresh directory for every run.

```sh
mkdir -p "$work/guards"
"$cc" build tools/coverage-gate.en -o "$work/gate"
"$cc" build tools/coverage_finite.en -o "$work/finite"
"$cc" build tools/coverage_reach.en -o "$work/reach"
"$cc" build tools/coverage_evidence.en -o "$work/evidence"
"$cc" build tools/coverage-check.en -o "$work/check-maps"
"$work/check-maps" "$cc" "$work/cov" "$work/run-suite" "$work/guards" \
  "$work/gate" "$work/finite" "$work/reach" "$work/evidence"
```

## Prevent regressions

The [regression gate](../tools/coverage-gate.en) reconstructs the reports from the manifest and validated maps. Use `create` once on a reviewed run. Use `check` on later runs of the **same loaded source tree**. The optional `advance` operation applies the same checks, then atomically replaces the baseline with the accepted run.

```sh
"$work/gate" create bootstrap/main.en "$work/run" "$work/compiler.gate"
"$work/gate" check bootstrap/main.en "$work/run" "$work/compiler.gate"
"$work/gate" advance bootstrap/main.en "$work/run" "$work/compiler.gate"
```

The gate compares each individual slot, including decisions with equal source offsets. Gains never offset losses. Ordinary closed, extended, closed plus extended, world, native and combined results each have their own comparison. Removing a previously measured channel fails. Adding a new channel is allowed. On loss the tool prints per-channel counts and up to eight example entries per channel, including slot IDs.

The single baseline file contains the tree identity, length-delimited bitmaps and a checksum. Missing or inconsistent source, sidecars, manifest, summary or gap files stop the update. A changed tree requires a new reviewed baseline path because node numbers can move. Use a single writer. The final pre-save reread detects an intervening update but does not lock the filesystem. This gate prevents loss of measured execution. Use `--strict` on the campaign for an absolute completeness requirement.

## Accounting rules

[The production coverage walker](../bootstrap/coverage.en) defines the denominator. Each `fn`, `spec` and `gen` contributes one entry. Each `if`, ternary choice, `&&`, `||`, `for` and collection or generator loop contributes two outcomes.

* Short-circuit sites record the value of the left operand. Calls on the right count only when evaluated.
* A loop records entry when the guard succeeds or an item is delivered. It records exhaustion when the guard fails or no further item is available. Returning early does not record exhaustion.
* A routine must actually be called. Contracts, measures, invariants and test bodies supply no sites. Calls during contract evaluation remain muted. A helper that is used only by contracts still contributes its own routine and body to the denominator.
* The denominator includes unused code, effects, `main`, defensive guards, and both outcomes of every decision, including outcomes subsequently proved impossible. No result from a solver or supplementary producer can change the ordinary closed total.

### Closed

[The test fragments](../tests/closed/) contain only `test` declarations. The measurement tool parses each file, appends it without replacing or renumbering existing nodes, rechecks the merged syntax and reduces the added tests against the production routines. A shard cannot supply imports, helpers or replacements for the code being measured. The runner separately verifies the unmodified source closure. The regular per-test limit is 50,000,000 weighted reduction steps, with a 300,000,000-step aggregate budget per shard and a depth limit of 1,024. A trace that exceeds one million recorded events fails.

Each shard runs independently. All ordinary hits, including the original source's own tests, are deduplicated. Cases that feed ill-formed syntax, invalid machine packets or failing sample programs to a pure compiler function must check its refusal. Such inputs remain data. An external process is never executed by the closed evaluator.

The [table tests](../tests/closed/abi_tables.en) visit every possible high-byte start in the spell dictionary and check the terminal instruction of every runtime section on all three targets. They help explain why the decoder's defensive checks can remain untaken. These inspections do not classify any missing outcome as infeasible. The [loop tests](../tests/closed/reduce_batch.en) compare automatic reduction with an explicit continuation at the 64-iteration boundary. They check values, remaining fuel and the exact sequence of coverage events, including when a loop reassigns the original collection.

### Extended

Three files use an explicit 240,000,000-step budget per test. `machhash.en` exercises the public Mach-O producer. `machseal.en` checks the independent reader on the same layout using the recorded UUID and page digests from a real serializer run. `enum_capacity.en` checks the rejected 257th enum after the compiler compares all preceding type and variant names. The ordinary tests still check 33 distinct enums, the 32-variant limit per enum and duplicate declarations. The report shows the larger-budget hits and the union with ordinary closed hits separately.

### Native

[The native producer](../tools/coverage_native.en) builds one ordinary compiler and one instrumented compiler from the same source. Both must agree on the exit class, collected output and generated artifacts of each trial. The harness covers CLI parsing, checks, grouped solver exports, project plugins, macros, successful and rejected builds, trace builds, snapshot mode, certificate requests, attestation, direct scripts and every supported target. It exercises ordinary dependency selection and explicit `--keep-all` builds. The network and bounded-capture fixtures are compilation cases. The harness never starts their network listeners or invokes their example child commands.

Run it from the repository root so the compiler can load the real `tests/backend-*.en` fixtures. The paired executions cover generator suspension, async jobs, actor dispatch, repeated arrays, floating-point formatting, byte-pattern matching, isolated values and platform requests. Separate closed tests alter individual instructions, source annotations, continuation targets and frame offsets, then check that the affected validators reject the altered input. These tests examine the compiler's behavior when a proof fails. An actual build still requires the compiler's own successful proofs.

The producer resets the trace file before every trial. The ordinary execution must leave the marker unchanged. The traced execution must replace it with a legal map containing the real `main` entry. The [process report](../std/platform/process.en) preserves output on refusal. The pair must both exit normally with the expected status and produce identical stdout even on failure. Ordinary acceptance uses status 0 and refusal uses status 1. Selected trials also require a specific diagnostic prefix. A signal, timeout, failed launch, damaged status or unexpected exit code fails the trial. The comparison excludes stderr.

For `interpret` and `-i`, successful programs can choose an exit code. The tests compare the exact status modulo 256 and every byte of output, distinguishing an intentional status 1 from a refused program. Arguments after the source remain program arguments. Cases include a missing entry, a failed assertion or closed test, and a script attempting a native-only operation after a print. A premature display would change the required diagnostic prefix.

Two native trials exercise the suite's aggregate fuel limit using repeated, deterministic binary64 literal conversions. Eight independent tests finish successfully. The ninth must fail with a diagnostic identifying its own exhausted budget. These are compiler-command inputs, so the refusal does not introduce a failing test declaration in the measured compiler.

Embedded data trials create sibling files in the private work directory. They check that native execution and interpretation agree on binary payloads, including embedded NUL bytes. They exercise the exact 1 MiB boundary, excess total bytes even on a cache hit, the 65th distinct filename, missing data, invalid relative paths and uses from imported or inline source. A tagged macro receives its raw multiline argument without parsing the text as code.

### World

[The controlled-world producer](../tools/world.en) checks and verifies the unmodified compiler before running it in the evaluator. Its effects are supplied by an ordered tape. Every expected request must match in order, every reply must be consumed, and the return value and expected output must agree. File and process requests are keyed by path. Solver requests are keyed by the entire script. The model does not check all trailing payloads or flags of every OS call.

Ordinary solver successes use replies obtained from the real solver. Recorded failure, unknown and malformed responses exercise the compiler's diagnostic and retry logic. For direct interpretation, the tape provides only the file contents when needed and the exact proof request and reply. Successful displays must have the expected event count and byte contents, distinguishing silence, an empty printed string and embedded NULs. Other cases check a refusal or the expected prefix of a diagnostic.

The model also directly calls `driverExecute` with an ELF payload and `certBackend` with data from the real parser, checker, lowering, assembler and decoder. Negative cases present an intact image with a different checked source and check for a startup or missing-label rejection. These calls do not alter the measured compiler tree. An actual process launch is covered separately in the native channel. No simulated result authorizes a build.

[Embedded data scenarios](../tools/coverage_assets.en) supply a metadata record, the file bytes and a second metadata record. They test missing or changed metadata, symlink refusal, short reads and a repeated name that must consume just one snapshot. A file read is keyed by its sibling path. Metadata observations are keyed by `fs.lstat` and tested in order. The [closed fixtures](../tests/closed/front_assets.en) separately exercise filename and path validation, literal forms and macro expansion.

## Standalone verifier and witness coverage

Run `make evidence-coverage` to measure the witness reader and writer, effect guards, word-proof reader and closed-entry checker. Each report has its own source tree and counts the complete import closure. None of these entries or outcomes increments the compiler's totals.

The [standalone harness](../tools/coverage_witness.en) builds ordinary and traced versions of each subject. It asks the compiler to build small real executables for the supported targets, generates witnesses for each, and compares acceptance, printed bytes and emitted files between both copies. It also checks rejection of failed source proofs, mismatched images, incorrect options, damaged file seals and individually altered descriptors with a freshly computed transport checksum. No altered executable is run. The effect-guard subject separately exercises request and response validation, control flow and runtime instruction changes on all three targets.

| Output under `build/audit/` | Contents |
| --- | --- |
| `subjects/standalone-{witness,audit,effects,proof,entry}.log` | Completed trial lists and expected accept or refuse status |
| `subjects/standalone-{witness,audit,effects,proof,entry}.hits` | Native maps with corresponding `.id` sidecars |
| `reader/`, `writer/`, `effects/`, `proof/`, `entry/` | Separate manifests, summaries and gap reports |
| `{reader,writer,effects,proof,entry}-files.tsv` | Closed and combined counts by defining file |

The offline reader fixtures in [tests/closed-audit](../tests/closed-audit) decode the representation independently of the writer. The same fixtures also run against the writer's larger closure. [Writer-only tests](../tests/closed-witness) cover packet boundaries, register maps and round trips. A structurally valid container alone cannot establish a program's behavior. One test constructs a minimal return-only container, checks the decoded packets and verifies that the missing transfer to the user program is rejected.

The fourth subject, [tools/proof.en](../tools/proof.en), checks equational derivations and eligible integer functions in machine images. Its native exercises derive proofs from independent goals, extract source expressions, replay source-bound derivations, and check image proofs for all three targets. [The closed proof tests](../tests/closed-proof) evaluate individual rules on signed words, check register and stack transitions, and reject malformed receipts. The proof tool runs without a solver. Building it and verifying the test campaign still use the compiler's solver.

The fifth subject, [tools/closed.en](../tools/closed.en), checks a single declared entry computation without invoking a solver or running the program image. The native harness builds [four example programs](../examples/closed) and checks their witnessed files with exact output bytes. They exercise a nonzero exit status, an embedded NUL, recursive signed arithmetic, a loop spanning many trace batches and compact source notation. Other cases deliberately present different source, malformed descriptors, missing files and a transcript missing its final newline. [The closed-entry tests](../tests/closed-entry) also check tagged addresses, private stack regions, argument types, calls and return values, trace fuel, output limits and rejection of invalid print events. [Print-contract tests](../tests/closed/reduce_print.en) check nested emission, typed values and preservation of the output prefix. The full-image audit remains separate from a single-entry proof.

After building the tools listed in the Makefile, the following commands reproduce the native scenario logs and the fifth subject's own report. Run from the repository root with private, writable output directories.

```sh
audit=build/audit
mkdir -p "$audit/subjects" "$audit/entry"
env -i PATH=/nonexistent "$audit/standalone" "$cc" tools/witness.en tools/audit.en \
  "$audit/subjects" tests/backend-effect-guards.en tools/proof.en tools/closed.en
env -i PATH=/nonexistent "$audit/subject-run" "$cc" "$audit/subject-cov" tools/closed.en \
  "$audit/entry" tests/closed-entry/*.en tests/closed/reduce_print.en tests/closed-audit/*.en \
  --native "$audit/subjects/standalone-entry.hits"
env -i PATH=/nonexistent "$audit/subject-files" tools/closed.en "$audit/entry" > "$audit/entry-files.tsv"
```

## Independent tools

The following commands exercise each channel individually. Use a new private directory for this example.

```sh
src=bootstrap/main.en
out=build/coverage-local/parts
mkdir -p "$out"
"$cc" verify "$src"
"$work/cov" trace "$src" "$out/base.hits"
"$work/cov" trace "$src" "$out/ordinary.hits" tests/closed/cert_wire.en
"$work/cov" trace "$src" "$out/mach.hits" tests/closed/machhash.en --fuel 240000000
"$work/native" "$cc" "$src" "$out"
"$work/world" "$src" "$out/world.hits"
"$work/cov" report "$src" --audit --gaps "$out/closed.tsv" \
  --extended "$out/mach.hits" --world "$out/world.hits" \
  --native "$out/native.hits" --combined-gaps "$out/combined.tsv" \
  "$out/base.hits" "$out/ordinary.hits"
```

`cov report` without `--audit` fails for any ordinary closed miss. Use `--extended-gaps`, `--world-gaps` or `--native-gaps` for a channel's own gaps. To reuse results from trusted producers in the integrated runner, supply `--native MAP` and `--world MAP` in place of `--exercise`. The producer must have measured the same loaded tree.

A bitmap contains three bytes per AST node. Slot `3*i` records entry, `3*i+1` true and `3*i+2` false. Only 0 and 1 are legal. Slots without a corresponding site must remain zero. The tree identity is SHA-256 over the ordered syntax, including node kinds, text, source-local offsets, child references and root ID. The sidecar also stores the exact ordered occupied keys. The reader rejects a mismatched channel, stale tree, truncated map, illegal bit or altered set of occupied keys. The sidecar provides consistency checking. It does not authenticate the producer or bind a particular test file to the map. Regenerate evidence from a trusted source snapshot.

`cov stamp SOURCE MAP` and `cov stamp-world SOURCE MAP` attach a sidecar to a raw native or world map from a trusted, fresh run. Neither command can create a closed or extended sidecar. The bundled producers already issue their own sidecars.

## Distinguish misses from infeasible outcomes

[The limits tool](../tools/coverage_limits.en) computes a necessary upper bound from the checker’s effect propagation and the prohibition on calling `main` from closed tests. It lists those functions and their decision counts. It makes no assumption that every remaining arm can be taken.

[The reachability tool](../tools/coverage_reach.en) diagnoses ordinary closed misses. It needs a fresh run directory containing only the current numbered files. The following example uses the first campaign above.

```sh
"$cc" build tools/coverage_limits.en -o "$work/limits"
"$cc" build tools/coverage_reach.en -o "$work/reach"
"$work/limits" bootstrap/main.en
"$work/reach" bootstrap/main.en "$work/probes" \
  "$work/run/base.hits" "$work/run"/closed-*.hits
z3 "$work/probes.smt2" | cmp - "$work/probes.expected"
```

For a single routine, put `--function NAME` immediately after the output prefix. The tool first verifies the original source. It then rechecks a private syntax copy with total, truth-preserving markers. A probe uses the original path assumptions of the declaring routine and asks if any allowed input can reach the arm. It cannot infer infeasibility from a more restrictive caller. For an outcome to be labeled `proved-infeasible`, the original checks must have their expected polarities and a separate replay retaining just those probe queries must confirm unsatisfiability. The archived SMT and expected transcript are independently replayable.

The discovery pass gives each probe 1,500 ms. The smaller replay gets 5,000 ms per probe. An unanswered query never establishes infeasibility.

`probes.tsv` adds a slot key and a classification to each gap row. `entry` and `external` denote the entry point and effectful declarations. `unentered` is a missing pure entry. `sat-model` is a candidate under the verifier's abstraction and may need further refinement before it yields a concrete test. `unknown` and `unresolved` supply no conclusion. `proved-infeasible` applies to the modeled source under its contracts and invariants. All of these rows remain misses.

## Exhaust finite input domains

The [finite-domain tool](../tools/coverage_finite.en) runs a second, independent experiment on routines with ordinary closed misses. It first verifies the unmodified module. Only closed maps for that tree are accepted.

```sh
"$work/finite" bootstrap/main.en "$work/finite-run" --cases 128 \
  "$work/run/base.hits" "$work/run"/closed-*.hits
z3 "$work/finite-run.bounds.smt2" | cmp - "$work/finite-run.bounds.expected"
```

The default limit of 128 tuples per declaration can be set to 1 through 1,024. Use `--function NAME` after the optional case limit to select one routine.

* **Finite domains** include parameterless routines, Booleans and small integer intervals. The inference pass also proposes a three-string set for some platform preconditions. The validator submits the real parameter declarations and preconditions, asks whether any legal input exists, and checks that a value outside each proposed set is impossible.
* **Comparison partitions** are a distinct class. Every read of the parameter must either compare it with a recorded constant or pass the unchanged value to an equally restricted formal parameter of an ordinary function. The scan includes contracts. It admits integer ordering and integer or byte-string equality. The validator proves that every admitted input has a representative with the same outcomes against every recorded cut. The source scan is bounded by four forwarding edges, 50,000 visited nodes and 24 distinct comparisons per argument. The bounds and the structural scan are both required.
* **Exhaustion** runs the Cartesian product, with a separate precondition check to distinguish excluded arguments from execution failures. Each admitted call receives the ordinary 50 million weighted steps and must finish with its contracts satisfied. An error, incomplete mask or missing proof prevents an absence classification. A contradiction with an already observed closed hit aborts the report.

The tool excludes `main`, effects, independent generator entries and target-dependent routines, including indirect target dependencies. Open domains and exceeded limits have their own diagnostic labels. Enumeration can supply a concrete input for a `witness`. The labels `finite-absent` and `partition-absent` identify outcomes missing after the respective exhaustive runs. They depend on the structural classifier, bound proof and evaluator. The bound replay checks the SMT portion only. They remain distinct from the path-query tool's `proved-infeasible` classification. None of these classifications adds a coverage hit.

Each row in `.domains.tsv` gives the function, mode, attempted and admitted tuple counts, and ordered slot keys. Each row in `.cases.tsv` gives the function, zero-based tuple index, typed arguments and a mask in that order. String arguments use hex bytes. `x` denotes exclusion by a precondition. The main `.tsv` adds a slot key, status and first witnessing tuple index to each ordinary gap row. A negative index means that no witnessing tuple is recorded.

## Account for every strict miss

[The evidence driver](../tools/coverage_evidence.en) runs both analyses anew and checks them against each other and every supplied trace. Use the trusted reach and finite executables built above. The `--run` option validates the campaign's manifest, maps, summary and gap files before and after the audit.

```sh
"$cc" build tools/coverage_evidence.en -o "$work/evidence"
"$work/evidence" bootstrap/main.en "$work/reach" "$work/finite" "$work/account" --run "$work/run"
```

To analyze individually generated maps, replace `--run DIR` with the map arguments of `cov report`. Include at least one closed map. Use `--extended MAP`, `--world MAP` and `--native MAP` for the other channels and omit `--audit` and gap-file options.

The driver uses up to 256 tuples per routine, replays both saved SMT transcripts, checks the key and source span of each missing slot, and rechecks the loaded source and channel hit sets before publication. It returns failure if an observed slot is labeled absent, or a path proof conflicts with a finite witness. Use the Enoch executables from this revision in a private work directory. The transcript check relies on those producers to construct the obligations and enumerate the inputs accurately.

`account.summary.txt` provides disjoint counts of entries and branch outcomes. The first row of counts, `supplementary`, represents misses reached through an extended, world or native trace. The remaining rows partition the combined misses. `path-and-domain`, `path-only` and `domain-only` distinguish a replayed path proof from exhaustion of a proved finite domain or comparison partition. `witness` identifies a candidate for a real test. The other categories preserve the path tool's uncertainty or effect classification. A SAT model alone supplies no concrete execution.

`account.tsv` has one line for each ordinary miss. Its columns are routine, byte offset, construct, outcome, original slot key, path result, enumeration result, witness index, extended bit, world bit, native bit and disjoint category. The raw analyses use the `account.path` and `account.finite` prefixes. This diagnostic writes no hit bits and grants no credit toward either reported coverage total.

## Native memory regressions

These programs exercise allocation and read paths independently of source coverage.

```sh
mkdir -p "$work/memory"
"$cc" build tests/memory.en -o "$work/memory/driver"
"$cc" build tests/memory-probe.en -o "$work/memory/probe"
"$cc" build tests/memory-tiny.en -o "$work/memory/tiny"
"$cc" build tests/memory-limits.en -o "$work/memory/limits"
"$work/memory/driver" "$work/memory/probe" "$work/memory/tiny" "$work/memory"
"$work/memory/limits" "$work/memory/limits" "$work/memory"
```

The driver checks byte-for-byte results across allocation boundaries, stale vector prefixes, record snapshots, binary64 values, nested scalar regions, suspension, tasks, and binary reads and child captures up to 1,048,593 bytes. Two separate scenarios each allocate 384 MiB cumulatively. The first allocates temporary storage inside a scalar function. The second allocates in condition loops, finite loops and loop guards. It also checks that values deliberately saved across iterations are still readable. The limits program additionally checks the 32 MiB boundary, rejection one byte above it, recovery, and 2,049 different live-prefix sizes. These commands replace `memory-io.bin` and `memory-limit.bin` in the private directory.

On Linux, `"$work/memory/probe" --proc` prints `VmSize`, `VmRSS`, `VmPeak` and `VmHWM` before warm-up, after warm-up and after the scalar scratch loop. Use `--proc-regions` for the loop-local case. An optional nonnegative argument sets a maximum growth in KiB for virtual size and RSS after warm-up. The loop-local check applies that allowance to peak counters too. The test fails if the process counters are unavailable.
