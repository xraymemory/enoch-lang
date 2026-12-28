# Checking memory isolation

`isolate(e)` evaluates `e` once, preserves its immutable value, and can release temporary allocations. The machine checker treats the checkpoint and the completion as separate events. The source determines their IDs, frame positions and result layouts. The decoded program must produce matching events, in order, on the same conditions. Their frame positions must agree even for a scalar return. A completed event also carries the value before relocation.

## What is checked

* [Source rules](../bootstrap/certisoevent.en) carry the site ID, path and operands in the same transcript as other effects. A caller cannot remove the evaluation of an ignored operand. Frame locations count words in the source and bytes in the emitted program.
* [Machine rules](../bootstrap/certisomachine.en) infer the actual stack offset from the instruction stream. They bound it by the decoded frame, check entry and return instructions, and reject branches across the checkpoint, operand or cleanup boundaries. The fatal runtime trap can escape. The operand cannot overwrite saved metadata. After completion, the checker clears every volatile register and scratch slot except the result and earlier caller-owned stack values.
* [Typed relocation](../bootstrap/certisocopy.en) walks a checked source type alongside the decoded copy instructions. It checks every field offset, length, stride, allocation charge, spill slot, empty case, loop, fallback and return target. The failure path always rejoins at the saved original. A compiler that skips an excessively large relocation plan must emit an empty cleanup region for that plan.
* [Runtime matching](../bootstrap/certisort.en) checks calls 94 and 95, including the search for the common ancestor, the 32 KiB reservation and copy thresholds, the half-size copy budget, the exact recovery cursor and the OS-specific `munmap` instruction. It checks the allocator and byte copier when needed. Strings use the separate checked retention routine.
* [Machine replay](../bootstrap/certisoreplay.en) asks for a 64-bit counterexample to alignment, charging, indexed traversal or the choice of retired suffix. A satisfiable mismatch rejects compilation.

### Reasoning about copied data

[The source model](../bootstrap/certisolaw.en) describes each object by a layout, the bytes or words it stores directly, and an ordered list of child indices. A relocation records the index of the original and the indices of children already copied. This allows several copies of the same original.

`cxLinked` proves preservation of graph correspondence when adding one completed object. `cxAssemble` uses this rule inductively over a finite postorder list. It preserves the source graph and the origin of every completed object. Invalid references stop construction before adding that object. `cxTraversal` proves that any finite path starting at matched roots reaches equal immediate data or fails at the same index on both sides. The proof includes empty and repeated references.

These are separate checks. The graph theorem assumes the logical objects supplied to it describe the physical heaps. The machine checker recognizes the implementation of the copy protocol, with independent instruction templates. The trusted boundary includes source typing, the representation of immutable objects, the allocator's fresh nonoverlapping storage, the architecture and OS mapping semantics, and the verifier and solver themselves. A theorem deriving a complete physical heap relation from every CPU step is still open. Allocation failure can terminate a program.

### Parent space and reuse

`cxDeparture` and `cxLanding` establish where the operand and the returned copy can start. When there are at least 32 KiB left in the parent block, the operand cannot write into that free tail. When there is less room, a detached result starts at the parent block's end instead. The replay checks both unsigned offset expressions and the cursor restored after a zero-allocation return. `cxRetire` bounds one cached mapping to 64 KiB and proves that a retired mapping cannot simultaneously be released to the OS and retained as the spare.

## Reproduce

```sh
bin/enoch test bootstrap/certisolaw.en
bin/enoch build tests/backend-isolate.en --keep-all --require-equivalence -o build/isolate
bin/enoch certificate tests/backend-isolate.en --keep-all -o build/isolate.smt2
bin/enoch-replay build/isolate.smt2
bin/enoch run tests/backend-isoguards.en
bin/enoch run tests/memory-isolate.en
```

[The mutation program](../tests/backend-isoguards.en) rebuilds a validly encoded image after each of 31 changes, including a bad budget, stale owner word, wrong field and incorrect release. It checks both normal and traced images on all three targets. The altered images are never executed. [The runtime test](../tests/memory-isolate.en) exercises nested arrays, slices, embedded NUL bytes and shared strings that exhaust the copy budget.
