# Distributed actors in Enoch

`Ђ "std/distributed"` provides **stateful actor nodes**. Each node owns its actors, restart budgets, receipts and pending outbound mail. A PID contains the node and a slot. An actor can create another actor at run time, receive a typed message, respond, send another message, fail under supervision or stop. A remote node runs its own Enoch process. A caller can move a PID from a local slot to a mapped remote node without changing its send operation.

The earlier [local scheduler](ACTOR-LAWS.md) runs bounded parallel epochs. [std/mesh](../std/mesh.en) additionally delegates stateless work to peers and validates returned turns. The distributed service below has a different ownership model. The receiving process retains its state between TCP connections and can restore it from disk without another node providing its former state.

## Try it

Run from the repository root with a compiler built from this source revision. The following uses loopback. Choose a free port or give the node port `0` and use the port from its ready line.

```sh
mkdir -p build/actors
bin/enochc build examples/distributed/node.en -o build/actors/node
bin/enochc build examples/distributed/send.en -o build/actors/send
bin/enochc build tests/distributed_runtime.en -o build/actors/check
build/actors/node 1 38191 4 - new normal 127.0.0.1
```

In another terminal send four requests. A root has parent slot −1. The child below starts with 10, adds 7 and then fails. Its parent's restart budget resets it to 10 and increments its start count.

```sh
build/actors/send 127.0.0.1 38191 1 1 -1 -1 0 2 0
build/actors/send 127.0.0.1 38191 1 2  0 -1 10
build/actors/send 127.0.0.1 38191 1 3  1  1 7
build/actors/send 127.0.0.1 38191 1 4  1 -3 0
```

The demo's positional arguments are

```text
node ID PORT REQUESTS [CHECKPOINT|- [resume|new [drop|normal [BIND [ID IP PORT]...]]]]
send IP PORT NODE SERIAL SLOT TAG VALUE [ARG1 ARG2 ARG3 PAYLOAD]
```

The server prints `ready node=… port=… revision=…` after binding and initializing its state. Omit the checkpoint or use `-` for in-memory operation. `new` creates a checkpoint and refuses to replace a readable existing file. `resume` requires a matching, intact checkpoint. `drop` simulates a lost first acknowledgment. It commits the request, then sends an empty response. A route is a remote node ID, numerical IPv4 address and port. Add a route for every node to which this owner should send.

The example uses realm 71, owner session 1 and a command-line sender with node ID 42 and session 77. Use different sender IDs or sessions for independent clients. A stopped subtree remains stopped. Subsequent spawns receive new slot numbers.

**Network boundary.** The default listener binds to `127.0.0.1`. To use two hosts, set BIND to a local interface address and route peers to the corresponding reachable IPv4 addresses. Only use a network you control. This protocol provides no authentication, encryption, access control, discovery or consensus. Anyone who can connect and knows the IDs can supply requests. A realm is an identity check and carries no secrecy guarantee.

## Programming model

A single send looks like this.

```enoch
Ђ "std/distributed"

►() § 0<=●&&●<=2{
 me←distOpen(71,42,77)
 peers←Ψ║(DistSite)DistSite(1,"127.0.0.1",38191)
 net←DistNet(peers,1000,3,50)
 create←distSpawn(me,PID(1,-1),1,10,0,2,0)
 made←distSend(me,net,create)
 △¬made.received||made.reply.status!=0{→ 1}
 msg←distTell(made.node,made.reply.pid,2,1,7,"")
 answer←distSend(made.node,net,msg)
 △¬answer.received||answer.reply.status!=0{→ 2}
 ★answer.reply.value
}
```

Use `PID(42,-1)` for the local root in this example. Always thread the returned `.node` onward. Local delivery changes that value directly, while remote delivery changes the peer and leaves the sender's local values intact. `.received` denotes a reply accepted by the protocol, `.reply.status` is the application result, `.attempts` counts attempts and `.replay` identifies a cached acknowledgment.

| Message | Meaning |
|---|---|
| `distSpawn(n,parent,serial,initial,kind,credit,policy)` | Create a root or child under a live local parent at the destination |
| `distInspect(n,to,serial)` | Read state, version, restart count and remaining credit |
| `distCrash(n,to,serial)` | Request a supervised fault transition |
| `distShutdown(n,to,serial)` | Stop the target, making its subtree inactive |
| `distTell(n,to,serial,tag,value,body)` | Deliver an application message with a signed word and up to 4096 bytes |

Control tags −1, −2, −3 and −4 correspond to spawn, stop, fault and inspect. The default [receiver](../std/distributedbehavior.en) adds, assigns or multiplies for tags 1, 2 or 3. Tag 4 queues a send. Its payload starts with `distRelayBody(destination,tag)`, then optional application bytes. The CLI uses ARG1, ARG2 and ARG3 for destination node, slot and forwarded tag. Tags 5 and 6 request stop and failure. Remaining application tags echo the body.

To implement a custom application, import `std/distributednode` and supply a pure `distReceive(a DistActor,m DistMail)DistTurn`. [custom.en](../examples/distributed/custom.en) implements minimum and maximum aggregators. Use `distChange`, `distForward`, `distStop` or `distFault` to construct a turn. A turn can change its own state and enqueue at most one message. Only the owning runtime assigns sender, session and serial. A handler cannot perform external I/O. Retrying must not duplicate a computation's external effects.

## Supervision and failures

The nearest live ancestor with credit sponsors recovery. One failure spends one credit. Exhausted ancestors escalate to their own parents. No remaining sponsor stops the failed actor. A restart restores the original seed, increments version and restart count and keeps the PID. It never revives an explicitly stopped actor.

| Policy | Restart set |
|---|---|
| 0 | The failed slot |
| 1 | All live descendants of the sponsor |
| 2 | The failed slot and live descendants of the sponsor with newer slots |

| Reply status | Meaning |
|---|---|
| 0 | Accepted |
| 1 | Unknown target, realm mismatch or malformed envelope |
| 2 | Inactive actor or parent |
| 3 | Invalid spawn settings |
| 4 | Capacity or revision bound reached |
| 5 | Stale serial |
| 6 | Serial reused for different data or an invalid stored receipt |
| 7 | Restarted. Reply bytes hold sponsor slot and restart count as two little-endian words |
| 8 | Supervision exhausted |
| 9 | Invalid application decision |

## Delivery and recovery rules

A stream is the triple **realm, source PID, source session** observed by one destination node. Use one outstanding request at a time and an increasing positive serial. A retry must repeat every field. The latest receipt stores the request and reply. An identical retry returns the same answer without advancing the revision. A changed request at that serial conflicts and earlier serials are stale. Use a new session for a fresh independent stream.

An acknowledgment can disappear after the operation commits. The sender then reports an unknown outcome if all attempts fail. Retry with the same serial to recover it. Sending a new serial is a new operation. There is no unbounded exactly-once or eventual-delivery guarantee.

A turn's state and optional outbox addition are published together. Pending mail uses the originating actor's PID and the owner's session and revision. The sender drains the queue in order. An accepted reply settles its head. An explicit application rejection adds one to the dead count. Transport failure preserves the head. A checkpoint saves cells, budgets, outstanding sends and stream receipts together using a same-directory temporary file and rename before the inbound acknowledgment. Restart restores pending sends and retries them before serving new messages. If the peer committed before the sender stopped, its receipt suppresses reapplication.

Use **one writer per checkpoint and node ID**. The checkpoint checksum detects accidental changes. There is no locking between independent owners or protection against malicious file replacement. Atomic replacement covers process crashes subject to filesystem behavior. The primitive does not provide a disk flush guarantee for power loss. The service exits if a checkpoint cannot be committed.

A node has at most 1024 actor slots, 1024 receipt streams, 256 pending sends and 1,000,000 revisions. A service invocation has a request limit. It ends after that limit or four consecutive receive failures. There is one accepted inbound client at a time and a bounded outgoing burst of 32 turns per receive. The native arena is finite. Large persisted nodes should run bounded batches and resume between them. Status 0 denotes normal completion. Status 1 indicates invalid configuration, 2 bind failure, 3 restore failure, 4 an existing checkpoint, 5 persistence failure, 6 pending mail on exit and 7 excessive idle/error timeouts.

## Test the actual processes

The [live client](../tests/distributed_runtime.en) checks all replies and returns nonzero on any discrepancy. The shell below only launches the verified executables and collects their statuses. Each listener chooses an available loopback port.

```sh
set -eu
d=$(mktemp -d build/actors/integration.XXXXXX)
port() {
  i=0
  while ! test -s "$1"; do
    i=$((i+1))
    test "$i" -lt 500 || return 1
    sleep 0.02
  done
  awk -F'[ =]' '/^ready /{print $5; exit}' "$1"
}
build/actors/node 2 0 4 "$d/b" new drop >"$d/b.log" & b=$!
p2=$(port "$d/b.log")
build/actors/node 1 0 10 "$d/a" new normal 127.0.0.1 2 127.0.0.1 "$p2" >"$d/a.log" & a=$!
p1=$(port "$d/a.log")
build/actors/check pair "$p1" "$p2"
wait "$a"
wait "$b"
cat "$d/a.log" "$d/b.log"

build/actors/node 1 0 3 "$d/a" resume >"$d/restart.log" & a=$!
build/actors/check resume "$(port "$d/restart.log")"
wait "$a"

build/actors/node 1 0 50 "$d/lost" new drop >"$d/lost.log" & a=$!
build/actors/check lost "$(port "$d/lost.log")"
kill -KILL "$a"
wait "$a" || true
build/actors/node 1 0 3 "$d/lost" resume >"$d/recovery.log" & a=$!
build/actors/check recovered "$(port "$d/recovery.log")"
wait "$a"
```

On the tested Darwin arm64 build, the two-owner run completed ten requests at node 1, including one replay and a conflicting serial. Its final report had revision 8 and one settled outbound message. Node 2 completed four requests and one replay. Only actor 1:1 sent the increment that changed 2:0 to 13. After an abrupt process kill with a lost spawn acknowledgment, the new process restored revision 1, replayed the original PID and allocated the next slot exactly once.

The following checks are independent of network speed and port selection.

```sh
bin/enochc coverage tests/distributed.en
bin/enochc coverage tests/mesh.en
bin/enochc run tests/mesh_socket.en
bin/enochc run tests/mesh_runtime.en
```

The first two cover every function and both edges of every counted body decision in the pure models. They also exercise malformed packets, stale and conflicting serials, bad snapshots, queue limits, retained sends, duplicate replay and recovery escalation. These are coverage checks alongside universal source contracts. The live tests cover external effects separately. Neither proves the OS transport or physical persistence.

## Transport and trust boundary

[sysmesh.en](../bootstrap/sysmesh.en) emits the socket runtime in Enoch's native instruction vocabulary. `exchange(ip,port,bytes,timeout)Outcome` connects, writes through short sends, half-closes the write side, and reads through EOF. `meshSocket(op,ip,port,data,timeout)Outcome` owns one listener and one accepted connection. Operation 1 binds and returns an eight-byte little-endian port, 2 receives through EOF, 3 replies and closes, and 4 closes both handles. No raw socket descriptors cross into user code. A numeric dotted IPv4 address is required. Payloads are bounded to one MiB each direction. A shared deadline covers the steps of an exchange. `pauseMillis` permits delays of 0…60000 ms. Timeouts for send and receive operations range from 1…60000 ms.

The Enoch compiler verifies the instruction emitters and actor-state contracts. Link-time checks constrain runtime instruction, stack-frame and label shapes. Their proofs do not certify the machine implementations of socket syscalls, the filesystem, or a remote actor's decisions. The protocol checks the echoed request, PID and field bounds. It trusts the configured owner to execute the intended application.

