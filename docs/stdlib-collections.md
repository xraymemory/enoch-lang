# Collections and graph algorithms

All implementations below are Enoch source. They provide typed equivalents of specific Python and Go operations. Vectors are persistent values. An edit returns a new value and earlier versions remain usable. The common element type is `i`, with separate byte-string dictionaries. The APIs have no Python exception hierarchy, Go pointer identity or implicit conversion of invalid indices.

```enoch
Ђ "std/py/graphlib"

►() §●==0{
 edges←ΨΨ║(GraphEdge)GraphEdge(0,2)GraphEdge(1,2)
 g←graphTopo(3,edges)
 ✔ graphStepOK(edges,g.order,g.rank)
 ★g.acyclic
}
```

```sh
bin/enochc verify std/py/graphlib.en
bin/enochc verify std/py/heapq.en
bin/enochc verify std/py/collectionscounter.en
```

## Slices, stable order and bisection

Import `std/py/slices` for the full integer profile of the operations listed here. Smaller programs can import `std/py/slicesbase` or `std/py/bisect`. Intervals are half-open and indices are zero-based. A vector can hold at most 2,147,483,647 elements. Length preconditions also apply to intermediate vectors.

| Counterpart | Native API |
|---|---|
| Go `slices.Equal`, `Compare`, `Contains`, `Index`, `Min`, `Max` | `sliceEqual`, `sliceCompare`, `sliceContains`, `sliceIndex`, `sliceMin`, `sliceMax`. Comparison is lexicographic. Both `sliceIndex` and `sliceLastIndex` return −1 when absent. Extrema need nonempty input |
| `Clone`, `Reverse`, `Concat`, `Repeat` | `sliceClone(a)`, `sliceReverse(a)`, `sliceConcat(a,b)`, `sliceRepeat(a,n)`. Repetition proves the initial prefix and the period of all later elements |
| `Insert`, `Delete`, `Replace`, `Compact` | `sliceInsert(a,k,x)`, `sliceDelete(a,lo,hi)`, `sliceReplace(a,lo,hi,b)`, `sliceCompact(a)`. Compaction removes adjacent duplicates |
| `All`, `Backward`, `Chunk` | `sliceAll(a)` and `sliceBackward(a)` yield index-value records. `sliceChunk(a,n)` yields `SliceWindow(start,stop,values)` with positive `n` |
| `Sort`, `IsSorted`, `BinarySearch` | `sliceSort(a)`, `sliceIsSorted(a)`, `sliceBinarySearch(a,x)`. Search requires ascending order and returns the lower bound plus a found flag |
| Python `bisect_left`, `bisect_right`, `insort_left`, `insort_right` | `bisectLeft(a,x,lo,hi)`, `bisectRight(a,x,lo,hi)`, `bisectInsort(a,x,right)`. Set `right=true` to insert after ties. Insertion returns both the index and updated values |

The proof for `statSort` records a permutation of the input indices. See [numeric modules](stdlib-math.md) for the stable-order argument. The sequence primitives `map`, `filter`, `fold`, `scan`, `zipWith`, `reversed` and `indices` complement this profile.

## Sets and maps

`std/py/sets` uses vectors of distinct integers, preserving encounter order. `setFrom` removes duplicates. `setIndex` additionally returns a positions vector mapping every input occurrence to its representative, and first-encounter indices. Its postcondition checks the projection in both directions and the uniqueness of the members. `setAdd` requires a unique input. `setDiscard` removes all occurrences of its argument. `setIsSubset`, `setIsSuperset`, `setIsDisjoint`, `setEqual`, `setUnion`, `setIntersection`, `setDifference` and `setSymmetricDifference` use membership semantics.

`std/py/maps` represents an insertion-ordered integer map as `IntMap(keys,values)`. The key vector must be duplicate-free and the lengths must match. `dictEmpty` and `dictFromPairs` construct maps. Later assignments to a key replace its value without moving it. `dictLookup` returns `found`, `index` and `value`, using index −1 and the supplied fallback on absence. `dictGet` returns the value alone. `dictPop` returns `found`, `value` and `rest`. Other operations are `dictSet`, `dictSetDefault`, `dictUpdate`, `dictDelete`, `dictDeleteAt`, `dictEqual` and `dictItems`. This covers common Python dictionary operations and the value semantics of Go map comparison, copy, insertion and iteration on this domain.

`std/py/mapsstring` provides the separate `TextMap` profile with byte-string keys and values. Use `dictTextEmpty`, `dictTextFromPairs`, `dictTextLookup`, `dictTextGet`, `dictTextSet`, `dictTextDelete` and `dictTextItems`. Key equality compares every byte, including embedded zero bytes.

## Deques, counters and order

Import `std/py/collections` or choose one of its specific modules.

* **Deque** in `collectionsdeque` represents `Deque(values,maxlen)`. `collDeque(a,maxlen)` keeps the rightmost permitted items. Use −1 for no explicit limit or 0 for a deque that always stays empty. `collAppend`, `collAppendLeft`, `collExtend` and `collExtendLeft` evict from the opposite end if needed. `collPop` and `collPopLeft` return `value` and `rest` and require a nonempty deque. `collRotate` handles signed offsets including the minimum integer. `collInsert` requires available capacity and an in-range insertion point. `collRemove` removes the first matching element and requires presence. `collReverse` reverses the elements.
* **Counter** in `collectionscounter` uses `IntMap`. `collCounter(a)` accepts up to 10⁶ observations. `collCount(m,key)` returns zero for absent keys. `collTotal` sums counts, `collElements` repeats positive counts and `collMostCommon(m,n)` uses a stable descending order. `collCombine(a,b,op,keep)` applies `+`, `-`, `&` for minimum or `|` for maximum. Set `keep=true` to preserve zero and negative results as in update or subtract. Set it false for positive-only multiset operations. Each operand has at most 10⁶ keys and counts of magnitude at most 10⁹. Totals, iteration and ranking allow twice these bounds.
* **OrderedDict and ChainMap** in `collectionsordered` use `collPopItem(m,last)`, `collMoveToEnd(m,key,last)`, `collChainGet(layers,key,fallback)` and `collNewChild(layers,first)`. Layers are ordered from highest to lowest priority. The chain lookup contract identifies the first matching layer.
* **Ring** in `collections` represents the current element at index zero. `collRingAt(a,k)` and `collRingMove(a,k)` advance by signed offsets. `collRingLink(a,b)` inserts a ring after its current element. `collRingUnlink(a,n)` detaches the next `n mod len(a)` items and returns the retained ring and detached values. These operations correspond to Go `container/ring` on immutable sequences.

## Binary heaps

`std/py/heapq` uses a flat vector with parent index `(j−1)/2` for every `j>0`. Pass `maximum=false` for the minimum first or `true` for the maximum first. `heapify` accepts any input. `heapPush`, `heapPeek`, `heapPop`, `heapReplace` and `heapPushPop` require the specified heap order. Peek, pop and replace require a nonempty heap. A removal returns `HeapPop(value,items)`. `heapNsmallest` and `heapNlargest` accept an arbitrary vector and a nonnegative count. `heapMerge` accepts two ordered vectors using the same orientation.

`heapInsertProof` and `heapRemoveProof` expose `HeapEdit(items,source)`. Insertion's source is the original vector with the incoming item appended. Removal's source is the original vector excluding index zero. The checker proves for each edit that output length is correct, every result projects from a permitted source position, source positions are distinct, and parent-child order holds. This certifies multiset preservation even for duplicate keys. `heapPeek` additionally derives the root's relation to **every** item from local parent-child order.

These functions implement actual upward and downward sifts. The number of sift steps scales with tree height. Returning persistent vectors and source-position witnesses can cost linear copying per swap. A heap built by repeated insertion, stable insertion sort, pairwise map operations, set membership scans and frequency tables are intended for moderate inputs. No constant-time hash lookup, mutable-array cost or allocation bound is claimed.

## Dependency graphs

Import `std/py/graphlib`. Vertices are integers in `[0,n)`. `GraphEdge(from,to)` requires its source to finish first. Duplicate edges and self-edges are allowed.

* `graphInit(n)` creates ranks filled with −1. `graphFrontier(edges,rank)` returns the ready vertices in increasing order. `graphNext` returns the lowest ready vertex or −1. `graphMask` returns the same readiness information as a boolean vector.
* `graphDone(edges,order,rank,v)` returns the next state. A blocked, already finished or out-of-range vertex leaves the state unchanged.
* `graphTopo(n,edges)` runs a deterministic Kahn traversal. It returns `GraphOrder(acyclic,order,rank)`. In a cycle, `order` is the schedulable prefix and unscheduled ranks are −1. This differs from an exception-based graph API.

The checked invariant says that every output position and its vertex rank are mutual inverses. Every processed target has its source at a lower nonnegative rank. If all `n` positions are filled they give a topological permutation. If the traversal stops early, the checker proves there is no ready vertex. Each remaining vertex must then have an unprocessed predecessor. A finite nonempty graph with this property contains a cycle. Scanning the vertices and edges gives a simple deterministic implementation with no external scheduler.

## Recheck

```sh
bin/enoch test std/py/collections.en
bin/enoch test std/py/slices.en
bin/enoch test std/py/sets.en
bin/enoch test std/py/heapq.en
bin/enoch test std/py/graphlib.en
```

The historical [collection oracle](../tests/collections_oracles.py) used the earlier JSON interface for data-structure results, source-index certificates, and cycle detection on all 512 directed graphs on three labeled vertices. Those samples complement the [source-level proofs](VERIFICATION.md). They do not prove compatibility with every feature of the external languages.

