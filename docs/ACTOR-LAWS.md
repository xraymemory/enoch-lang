# Actor turns and the reference model

[std/actors.en](../std/actors.en) has two jobs: constructing legal responses and checking a pure model of delivery. It never calls the scheduler. The examples do; they use a statically named, pure `receive(me,state,m Mail,n)Turn` and an effectful `main`.

## Try two dispatch patterns

From the repository root with an actor-capable `enochc`:

```sh
mkdir -p build
bin/enochc verify std/actors.en
bin/enochc build examples/actors/dispatch.en -o build/dispatch
bin/enochc build examples/actors/ring.en -o build/ring
build/dispatch 3 5 3
build/ring 4 3 2
```

[dispatch](../examples/actors/dispatch.en) takes **workers, queue capacity, round limit**. Its first epoch starts with a batch request and three balance operations. The balance goes from 10 to 100, resets to the original 10, then becomes 13. In the second epoch the batch credits 7, closes the account at 20 and attempts another credit after close. That last message is dropped. The audit actor sees `1`, `100`, `20` in order, including sends from the restart and stop turns. It appends the values in base 1000, so reordering them would change the output:

```text
status=0 workers=3 rounds=3
delivered=9 sent=6 dropped=1 restarts=1 pending=0
batches=1 balance=20 audit=1100020
```

Try `build/dispatch 2 4 1` to overflow the next queue (exit 3, pending 5), or `build/dispatch 1 5 1` to hit the round limit (exit 2, pending 5). Neither starts a partial second epoch. An invalid configuration such as `build/dispatch 2 2 3` returns 1 before delivery. Worker setup or execution can fail with status 4. Both examples return the report status as their exit code.

[ring](../examples/actors/ring.en) takes **actor count, hops, workers**. One token starts at each actor. On a successful run each actor counts one visit per hop; a token with one hop left is consumed instead of forwarded. `build/ring 4 3 2` gives 12 deliveries, 8 sends, first state 3 and state sum 12. These concrete results are checks of the implementation, not assumptions available to the caller's proof.

## How the native scheduler executes a round

One requested worker walks a contiguous inbox in order and writes the next epoch into a second buffer. Multiple workers ordinarily group input slots by recipient, assign disjoint active lists to persistent worker processes and publish outputs by input index, then outbox position. The caller participates. A private allocation arena is rewound after each turn. Workers synchronize with socket pairs rather than exchanging each message through the kernel.

On ARM64 with one to four requested workers, the compiler can also emit a register-only batch for a conservative class of pure, single-reply receivers. Every turn must commit without a lifecycle change and construct exactly one legal reply. This path retains sender and destination checks. One worker may replace each consumed slot in place. With concurrent readers, input and output remain in separate banks. Handlers with unsupported operations, general fan-out or restarts still use the ordinary receiver. See the [batch model](BATCH-LAWS.md) and [compiler eligibility checks](../bootstrap/flatbody.en).

## What a receiver must prove

`initialMail(to,tag,value)` uses sender `-1`. `startActors(n,state,tag,value)` constructs one such envelope per actor and an equally long state vector. `actorConfigOK` requires 1–1,048,576 actors, 1–64 workers, capacity 1–1,048,576 and a limit of 1–1,000,000 rounds. The initial inbox must fit, with every destination in `[0,n)` and every sender `-1`.

A receiver must handle **every** permitted `me`, state and incoming envelope, not just the ones produced by that initializer. In an ordinary receiver use `§ turnOK(me,n,●)`. It requires action 0, 1 or 2, at most eight sends, sender `me` on every send and destinations in `[0,n)`. It says nothing about the payload or the success of a particular run. Add functional postconditions for those handler behaviors that matter, as the examples do.

`stay(state)` commits a live state. `stopActor(state)` commits it and stops receiving. `restartActor()` restores the original startup state. `sendMail(t,me,n,to,tag,value)` works on all three responses; it preserves state, action and the exact previous prefix. A ninth append fails its proof obligation rather than truncating the output.

## What the Enoch proofs establish

The ordinary functions are checked for arbitrary inputs satisfying their preconditions, independently of the closed tests. Use `bin/enochc test std/actors.en` for the core model or `bin/enochc test std/actorbatch.en` for both the core and batch models.

- `actorMailbox` selects exactly the input indices addressed to one recipient, in strictly increasing order. The loop keeps a rank witness for every selected index, so the proof includes coverage, not just ordering. `actorMerge` preserves every field of the prior queue and appends a turn's sends in vector order.
- `actorApply` proves that only the named live recipient can change, including the state restored by restart and the permanence of a stop. `actorCommute` proves that applying two fixed legal turns to **different** recipients in either order gives identical state and stop bits. This does not permit merging output in worker completion order. The model visits input indices in order and appends each live turn's output to a separate next queue.
- `actorOpen` establishes the initial invariant. `actorDrain` proves its preservation over a full epoch, including valid endpoints, monotone counts and no change to actors already stopped. `actorCharge` accounts for every prior pending message as delivered or dropped and credits the entire next queue, even on overflow. If `opened` is the initial inbox length, `cap` the queue capacity and `r` the cumulative report, `actorAccounting` establishes:

  ```text
  opened + r.sent = r.delivered + r.dropped + r.pending
  r.delivered + r.dropped <= r.rounds * cap
  r.restarts <= r.delivered          r.sent <= 8 * r.delivered
  r.pending <= 8 * cap
  ```

  Counts are nonnegative. The predicate first bounds individual terms, so signed wraparound cannot satisfy these equations with impossible totals.
- `actorReplay` checks a supplied trace, one `[]Turn` per epoch and one valid response per input index. Use `stay(0)` as a placeholder at a stopped recipient. Replay checks the row, then ignores stopped recipients' responses. Each full step decreases `limit - rounds`. If the next row is missing or malformed, replay stops **before** it, with the internal marker `-1` and `rounds` equal to that row's index. Otherwise `actorFinished` holds: quiescence (0), a nonempty in-capacity queue at the limit (2), or an oversized queue (3). `-1` is never a scheduler result.

The proofs concern this source-level model and receiver contracts. A proposed turn need not have been computed by any particular receiver. The scheduler report at an `actors` call is an external contract; the model is not a proof that the native worker kernel, compiler or OS implements it. In particular the proofs do not establish worker progress, native race freedom, final application-state values, crash recovery or a performance bound.
