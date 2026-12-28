# From checked syntax to executable bytes

A successful `build` must pass two distinct checks. The [source verifier](VERIFICATION.md) proves the declared contracts and executes closed tests. The [native gate](../bootstrap/native.en) then checks the actual executable and requires a translation proof for **every emitted routine**. All three native targets use this path. A cached executable or a previously exported solver transcript cannot authorize another build.

## See exactly what was checked

Run these commands from the project root using the current self-hosted compiler.

~~~sh
mkdir -p build/proofs
bin/enochc build examples/proofs/machine.en --require-equivalence -o build/proofs/machine
bin/enochc certificate examples/proofs/machine.en -o build/proofs/machine.smt2
z3 build/proofs/machine.smt2
bin/enochc attest examples/proofs/machine.en --image build/proofs/machine
~~~

The replay includes the target and a digest of the checked image. Each [solver group](../bootstrap/certparts.en) starts with an expected `sat` to check consistency. It then requires one `unsat` per challenge. An SMT reset separates groups of up to 24 eligible functions. All shared runtime, storage, sequence and actor obligations stay in the final group. For example, 25 eligible functions and two shared checks require `sat`, 24 copies of `unsat`, another `sat`, then three copies of `unsat`. `attest` does a fresh verified compilation and compares **the entire file** with the supplied image. Replaying SMT alone does not read the image or repeat decoding.

`certificate` reports the eligible and total routines, then groups the eligible routines by the strongest assumption they use. The [scope report](../bootstrap/certreport.en) propagates each dependency through calls. Pure scalar proofs use word values alone. Immutable memory proofs also rely on valid input layouts or the checked literal pool. Checked runtime proofs add summaries of specific runtime procedures. Fresh storage proofs require the allocator contract for constructor writes and may include the other checks. Each excluded routine has a reason, which may identify an excluded callee.

Native execution, emission and attestation require complete coverage by default. Any unsupported declaration in the source inventory blocks those operations, including an unused one. Only a diagnostic `certificate` request may describe a partial inventory. Such a report cannot authorize an image, and export of an empty semantic replay fails. ARM actor specializations have a separate obligation in addition to the proof of the ordinary receiver. Use `--target darwin-arm64`, `--target linux-arm64` or `--target linux-amd64` consistently when cross-building and attesting.

The source verifier always processes the original declaration inventory and closed tests. By default the [linker](../bootstrap/linksource.en) can remove unused declarations and test-only literals after verification. The surviving nodes keep their original IDs, fields, arguments, direct calls and callbacks. A failed closure audit retains the complete tree. The certificate reports both the original and emitted counts, and the exported replay covers the emitted image. With `build --require-equivalence`, the [driver](../bootstrap/main.en) additionally constructs and validates the unpruned executable **before** checking the compact image. This exercises machine paths that linking would otherwise remove.

Use `--keep-all` consistently on `build`, `certificate` and `attest` to retain the complete inventory in a single image and replay. It is also available with `trace`. Dead runtime procedures may still be removed independently. See the [isolation proof](ISOLATION.md) for the storage lifetime assumptions of `isolate(expr)`.

## Precise claim

Fix the expanded, checked syntax, the machine ABI described below and an image accepted by the verifier. For each eligible function, take any well-typed argument values with valid immutable representations and a fresh call frame. Assume the required resources and the specified meaning of the decoded machine instructions.

1. From function entry, and from each related pair of loop-head states, the source and the decoded code reach the same next cutpoint, return, or checked failure. Every reached cutpoint satisfies the relation for the next segment.
2. The two executions issue the same ordered events with the same active guards, targets and arguments. The analysis checks ordinary named calls even when the final program discards a callee's result. A pure callback pipeline is a single event with its own per-element argument and ordering proof.
3. On return, the full 64-bit word is equal. Both sides agree on normal completion versus checked failure. A reachable zero divisor, invalid binary64 truncation or invalid modeled memory access in the machine program is itself a counterexample.

A *cutpoint* denotes the logical position before a loop's next guard is evaluated. Each segment is finite after cutting the back edges. The initial-state result and the step result give an induction on every finite prefix of execution. Independently, the source proof requires termination measures for loops and recursion. The machine comparison makes no assumption that a particular postcondition is strong enough to identify the source result.

The claim concerns instruction and function behavior in the checked model. It does not promise the absence of environmental failures, identical timing, or a verified operating system. The decoder, symbolic evaluators, SMT translation and solver remain part of the trusted base. The check is a per-build translation validation, not a machine-checked metatheorem that every possible compiler invocation implements every source feature correctly.

## 1. Bind the comparison to the image

[certimage.en](../bootstrap/certimage.en) reads ELF and Mach-O fields independently of the serializers. It checks the target and entry address, the executable text mapping, read-only data mapping, permissions, extent and padding of the loadable portions. On Mach-O it also checks the import-free command layout, code directory, page digests and UUID against the real mapped bytes. The digest implementation is shared with the signer. The extracted text and data must equal the candidate sections.

[certpackets.en](../bootstrap/certpackets.en) walks **every** operation, including uncalled routines, startup and the native runtime. It uses the proposed widths to split the extracted text. It never trusts the proposed instruction bytes. Invalid widths, truncation, an unused suffix, an invalid operand, a wrong branch destination, a missing or duplicate definition and a symbol inside an instruction all fail validation. It checks both directions of the symbol-to-definition correspondence, using the cumulative byte offset of each label. A reference must name a valid boundary. Constants must be addressed relative to the correct aligned data segment.

[The AArch64 decoder](../bootstrap/certarm.en) reads register fields, immediates, shift amounts, condition codes, instruction families and signed branch offsets. It reconstructs wide values from their halfword writes. It checks multiword operations including remainder, frame setup, comparison, floating-point transfers, and the Darwin syscall result convention. [The AMD64 decoder](../bootstrap/certx86.en) parses REX, ModRM, SIB, displacement, prefixes, immediate widths, operand direction, private temporaries, destructive aliases, division's minimum-integer path, ordered floating comparisons, and RIP-relative references. The checker accepts only the listed packets, never an arbitrary sequence that happens to end with a familiar instruction.

Successful decoding licenses the symbolic checker to use the decoded packet's corresponding operation. No byte in the packet can be skipped. Running the original assembler again and comparing the result would miss an encoder defect shared by both runs. The decoders never call the original instruction encoders or relocation writer.

For frame setup and teardown, direct jumps, calls, returns, integer memory accesses, integer comparisons, zero branches, system calls and AArch64 conditional branches and selections, a [second processor check](ISA-PROOF.md) also has to accept the actual bytes. Its independent arithmetic field reader uses the same register and condition tables as the separately replayable processor proof.

## 2. Derive independent semantic goals

Eligibility is decided from the source tree before examining machine instructions. It includes integer and boolean computation, local assignments, checked assertions, short-circuit operations, conditionals, early returns, condition loops and finite iteration over immutable collections. Supported fixed-arity named calls must stay in the accepted dependency closure. The checker computes a decreasing fixed point over candidate declarations. A self-recursive function may survive. Unsupported calls in unreachable arms still count. A rejected machine instruction or a solver failure for a selected body **cannot** demote that body to an unchecked one.

The [source side](../bootstrap/certsource.en) resolves lexical names against the original formal parameters and locals. The [machine side](../bootstrap/certmachine.en) independently reads the argument block and the decoded register and stack operations. It checks the saved return state and matching frame sizes. A machine register or stack word has no useful initial value unless provided by the ABI or the loop relation. A register that becomes undefined at a control-flow join cannot be used as an initialized value. Ordinary scalar leaf accesses must stay inside the declared frame or the supplied argument block.

All integer calculations are modeled as 64-bit bit vectors. The two sides independently encode signed order, wrapping arithmetic, truncating division, signed remainder, shifts and boolean results. The machine side expands selected operations, including 64-bit multiply-add, **zero-extending** 32-bit multiply-add, immediate masks, shifted operands and fused comparisons. Traces can include only the recognized bitmap write sequences behind `CTX+112`. The checked offsets must be in bounds, and both instrumentation scratch registers are discarded. The bitmap is assumed disjoint from application state.

The [arithmetic comparison](../bootstrap/certphase.en) can strengthen a proof by requiring agreement for every deterministic interpretation of three distinct functions for product, signed quotient and signed remainder. It selects this mode for nonlinear bounded predicates, repeated divisions, and divisions combined with loops, conditionals, assertions or multiple products. The concrete signed operations are among these interpretations. The decoder still distinguishes the operations, checks their operand order and validates the concrete instruction sequences. Zero-divisor guards remain mandatory. The replay marks declarations using this abstraction. It can conservatively reject an algebraic rewrite that needs a special property of multiplication or division.

### Binary64

The [floating-point checker](../bootstrap/certfloat.en) keeps raw 64-bit words at ABI boundaries and interprets them as IEEE binary64 inside arithmetic operations. Modules with binary64 annotations use the SMT floating-point theory together with bit vectors and uninterpreted functions. They use the `ALL` logic declaration. Other modules retain `QF_UFBV`. The arithmetic model includes addition, subtraction, multiplication, division, signed-word conversion and truncation toward zero. It assumes round-to-nearest with ties to even, masked exceptions and gradual underflow. Certificates with eligible binary64 bodies report those assumptions. Literal rounding uses the shared [decimal parser](../bootstrap/decimal.en), which remains part of the trusted front end.

Ordinary equality treats either zero as equal and every NaN as unequal. Ordered comparisons reject NaNs. `sameReal` distinguishes signed zeros and treats two NaNs as equal. Arithmetic yielding NaN may choose any NaN representation, using an arbitrary deterministic function of the operation and both raw operands. The shared `ieee_bad` query checks representation, classification and determinism under the IEEE model. Callers must agree for every deterministic result function of the selected opcode and its two ordered operand words. This covers target-specific payloads while retaining full-word agreement on the same target.

Both signed zero divisors must reach the failure edge before division. The [integer conversion guard](../bootstrap/lowerexpr.en) compares the magnitude bits with the encoding of 2⁶³ and makes one exception for exactly −2⁶³. The source and the machine safety query use the IEEE interval `[-2^63, 2^63)`. A reachable out-of-range conversion is a counterexample even when its result is discarded or the caller's source precondition rules out that argument. The [startup checker](../bootstrap/certstartup.en) also validates each linked fatal handler's diagnostic bytes, write attempt, status 70 and exit instruction. This assumes that the OS implements the selected nonreturning exit operation.

The [binary64 format checker](../bootstrap/certformatcode.en) validates the classification, exact digit scaling, seventeen-digit rounding, decimal-point placement, signed exponent and final copy into owned storage. The [input event](../bootstrap/certformatevent.en) compares the full argument word at every `str` and `print` site, including signed zero. The startup checker verifies the literal spellings of both zeros, infinities and NaN. A print must call the checked formatter and the ordinary string writer.

The [digit proofs](../bootstrap/certformatlaw.en) bound carries, normalize a carry out of the retained digits, and show that the output needs at most 24 bytes. The [`format_bad` replay](../bootstrap/certformatreplay.en) uses exact integers for the decimal-prefix carry identity and the relationship between the discarded tail and nearest-even selection. The largest coefficient times 5¹⁰⁷⁴ fits below 10⁸⁰⁰. The inequalities 2¹⁰⁷⁴ < 10³²⁴ and 2¹⁰²⁴ < 10³⁰⁹ bound the exponent field. These checks explain why the exact digits, output and saved scalar words fit disjoint intervals of the 912-byte frame. They are local proofs and a control-flow check of the formatter. Its callers compare every continuation for a shared arbitrary immutable result.

~~~sh
bin/enochc build tests/backend-floats.en --require-equivalence -o build/proofs/floats
bin/enochc build tests/backend-format.en --require-equivalence -o build/proofs/format
bin/enochc certificate tests/backend-floats.en -o build/proofs/floats.smt2
z3 build/proofs/floats.smt2
~~~

### Calls and projections

The [call model](../bootstrap/certcall.en) gives each call site an arbitrary success flag and return word. They are shared across the two sides only in conjunction with checking every call event. A mismatched static target or arity is a counterexample. Unequal guards are counterexamples. For active calls, unequal argument words are counterexamples. Register-clobber and argument-block checks apply separately. A scalar return frame with a saved arena cursor must have the recognized save and restore sequence. The hidden suffix cannot be accessed as user locals. This argument composes over a finite execution by induction over call and return steps. The source verifier separately establishes allowed call domains and decreasing recursive calls.

The [external effect model](EFFECTS.md) separately defines the observation boundary for file, process, solver, OS and network requests. The checker compares operation identity, guards, ordered operands and service handler addresses. The [runtime ABI check](../bootstrap/certabi.en) binds those summaries to the linked instruction sequences and literal table. The equivalence claim assumes the environment honors that ABI. It does not establish the correctness or availability of the OS, the network or an external solver.

For linked `write`, `readAll` and `solve` procedures, the [I/O proof](IO-PROOF.md) adds a separate `io_bad` challenge. The checker follows short transfers, storage growth and rollback, child descriptor handoff, exact wait status and reply acquisition. A writer alone incurs only write obligations.

### Task launch and join

The [task model](TASKS.md) distinguishes Linux threads, the Darwin and traced process paths, and inline execution. [Launch and join events](../bootstrap/certjobevent.en) relate each pending job to its lexical slot, typed result, evaluated arguments and callee. The [frame checker](../bootstrap/certjobmachine.en) checks flag storage and workspace extent. The `job_bad` [query](../bootstrap/certjoblaw.en) checks shared status and layout facts. The proof permits joining distinct tasks in a different order from their launch.

For untraced Linux scalar jobs, the [thread checker](../bootstrap/certthreadmachine.en) selects the launch and wait ABI from the source type and target. It validates the [decoded instructions](../bootstrap/certthreadcode.en) for signal masking, stack setup, cloning, fallback, release and cleanup. The [stack proof](../bootstrap/certthreadstack.en) checks reductions against each reachable direct-call frame. The [borrow checker](../bootstrap/certthreadborrow.en) independently requires a transitively effect-free target and the runtime must enforce copy-on-append. The `thread_bad` [query](../bootstrap/certthreadreplay.en) checks disjoint regions, frame charges, signal and publication words and the condition for release. This depends on the Linux syscall ABI, memory ordering, private allocator state and adequate resources, including sufficient stack on recursive or unresolved paths.

[Read-only field and length projections](../bootstrap/certshape.en) retain a type tag on each symbolic object reference. The source derives the requested member ordinal from the record declaration. The machine obtains an ordinal from the byte offset and must use an admitted word layout. [Element access](../bootstrap/certcollection.en) distinguishes descriptor, data-base and displaced addresses. An element load must use the correct byte or word width, respect alignment and satisfy an unsigned bounds test. Both sides read the same arbitrary immutable functions `memory_word` and `memory_element`. This model assumes valid object layouts and stable underlying storage. It does not establish correctness of allocation, physical ownership, mutation in the runtime, or construction of arbitrary objects.

An eligible borrowed string return selects a descriptor already reachable from an input, projection, literal, or earlier read-only call. The proof checks the descriptor identity as well as its type. If the routine saves an allocation cursor, its epilogue must call [the checked retain routine](../bootstrap/certborrow.en). The borrowed-case slab-chain induction assumes valid allocator blocks, a reachable saved cursor and a descriptor that predates the invocation. Under these assumptions the descriptor cannot be in a discarded suffix. Fresh strings have additional obligations below.

Records, fixed arrays and vectors may likewise be returned by identity or immutable projection. Both sides must return the same typed reference, including after a named call or conditional choice. The ordinary aggregate ABI leaves the referenced storage alive. Returning an existing record does not require a proof of its constructor. The input contract already provides that record.

### Isolated evaluation

The [isolation checker](../bootstrap/certisomachine.en) relates a source `isolate` expression to the machine's save and completion sites. Its [events](../bootstrap/certisoevent.en) include the source ID, guarded evaluation order, relative frame slot and value before relocation. The [typed copy checks](../bootstrap/certisocopy.en) distinguish scalar, string and aggregate results. [Graph correspondence](../bootstrap/certisolaw.en) follows any finite path of fields and indices through an immutable copied result. The `isolate_bad` [replay](../bootstrap/certisoreplay.en) covers aligned charges, copy bounds, budget exhaustion and the choice of which region survives. The [arena replay](ARENA-PROOF.md) checks both decoded isolation routines against the accounting and lifetime transitions. The [isolation model](ISOLATION.md) describes its allocator assumptions and fallback paths.

## 3. Check register allocation and loops

[certloop.en](../bootstrap/certloop.en) treats register allocation as an untrusted **proposal** for relating slots to machine locations. In a stack function the proposal uses the declared frame offsets. For a register-only leaf it reconstructs the allocation candidate, including hoisted constants, from the optimizer. This calculation can be wrong without making the theorem true. Each initial transfer and every back edge must actually establish the proposed equalities.

At a loop head, arbitrary source values replace the active variables. Mapped machine locations get their proposed source value or constant. All unrelated machine words are independently arbitrary. If a location is omitted, the proof must work regardless of its content. At the next boundary the checker requires equal reachability and, under reachability, equality of all related incoming words. This checks all possible loop states rather than executing a fixed number of iterations. A shared symbolic `phase` selects entry or a particular head. A single disjunction can therefore ask for a violation in any segment, including nested loops and paths returning from inside a loop.

For a rotated loop the validator requires a sole incoming latch, matching operands on the entry and latch comparisons, opposite conditions, and the exact local exit. With those checks, evaluating the entry guard at the virtual head is equivalent to taking the actual initial guard or its complementary latch. A second incoming edge, missing label, changed guard, or unsupported back edge fails validation. Other branches in a segment must be forward edges to checked labels within the same routine, or the recognized failure edge.

[Loop arena checkpoints](../bootstrap/certmark.en) on a condition loop require one save and matching restores before the latch and on loop exit. The same private stack word must be used at all three sites. The checker rejects ordinary slot accesses and call arguments overlapping the saved word, and edges that could bypass the initial save. Neither the scratch register nor the hidden word supplies an application value. A function return inside a loop must reach the normal frame cleanup.

If one outer string binding changes, a four-instruction carry packet can load the string and the mark, call `retain`, and store the preserved string back into that binding. The verifier checks the exact stack locations, the active string type and every required site. The independent source scan rejects any other reference escape. This rule depends on the relocation proof, including when the survivor is a view of a previous iteration's bytes.

For [finite collection iteration](../bootstrap/certeach.en), the evaluator saves an immutable snapshot of the collection and a cursor in addition to the outer variables. Rebinding the original variable cannot change the snapshot. The source relation checks the first cursor, element width, condition, failure guard and increment for every iteration. Nested loops carry the current outer cursor through their own cutpoints. With a collection checkpoint, rewind occurs on the back edge before increment. The exit test does no work requiring an extra rewind. A complete checked word-index packet may reuse its logical index only after the proof checks low-bit alignment and recovery of that index from the scaled machine offset.

### Generator activation, suspension and resumption

The [activation model](../bootstrap/certgenevent.en) evaluates the producer arguments once in the consumer. It records the selected declaration, instance size, ordered argument words and active guard. The [machine reader](../bootstrap/certgenpull.en) checks the allocation size, initial zero token, every argument store, and the correspondence between the called producer and the private instance. The instance starts with a resume token and a yielded word. Its remaining words hold parameters, locals and saved iteration state. An instance is never an ordinary source pointer.

The [dispatch validator](../bootstrap/certgenlayout.en) enumerates the producer's lexical yield sites. Token zero starts the body. A nonzero token must select exactly one continuation, or reach a checked trap if invalid. A yield must publish its payload and that site's token, then return one through the producer's epilogue. Its continuation is the next label. No other code-address or branch reference to that label is permitted. A bare return or fallthrough reports completion with zero.

The [state relation](../bootstrap/certgenmachine.en) maps native-frame and persistent-instance words separately. Only the persistent portion survives a yield. An induction compares each suspension as an ordered event, forgets all volatile registers and transient expression words, then continues with exactly the saved locals. This also covers a suspended producer holding an inner instance. The `generator_bad` query checks alignment, the two header words, slot separation, continuation-token uniqueness and the exhaustion bit.

Each pull is checked for a possible failure, exhaustion or another typed value. The consumer must test the status, and a payload read must refer to the instance that just yielded. Agreement on every such continuation includes the producer's actual next result. A consumer may stop on any prefix. The proof assumes fresh private instances, no external mutation during suspension, and sequential resumption by the owning consumer. An arbitrary scheduler calling the same instance concurrently is outside this model.

~~~sh
bin/enochc build tests/backend-generators.en --keep-all --require-equivalence -o build/proofs/generators
bin/enochc certificate tests/backend-generators.en --keep-all -o build/proofs/generators.smt2
z3 build/proofs/generators.smt2
~~~

## 4. Follow immutable bytes and ordered output

The [startup checker](../bootstrap/certstartup.en) follows the process entry through the runtime descriptor table and the transfer to `main`. It recomputes every user payload boundary from the source lengths before inspecting any length in the candidate file. The observed 64-bit length and all bytes must match. This covers embedded NULs and non-ASCII data. A compiled pattern occupies its checked pattern payload and cannot enter a proved expression as an ordinary source literal. Only a traced build may append a path, and the trace setup must point to that exact suffix.

Startup must allocate 24 bytes per user descriptor, copy each length and data address, clear the owner, and advance both cursors by their checked strides. An [optimized load](../bootstrap/certliteral.en) may materialize the descriptor offset or fold it into an addition. It must refer to a whole descriptor inside the checked table. The reference in the replay is keyed by the original syntax node. A user literal never becomes SMT source text.

[Byte comparisons](../bootstrap/certtext.en) use content semantics. A reference names the descriptor of an immutable sequence. The comparison model uses an arbitrary byte-range predicate and a first-match function on these references. They overapproximate the concrete interpretations. The proof requires agreement for **every** interpretation, including the concrete byte operations. It never treats descriptor-address equality as a test of string contents. Calls also have to agree on their ordered, guarded arguments, including when a result is discarded.

The shared `text_compare` obligation compares whole-string, prefix and suffix wrapper semantics on two arbitrary descriptors, including their empty and unequal-length branches. The callers must agree on the wrapper, its position, active guard and both operands. Every occurrence has its own arbitrary canonical boolean for comparing the two continuations. This checks either outcome without duplicating the wrapper arithmetic throughout the caller. A skipped wrapper, changed operand or corrupted result is still rejected. The `find` model retains the first-match term at each call.

The [runtime checks](../bootstrap/certtextcode.en) inspect every required routine, including the shared `equal` loop used by whole-string, prefix and suffix comparison. The set is derived from source events, so a stripped, unused routine need not be linked. [Enoch inductions](../bootstrap/certtextlaws.en) prove the eight-byte progression, the final byte loop, the comparison windows, and the least matching offset or absence for `find`. The [replay](../bootstrap/certtextreplay.en) independently checks that equality of a 64-bit load is equivalent to equality of all eight constituent bytes. It checks the countdown, pointer increments and access guards. For `unlittle`, the source positions each byte at its little-endian significance and the machine model shifts in bytes from high addresses down. The shared check covers arbitrary input descriptors, widths and offsets. Each caller must supply equal inputs before it can use a common arbitrary word for the result.

The event stream includes `print` of strings, booleans, signed integers and binary64 values alongside user calls. A changed argument, type, order or execution guard is a counterexample even when both executions return zero. [Output checks](../bootstrap/certprint.en) cover the boolean slots, the decimal formatter and view, the byte and line-feed write attempts, short writes, interruption retry and return conventions. [Arithmetic proofs](../bootstrap/certdecimal.en) establish the digit recurrence and the 20-byte bound, including the minimum signed integer. Actual delivery requires successful OS writes. The specified zero result does not imply the output device accepted the bytes.

### Compiled byte patterns

For `matches(pattern, subject)`, the [pattern checker](../bootstrap/certpattern.en) starts from the literal's parsed Thompson operations. It computes the reflexive transitive closure of epsilon edges by Warshall's recurrence over four-word bit sets, then keeps consuming and accepting positions. It evaluates the byte classes directly for every value from 0 through 255. This pass is independent of the production subset constructor, its work queue, interval compression and table serializer. The [pattern parser and Thompson translation](../bootstrap/regex.md) remain trusted.

Row zero must represent the starting closure, and row one represents the empty sink. A newly discovered row is assigned its expected set of positions. Every later reference to that row must give the same set. The checker verifies every acceptance flag and every one of the 256 transitions in every row. Every destination must be in range and all rows must be accounted for. By induction over input prefixes, following the checked table gives the same acceptance result as stepping the parsed automaton.

The [machine check](../bootstrap/certmatchmachine.en) requires the exact pattern descriptor, verifies table and subject loads, and accepts the ordinary and register-promoted traversals. It checks the two-byte lookup, 513-byte row stride, destination guard, cursor and countdown, final acceptance byte and private branch targets. The [`match_bad` obligation](../bootstrap/certmatchreplay.en) covers bit membership, scaled row and byte addresses, the unsigned destination test and cursor progression. Each call must consume the same subject under the same guard. The comparison after the final byte load is checked as ordinary machine code.

[Byte creation](../bootstrap/certstringcode.en) checks string concatenation, slicing, ASCII lowercase, space/tab trimming, `byte`, `little` and `str` for integer, boolean and string inputs. [Byte-position proofs](../bootstrap/certstringlaw.en) track an arbitrary output byte through whole-word copies and the tail. The `made_bad` query covers the exact concatenation overflow rule for arbitrary valid lengths, slice and byte domains, lowercase bounds, byte order and retention alignment. Each concatenation compares both arguments **before** its status and checks the rest of the function for either common outcome. The solver never needs to assume a particular concatenation succeeds.

The slice summary uses the signed source guard on both sides only after checking the runtime branch sequence. A compulsory `made_slice` equivalence in `made_bad` proves the decoded pair of unsigned comparisons implements `0 <= low <= high <= length` for every permitted length and all 64-bit endpoints.

[String relocation](../bootstrap/certrelocate.en) additionally checks empty results, views of older storage, and newly allocated backing bytes. The checked scan identifies the saved block. A forward copy within one block starts at or below the input, while a higher destination must be disjoint. The new descriptor lies after the payload. The checker follows the links used to release intervening blocks and preserve the marked ancestor. References in the replay are logical values, so relocation need not preserve a numeric address. The proof assumes valid disjoint allocations, correct prior-block links, successful reservation and release, and no live payload crossing a saved allocation boundary.

### Process input, decimal conversion and joining

The [argument model](../bootstrap/certinputevent.en) assumes the OS supplies a program slot, up to 2,147,483,647 application arguments, and an immutable pointer array. Each argument must point to a finite, readable NUL-terminated byte sequence of representable length. Empty arguments and non-UTF-8 bytes are valid. The `certificate` report prints this process assumption if an eligible function reads arguments. The [instruction checks](../bootstrap/certinputcode.en) cover the initial count and pointer slots, the inline count adjustment, index guards, pointer stride, terminator scan and construction of `argv()`. The model never chooses particular argument contents.

`argc()` excludes the program slot. `arg(i)` reads only indices from one through `argc()`. Zero, negative indices and indices above the count return the empty string. The `input_bad` replay compares the machine's unsigned guard with this signed domain and checks the `8*i - 8` destination offset for `argv()[i-1]`. [Inductions](../bootstrap/certinputlaw.en) cover a first-NUL scan and an arbitrary destination slot. The `target()` check validates both its descriptor reference and the target name embedded in the image.

`number(text, fallback)` consumes the entire string as an optional minus sign and nonempty ASCII decimal digits. The checked scanner keeps a nonpositive accumulator to admit the most negative signed word. Its digit-step and inverse proofs cover both overflow cutoffs. Empty, malformed or overflowing input selects the supplied fallback.

For [`join`](../bootstrap/certjoincode.en), the first traversal measures every piece and the second writes separators only between pieces. [Cursor and byte proofs](../bootstrap/certjoinlaw.en) relate their totals and track an arbitrary byte through a copy. Empty input and totals above 2,147,483,647 give an empty result. Joining a fresh `scatterS` fill with no updates may use repeated doubling. The checker recognizes this source shape independently and validates the total, initial period, disjoint prefix copies and clipped last copy. As with other summarized calls, both executions must agree on the ordered arguments before they receive a common arbitrary result.

These checks assume immutable, valid descriptors and readable byte ranges, non-wrapping mapped addresses, and successful fresh allocations with the documented register preservation. The checks cover the exercised runtime instructions. They do not verify the operating system, external file descriptors or the allocator's complete implementation.

~~~sh
bin/enochc build examples/hello.en --require-equivalence -o build/proofs/hello
bin/enochc build tests/backend-bytes.en --require-equivalence -o build/proofs/bytes
bin/enochc build tests/backend-borrowed.en --require-equivalence -o build/proofs/borrowed
bin/enochc build tests/backend-strings.en --require-equivalence -o build/proofs/strings
bin/enochc build tests/backend-arguments.en --require-equivalence -o build/proofs/arguments
bin/enochc build tests/backend-patterns.en --require-equivalence -o build/proofs/patterns
bin/enochc build tests/backend-aggregates.en --require-equivalence -o build/proofs/aggregates
bin/enochc certificate tests/backend-bytes.en -o build/proofs/bytes.smt2
z3 build/proofs/bytes.smt2
~~~

## 5. Check freshly constructed objects

The [constructor model](../bootstrap/certpackevent.en) extends the call trace with a guarded materialization event. The source supplies its nominal type and field order. The [machine checker](../bootstrap/certpackmachine.en) must independently recover the allocation extent and every value from the actual registers, caller-owned frame words, literals and projections. A label cannot split a materialization, and an ordinary field store cannot target an older object. The event guard, type, number of fields and all payload words must agree, even for an object whose result is discarded.

The fragment includes direct records, fixed-array literals and chains of up to 32 pushes onto a fresh vector. Empty vectors refer to the checked zero-length, zero-owner descriptor. A statically packed vector's header contains its length, its data address and a zero owner, followed by consecutive element words. A singleton vector embedded directly in a record must have the same layout in a disjoint suffix of that allocation.

Each corresponding event receives a common logical reference. No constraint identifying arbitrary symbolic reads with the event payload is supplied to the solver. The stronger comparison must hold for the concrete interpretations too. The [constructor layout checks](../bootstrap/certpackproof.en) and the store checks establish consecutive, initialized words with the right values.

Whenever the executable contains allocation or reservation code, the [arena check](ARENA-PROOF.md) adds a separate `heap_bad` challenge. It interprets the decoded register operations and checks branch conditions, memory addresses, values, cached-block reuse, allocation growth, kernel requests and the return convention. This includes string return, isolation, `memoryUsage()` and `memoryTrim()` whenever linked. The [ownership proof](../bootstrap/certarenaownership.en) separately establishes active-chain preservation and non-overlap of an arbitrary live interval under its stated hypotheses. Fresh OS mappings, valid incoming objects and sufficient resources remain assumptions.

If the loop allocator rewinds storage, [the escape check](../bootstrap/certpackregion.en) rejects a new reference in an outer binding except for the checked string survivor. It excludes suspended producer activation, launch, await and yield from the marked body. The pruning proof establishes that a word survives a rewind only when it belongs to a live lexical slot. A directly returned aggregate uses the ordinary unrewound return convention. The `pack_bad` replay query checks the arithmetic behind allocation alignment, slot separation and descriptor extent.

[Dynamic vector operations](../bootstrap/certvectorcode.en) have their own checked calling conventions. `setAt` requires a fresh copy and a single in-range replacement. A vector slice preserves its interval in the backing storage, with no append owner. For `push`, the runtime can reuse the backing store only at the current published length, with spare capacity and an unprotected process context. Otherwise it must copy. This also covers the outer pushes of chains longer than 32. The [storage replay](../bootstrap/certarenastorage.en) checks the actual descriptor, owner, frontier, copy and element addresses as part of `heap_bad`. The [sharing induction](../bootstrap/certarenashare.en) follows a watched slot through nested marks and rewinds. If its supporting region is released, an older alias cannot reuse that slot or copy a prefix reaching it.

The [scatter checker](../bootstrap/certscatter.en) inspects both `scatterI` and `scatterS`. It checks the requested size, complete default fill, paired traversal, unsigned key test, word addressing and ordered replacement. Counts outside `0..2147483647` produce the empty vector. [An induction](../bootstrap/certscatterlaw.en) follows an arbitrary destination through exactly the shorter input length and identifies the **last** matching key, or the initial value if there is no match. A string element is an immutable descriptor word. The `scatter_good` conjunct of `input_bad` separately compares the signed and unsigned domains and checks that a valid index survives address scaling.

The [alias proof](../bootstrap/certvectorlaw.en) assumes every live descriptor or view sharing an append owner ends at or before its published frontier. A reused store begins after every older readable prefix. A stale prefix or ownerless view therefore cannot mutate an existing element. The proof checks an arbitrary observed index against each source operation. The `vector_bad` replay checks the machine's unsigned guards against the source's signed domains.

For [nested assignment](../bootstrap/certfieldmachine.en), the source walks from the local binding to the selected field or fixed-array element and evaluates each index once, before the right hand side. The [update events](../bootstrap/certfieldevent.en) rebuild the path from the innermost object outwards. The target must copy exactly the old record's field words into fresh storage and replace the designated ordinal, or use checked array replacement at the saved index. Each event compares the previous typed container, index where applicable, and replacement. Older aliases retain their original values.

~~~sh
bin/enochc build tests/backend-storage.en --require-equivalence -o build/proofs/storage
bin/enochc build tests/backend-vectors.en --require-equivalence -o build/proofs/vectors
bin/enochc build tests/backend-iteration.en --require-equivalence -o build/proofs/iteration
bin/enochc build tests/backend-updates.en --require-equivalence -o build/proofs/updates
bin/enochc certificate tests/backend-storage.en -o build/proofs/storage.smt2
z3 build/proofs/storage.smt2
~~~

## 6. Check reductions and bounded predicates

`sum` and `product` may consume a byte string, fixed array, vector or `indices(n)` directly. The [register loop](../bootstrap/lowerseq.en) evaluates the operand once. The [decoder-side check](../bootstrap/certseq.en) verifies the operation, neutral element, count guard, load width, stride, latch and every reference to an interior label. Empty input reaches the neutral result without loading a payload byte. A range must pass its checked count guard.

The [induction](../bootstrap/certseqlaw.en) relates an arbitrary source index and accumulator to the remaining count, physical cursor and result word. It proves the one-element step and iterates that relation through termination with 64-bit wrapping arithmetic. The replay checks the operand and guard, includes the `fold_bad` cursor and bounds queries, and compares the continuation for every shared reduction result. In particular it includes the concrete result determined by the induction.

The [collection checker](../bootstrap/certcollect.en) recognizes direct `indices`, `reversed` and maps of `square` or `cube`, including range inputs. It checks the `newV` header, the owner and capacity words, bounds checks and the complete load/transform/store loop. Reversal walks backwards through the input while writing forwards. [Per-element induction](../bootstrap/certcollectlaw.en) allows an arbitrary observation index, including zero-length output. Unary power maps feeding a direct reduction may fuse into its loop. The checker reconstructs the order of the powers from the source and verifies every multiply.

Materializing a vector of length `n` needs `40 + 8*n` bytes. The arithmetic proof covers every permitted index. The allocator rejects a single request over 4 GiB, which permits at most 536,870,907 elements for this layout. Success also depends on available memory. [Startup](MEMORY.md) uses a 1 KiB stack arena. A direct reduction of a range avoids the vector allocation.

For `map`, `filter`, `fold`, `scan` and `zipWith`, every named callback must be a checked specification in the admitted call closure. The [source traversal](../bootstrap/certstreamshape.en) reconstructs the seed, collections and ordered transformations. The [decoded traversal](../bootstrap/certstreamcode.en) must use the corresponding function addresses, argument slots, element widths, length guards, rejection edges, result slots and loop latch. The caller must evaluate the inputs and seed in the specified order. Each callback receives its arguments in order, including accumulator first for `fold` and `scan`. `zipWith` stops at the smaller input length.

The [simulation](../bootstrap/certstreamlaw.en) uses an arbitrary common answer for each matched invocation. It tracks the accumulator, output cursor and any chosen output slot. A rejected predicate skips later stages for that element. The order of retained elements is stable. Pure map and filter stages fused into a reduction may interleave work on consecutive elements. Equivalence here is of their resulting values, success status and observable effects. The proof does not require allocating intermediate collections or preserving the order of unobservable work across different elements.

The [filter storage check](../bootstrap/certstreamstorage.en) recognizes the private append and copy routines, including capacity checks, the owner frontier and the path that must copy when the context is protected. Its induction covers the number of bytes copied and the append position. Vector storage must stay live across callbacks. A failed allocation is outside the successful-execution theorem.

When both bounds of `all` or `any` are integer literals and the lower bound is at least the upper bound, the predicate has no evaluations. The verifier independently recognizes this case and checks the neutral boolean. It also covers the zero-trip binders used by the enum expander. The proof starts at the expanded core tree, with enum constructors treated as typed aggregate writes.

For other bounds, [local induction](../bootstrap/certquant.en) evaluates the lower and upper expressions in order and relates the initial cursor, limit and neutral truth value. The step uses an arbitrary signed cursor and an arbitrary canonical boolean under the enclosing path. It checks the predicate, its calls, the logical conjunction or disjunction, and the increment even after the accumulator has reached a decisive value. A signed cursor below its upper bound always advances without overflow. The proof splits the rank at zero, including the interval from the minimum to the maximum signed word.

The [machine relation](../bootstrap/certquantmachine.en) checks a single guarded exit and forbids jumps into the predicate body. The ordinary loop proof covers rotated guards and promoted locals here as well. An earlier operand of the enclosing expression may remain in a temporary register or caller-owned stack word. The checker preserves such an operand only if no instruction in the decoded loop can overwrite it. Every call invalidates volatile register preservation. The continuation must agree for any related exit accumulator. Nested `all` and `any` have separate cursors and induction obligations.

~~~sh
bin/enochc build tests/backend-reductions.en --require-equivalence -o build/proofs/reductions
bin/enochc build tests/backend-collections.en --require-equivalence -o build/proofs/collections
bin/enochc build tests/backend-callbacks.en --require-equivalence -o build/proofs/callbacks
bin/enochc build tests/backend-bounds.en --require-equivalence -o build/proofs/bounds
bin/enochc build examples/enums/division.en --require-equivalence -o build/proofs/division
~~~

## 7. Validate actor dispatch and AArch64 batches

The [actor dispatch event](../bootstrap/certactorevent.en) checks the receiver and all five arguments before allowing a common success bit and result. The [machine checker](../bootstrap/certactormachine.en) validates the callback address and selected scheduling path. [Accounting proofs](../bootstrap/certactorlaw.en) track disjoint output slots, stable commit order, queue bounds, overflow precedence and the epoch switch. The [actor laws](ACTOR-LAWS.md) describe the scheduler assumptions.

The native runtime can process an entire queue with a register-only receiver when each successful turn has action zero and exactly one reply. The [selection checker](../bootstrap/certbatch.en) walks source call sites, checks the ordinary callback at each native dispatch, and ties every optional batch address to that same declaration. Traced and x86 builds use the ordinary path. In the ARM fallback case the optional callback must be zero. An emitted specialization always requires a proof, including one emitted for a checked test. Failure to prove a selected kernel fails the build.

The [source evaluator](../bootstrap/certbatchsource.en) reconstructs the receiver prefix, inlined helper calls and terminal `Turn` from lexical bindings. It interprets the five proposed words in source evaluation order. When a helper contains a loop, values of earlier operands and arguments remain live at its cutpoints. A proposed alias of two live bindings requires equality on entry and on every back edge.

The [machine evaluator](../bootstrap/certbatchmachine.en) reads the admitted scalar instructions from the executable's decoded packets. It starts with arbitrary state, actor ID, actor count and incoming sender, tag and value. The input destination equals the actor ID. The [kernel shape check](../bootstrap/certbatchshape.en) recognizes both copies of the code, checks the private label translation, and forbids calls, stack access, syscalls and arbitrary memory effects inside the scalar body. A proof compares the proposed state, both reply guards and each of the four committed envelope fields. An in-place store can disappear only when the old field is already equal. The other-bank path must write all four fields. Equality of the copies' arithmetic is only one structural requirement. Matching mutations in both copies still have to prove equality to source semantics.

The ARM selector [computes liveness separately at each edge](../bootstrap/flatflow.en), [replaces small pure diamonds by conditional selects](../bootstrap/flatchoice.en) and [combines independent adjacent field accesses](../bootstrap/flatpair.en). The decoder reads the comparison and both alternatives of each `CMP`/`CSEL` packet. The proof interprets the selected value as a conditional term. An omitted sender or destination guard requires proof that the proposed field equals the already validated actor ID. Every `LDP` or `STP` accounts for two consecutive 64-bit words. No atomicity of the pair is assumed. The destination slots must remain private until the barrier.

The [schedule checks](../bootstrap/certbatchschedule.en) recognize input validation, the initial shared layout, selection, stable inbox copy, descriptor construction and round advancement. Only one to four requested workers may take the specialized path. Active lanes number `min(workers, actors)`. A lane owns the half-open interval between two consecutive floor divisions of the actor count. A single actor with multiple requested workers has one active lane and still needs two banks. The in-place path requires zero delta and complete ownership.

The [geometry proofs](../bootstrap/certbatchlaws.en) bound the entire mapping, derive both bank offsets and prove that the lane boundaries are strictly increasing, adjacent and span every actor. Every selected replay additionally checks `q_bad` for arbitrary indices and 64-bit bank addresses. It covers the unsigned input checks, signed ownership comparisons, reply validation, slot separation, cursor termination and reversing the bank delta. A queue element at index `i` always writes at index `i` in the destination bank. Multiple lanes can therefore reply to the same actor without competing for a queue slot. Repeated visits to one state cell stay in the same lane and follow input order.

The [pure scheduling model](../std/actorbatch.en) separately proves prefix agreement with the serial state fold, disjoint lane writes, stable merge, bank swapping and report accounting. The translation claim is conditional on valid non-wrapping shared mappings, the runtime ABI, successful worker creation, exactly one invocation per active lane per round and a barrier that makes all committed writes visible before the next round. It does not prove OS process, socket, polling, or failure-recovery behavior.

~~~sh
bin/enochc certificate bench/versus/actors.en --target darwin-arm64 -o build/proofs/actors.smt2
z3 build/proofs/actors.smt2
bin/enochc verify std/actorbatch.en
~~~

Each selected kernel has a `; checked ARM batch` comment in the replay. A repeated call to one receiver shares its kernel proof.

## 8. Replay, mutations and limits

The [gate](../bootstrap/cert.en) emits shared definitions and [isolated challenges](../bootstrap/certgate.en). Each query adds its own assertion to a group and removes it before the next query. Generated identifiers are compiler ordinals. Raw user text cannot become solver commands. The checker derives the expected number, order and polarity of responses from the eligible declaration count and obligation list, independently of the serialized script. It accepts only a successful, exact transcript, including every group’s initial consistency check. A counterexample, unresolved timeout, unknown answer, extra line, failure status or resource limit blocks emission. No caller-supplied proof file is an input to the decision.

The compiler submits each group to a fresh solver process. A well-formed response containing only the required answers and one or more `unknown` entries permits a single retry of that group at a longer timeout. The export records the timeout used by each accepted group. [CLI diagnostics](../bootstrap/certfailure.en) distinguish a counterexample, a terminal unknown, a failed solver and malformed replies. The checker derives a failing routine's name from its position in the checked source order. Runtime checks are identified by their shared obligation number.

~~~sh
bin/enochc build tests/backend-packets.en -o build/proofs/packets
build/proofs/packets
bin/enochc build tests/backend-proof.en -o build/proofs/semantics
build/proofs/semantics
bin/enochc build tests/backend-batch.en -o build/proofs/batches
build/proofs/batches
bin/enochc build tests/backend-text.en -o build/proofs/text
build/proofs/text
bin/enochc build tests/backend-packing.en -o build/proofs/packing
build/proofs/packing
bin/enochc build tests/backend-fold.en -o build/proofs/fold
build/proofs/fold
~~~

[Packet controls](../tests/backend-packets.en) traverse full runtime images on all targets and flip individual bits of representative encodings. [Semantic controls](../tests/backend-proof.en) deliberately rebuild consistent IR, relocations, executable bytes and signatures for each mutant. A commuted addition must still prove equivalent. Replacing addition by subtraction, changing a branch, changing the recurrence, and damaging a loop latch must fail. The malformed images are never executed.

[Batch controls](../tests/backend-batch.en) relink an actual actor program on all three targets. They exercise mixed fallback and specialized receivers, repeated dispatch, traced code and a direct tuple of unchanged registers. Rejected changes include retargeted callbacks, a branch into a private kernel, a shortened mapping, shifted ownership boundaries, changing the recurrence in both copies, corrupted state and reply stores, an incorrect bank switch and altered report totals.

[Byte and output controls](../tests/backend-text.en) alter length words, embedded data, descriptor slots and startup steps. Other mutants damage the comparison widths, first-match traversal, decimal output, target file descriptor, short-write loop, saved return descriptor or loop arena checkpoint. Substituting a different valid literal, changing an equality call to a prefix test, reversing a string choice and changing only the first argument printed must each produce a semantic counterexample.

The same controls test the program-slot adjustment, zero and out-of-range argument guards, NUL scan, vector position, embedded target, decimal overflow and fallback, separator placement and repeated-copy bound. The positive [argument fixture](../tests/backend-arguments.en) exercises the signed limits, embedded NUL bytes and repeated joins on every target.

The [scatter fixture](../tests/backend-scatter.en) exercises mismatched lengths, repeated and invalid indices, binary strings and invalid requested sizes. Mutations alter the length clamp, default write, shorter-input choice, index guard, byte stride, store operands and incoming fallback value.

The [pattern fixture](../tests/backend-patterns.en) includes embedded binary input, a nullable cycle, joint conditions and a nested bounded predicate. Its controls change an acceptance flag and a destination in both the annotated table and the newly linked image. These candidates pass ordinary payload comparison and fail independent automaton validation. Other mutations change loads, a branch, an acceptance comparison, the subject or the selected descriptor.

[Constructor controls](../tests/backend-packing.en) change allocation sizes, record field order, vector owners, embedded vector addresses, element sources and the allocator's cursor update. They also substitute remainder for division and corrupt finite-iteration guards, element widths, cursor increments and loop arena checkpoints.

The [generator fixture](../tests/backend-generators.en) exercises nested pulls, repeated yields, exhausted and early-returning producers, byte iteration, an isolated expression, quantified predicates and records updated after suspension. The same controls corrupt the resume table, payload and token stores, returned status, producer address and activation size. Two further mutants select the wrong yielded value or update the wrong saved local while preserving all suspension packets.

[Task controls](../tests/backend-effect-guards.en) alter the private argument snapshot, Linux clone flags and argument order, signal mask restoration, stack budget, protected-append check, publication and wait instructions. A small stack forged for a recursive target must fail. Another mutant sends both the worker and fallback calls to the same wrong callee. This changes an observable event, even though the two alternative paths agree.

[Reduction controls](../tests/backend-fold.en) alter the neutral element, stride, comparison threshold, load width, accumulation operation and back edge. They also damage the vector owner, callback target, fold argument order, filter rejection edge, zip length selection and scan commit. A valid but different input vector, a changed seed and an inverted empty-range result must each fail semantic comparison.

The [bounded predicate fixture](../tests/backend-bounds.en) includes nested predicates, signed endpoints, a call argument held across a loop and an enclosing collection traversal. The reduction controls also reverse conjunction and disjunction, invert the initial truth value, change the guard or cursor step, insert an extra exit, corrupt a pending argument and substitute a callback operand.

The [binary64 fixture](../tests/backend-floats.en) covers finite arithmetic, signed zeros, subnormals, NaNs, infinities, the signed conversion endpoints, aggregate fields and callbacks. The same controls alter arithmetic, comparison, negation, the rounded literal, guards for division and truncation, and the physical fatal handler.

The [formatting fixture](../tests/backend-format.en) checks ties with an odd and an even retained digit, the least subnormal, the largest finite value, both zeros, infinities and NaN. The controller also changes the spelling table, scaling factor, tie decision, decimal and exponent thresholds, copied length, print target and argument.

Unsupported effects or representations block native emission. A proof of every emitted function cannot establish the correctness of an external service, the allocator, the hardware or the scheduler on which the modeled operations rely. It cannot guarantee that an external caller honors its contract. The proof depends on the parser and checker, the symbolic and packet semantics, a correct solver, the actual hardware and loader implementing the modeled instructions, and sufficient resources. The executable seed remains a bootstrap trust assumption.
