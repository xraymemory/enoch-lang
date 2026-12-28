# Typed collections and iterators

Use `std/collections` for the collection modules together, or import the individual modules below. Import `std/realsort` separately for binary64 rank sorting. All implementations are Enoch source. Generic arguments select concrete storage and statically resolved callbacks. The compiler proves the laws of each trait implementation used by the program. See [specialization and matching](TYPES.md) for the syntax and limits.

## A first lookup

```enoch
Ђ "std/maps"
Ђ "std/results"

►() § ●==0||●==1{
 scores←mapPut::[ß,ი](mapNew::[ß,ი](),"Ada",42)
 entry←mapGet::[ß,ი](scores,"Ada")
 score←optionResult::[ი,ß](entry,"no score")
 △ Result::[ი,ß]::isErr(score){★(errorOr::[ი,ß](score,""));→ 1}
 ★(resultOr::[ი,ß](score,0))
}
```

Assignments keep earlier versions observable. When you change a container, keep the returned value. The [job scheduler](../examples/generic/collections.en) uses one record with equality by ID, ordering by priority, and a second ordering by label. It prints `test`, `build` and `audit` on successive lines.

### Values and failure

| Module | Types and operations |
|---|---|
| [option](../std/option.en) | `Option::[T]` carries `None` or `Some(T)`. Use `optionAt` for safe vector access, `optionOr` for a value fallback, `optionElse` for an alternative option, and `optionFlatten` to remove one layer. |
| [results](../std/results.en) | `Result::[T,E]` carries `Ok(T)` or `Err(E)`. Use `resultOr`, `errorOr`, `resultValue`, `resultError` and `optionResult`. The last three return typed options or a typed result. The byte-oriented `Outcome` remains in `std/result`. |
| [pairs](../std/pairs.en) | `Pair::[A,B]` has fields `first` and `second`. `swapPair` exchanges them. `zipPairs` stops at the shorter vector and `unzipPairs` separates both columns. |

The libraries use qualified variant names such as `Option::[s]::Some("")`. This keeps an empty string distinct from absence and permits an imported enum to share the spelling `Some`. Fallback arguments follow ordinary eager call evaluation. A `match` on a local variable avoids evaluating the unchosen arm.

### Identity, sets and dictionaries

The [Equatable trait](../std/equal.en) proves reflexivity, symmetry and transitivity for a total `same_T(x T,y T)b` specification. Default implementations cover integers, booleans, byte strings and binary64. The floating implementation uses `sameReal`, distinguishing signed zeros and identifying all NaNs. `seqHas`, `seqEqual`, `seqUnique` and `seqIndex` use this relation. The index result is the first matching position or `-1`.

```enoch
CatalogKey{id,label ß}
☆ same_CatalogKey(a CatalogKey,β CatalogKey)β{a.id==β.id}
```

| Module | Construction | Other operations |
|---|---|---|
| [sets](../std/sets.en) | `setNew`, `setFrom`, `setValid` | `setHas`, `setAdd`, `setRemove`, `setUnion`, `setIntersection`, `setDifference` |
| [maps](../std/maps.en) | `mapNew`, `mapFromPairs`, `mapValid` | `mapHas`, `mapGet`, `mapValueOr`, `mapPut`, `mapDelete`, `mapPairs` |

A set stores one vector of representatives. Equal insertions keep the first representative. Union proves membership of each operand in the result, membership of every output in at least one operand, uniqueness and retention of the left prefix. Intersection and difference prove membership in both directions. A map stores parallel key and value vectors. Updating an existing key keeps its original representative and replaces its value. For repeated keys, the final pair supplies the value. Both containers append new keys and delete by moving the last key into the vacant position, which can change iteration order. Lookups use linear scans. Repeated insertion can cost quadratic time.

Only map keys need an equality adapter. Values can include records, vectors and enums. The `mapGet` contract proves whether an option is present. With equatable values, `mapValueOr` also proves which value or fallback is returned. The structural contracts check key uniqueness and vector alignment. For behavior outside a contract, such as retaining a key's descriptive label, see [the record and nested-value tests](../tests/collection-core.en). Direct record construction is possible. Callers of operations requiring a valid set, map or heap must prove the corresponding predicate.

### Queues and heaps

The [deque](../std/queues.en) stores a reversed front stack and a forward back stack. `queueNew`, `queueSize`, `queueReverse`, `queuePush`, `queuePushFront`, `queueAt`, `queuePop` and `queuePopBack` accept arbitrary element types. A pop returns `QueueTake` with an optional `item` and a `rest` queue. An empty pop leaves an empty queue. `queueItems` uses `Equatable` to prove the exact order of the materialized vector. A pop at an empty end transfers the opposite stack. A FIFO history reverses each batch once. Alternating ends can require repeated reversals.

The [binary min-heap](../std/heaps.en) uses `Ordered`. Construct one with `heapNew` or `heapFrom`, insert with `heapInsert`, peek with `heapTop`, and remove the minimum with `heapExtract`. Extraction returns a `HeapTake` with `item` and `rest`. The contracts prove the parent-child inequalities, size changes, and the global minimum priority of extracted items. Equal-priority items have no guaranteed extraction order. These contracts do not prove preservation of the full multiset of payloads. Sifts traverse the height of the tree. Vector copying, explicit invariant checks and the root-minimum traversal can cost more than the sift.

### Iteration and pipelines

The [iteration module](../std/iter.en) contains clamped `take` and `drop`, elementwise-proved `concatItems`, and generators `enumerate`, `chunks`, `windows`, `pairwise`, `flatten` and `iterate`. Chunks include a short final block. Windows emit only full slices, stepping by the supplied stride. Widths and strides must be positive and at most 2,147,483,647. Pairwise emits adjacent pairs. Flatten consumes one level of nested vectors.

`iterate::[C]` yields each nonempty cursor state before advancing. The `Cursor` trait requires `remaining_C` to be nonnegative on every state and `advance_C` to decrease every positive count by exactly one. `ByteCursor(text,0)` traverses the bytes of a string. `cursorByte` returns `-1` outside the string.

The [pipeline module](../std/pipeline.en) takes total specification functions. One method spelling per type is visible across the import closure. Use a different record type to provide a different policy.

| Trait | Adapter | Operations and guarantees |
|---|---|---|
| `Selected` | `keep_T(T)b` | `selected` yields accepted items. `filterItems` builds a vector with the acceptance predicate and length bound proved. `filterIndices` returns the strictly increasing, exhaustive positions of the accepted entries, proved by `selectionOf`. This witness can select the same rows in another column. |
| `Transform` | `transform_T(T)T`, `same_T(T,T)b` | `mapItems` preserves length and proves each output equals its transformation under `same_T`. The implementation must prove reflexivity and congruence. Use the language primitive `map(callback,items)` for a change of type. |
| `Combine` | `combine_T(T,T)T`, `same_T(T,T)b` | `scanItems` proves the seeded recurrence for every entry. `foldItems` proves the empty and singleton cases and agrees with the language fold for longer inputs. The implementation proves reflexivity and associativity under `same_T`. The seed need not be an identity. |

Defaults select nonzero integers, true booleans and nonempty strings. The string transformation performs ASCII lowercase. The supplied integer combination takes the maximum and the boolean combination computes disjunction. Generator postconditions constrain individual yields. Where exhaustive results matter, use a position witness or check the complete traversal.

### Sorting and search

The [Ordered trait](../std/order.en) checks irreflexivity, asymmetry, transitivity and negative transitivity of `less_T`. Order ties mean neither item is less. Equality for sets and order ties may differ. The integer and boolean orders are ascending. The binary64 order places all NaNs last and ties both zeros.

* [Stable merge sorting](../std/sorting.en) provides `sortIndices`, `sortIndicesRange` and `sorted`. Ranges are half-open. The `orderedIndices` witness has exactly as many entries as the source range, each index lies in range, no two repeat, and neighboring indices are ordered with original positions breaking ties. This proves a stable permutation. Use the witness to retain a provable link to original records. The value-returning `sorted` contract states length and sortedness.
* `lowerBound` and `upperBound` require `isSorted` and prove the neighboring inequalities at the insertion position. `binarySearch` returns an option with the first tied position or proves a strict bracketing gap. Binary search takes logarithmically many comparisons.
* [Text ordering](../std/textorder.en) uses `sortedText::[s]` or a record's `orderText_T(T)s` projection. `lexicalLess` proves first-mismatch or strict-prefix ordering on bytes. `textOrdered` and `textLowerBound` use that byte order. There is no locale-dependent collation.
* [Binary64 sorting](../std/realsort.en) uses `realOrder` for integer ranks and their stable permutation, or `sortedReals` for values. This keeps floating arithmetic out of the permutation proof. Rank bounds, zero and sign behavior, and the integer permutation are proved. The full correspondence of floating order with rank order is exercised by [the exponent and edge-case suite](../tests/collection-reals.en). A direct `sorted::[f64]` specialization can exceed solver resources.

Lengths obey Enoch's vector limit of 2,147,483,647. Growth operations require sufficient headroom. A conservative bound on combined lengths applies before concatenation and set union. Imported definitions count toward specialization limits even when an individual program uses only some APIs. Importing just the modules you need reduces proof work.

## Checks

Run from the project root with a current compiler.

```sh
bin/enochc run examples/generic/collections.en
bin/enochc run tests/collection-core.en
bin/enochc run tests/collection-names.en
bin/enochc run tests/collection-order.en
bin/enochc run tests/collection-reals.en
bin/enochc run tests/collection-rejections.en ./bin/enochc
```

The [negative suite](../tests/collection-rejections.en) checks invalid equality, ordering, combination and cursor laws, invalid literal heaps and maps, missing implementations, incomplete matches and an effectful callback. Law and container failures must reach proof planning. A malformed fixture rejected before that point fails the suite.
