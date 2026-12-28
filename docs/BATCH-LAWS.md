# Why a single reply can replace its input slot

[std/actorbatch.en](../std/actorbatch.en) checks a pure model against the state-update, ordered-merge and accounting operations in [std/actors.en](../std/actors.en). Run from the repository root:

```sh
bin/enochc verify std/actorbatch.en
```

The special case requires **all actors live, every action zero, and exactly one legal reply per consumed message**. No actor can stop or restart. `BatchReply` holds a new state and a single envelope; `batchPack` relates it to a checked `Turn`. A `row` proposes one such response per input index. `batchRow` requires the reply's sender to be the input recipient and its destination to be in range. The proposed values are arbitrary, not predictions about a particular receiver.

## Order and ownership

- **One worker.** `batchStable` runs same-slot replacement alongside `actorMerge`. After processing the first `k` inputs, the replaced prefix equals the full ordered merge so far, field for field. The unread suffix still equals the original inbox. The next read is therefore safe even when the reply is addressed to a different actor.
- **Multiple workers.** For `n` actors and one to four requested workers, the active lane count `p` is `min(n, workers)`. Lane `j` owns IDs in `[floor(j*n/p), floor((j+1)*n/p))`. `batchCuts` proves strict increase and the endpoints `0` and `n`. `batchOwner` constructs an owner for any valid ID, and `batchDisjoint` rules out a second one. `batchWrites` proves distinct lanes write disjoint 32-byte actor cells and disjoint reply slots. Two replies may have the **same destination**; it is the consumed input index, not that destination, which selects the output slot.
- **FIFO within an actor.** Each lane scans the original queue in increasing index order. `batchScan` compares its updates to a full serial `actorApply` fold after every prefix. Before each owned delivery the two states agree at that receiver. Unowned states and unowned output slots remain unchanged. `batchJoin` combines the disjoint slot writes in lane order and proves the resulting queue equals the stable `actorMerge` fold, not a concatenation of per-lane queues.
- **Bank changes.** Other lanes must still be able to read the original destination. `batchSwap` models two banks using offsets relative to the first, separated by `8 * 32 * capacity` bytes. Adding the signed delta to both endpoints and reversing its sign exchanges the banks without overlapping the read and write ranges. The zero-delta case uses one *requested* worker, not merely one active lane.

## Bound on the whole run

`batchStable` and `batchJoin` preserve the queue length and produce only valid envelopes. For a nonempty width `w` no larger than capacity, `batchReport` uses `actorCharge` at each step. After `r` complete rounds, delivered and sent are both `r * w`, dropped and restarts are zero, and pending is still `w`. The largest product is `1,000,000 * 1,048,576 = 1,048,576,000,000`, within signed 64-bit range. Neither quiescence nor capacity overflow can occur, so a successful run ends at the round limit with status 2. The state vector in this accounting lemma is supplied by the caller.

The closed examples include uneven splits, both bank directions and an interleaved queue where two lanes reply to the same actor. They compare the combined slots and per-lane states to a generic `actorDrain` epoch. The proofs concern these source-level operations. They do not certify compiler eligibility detection, machine code, physical buffer allocation, barriers, operating-system progress or failure recovery.
