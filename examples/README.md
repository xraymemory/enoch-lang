# Examples

These programs are written in spells and packed to use few tokens. Packing removes comments, so the notes are here. After editing one, run `make pack`.

Run commands from the repository root. Arguments in brackets are optional and show their defaults.

## Start here

| Program | What it shows |
| --- | --- |
| [hello.en](hello.en), [hello.ens](hello.ens) | A program and a script |
| [search.en](search.en) | First match in an eight-element array, including duplicates |
| [life.en](life.en) | `life.en [4]` runs that many generations of a glider on a 16×16 board. Both coordinates wrap. Three neighbors give life, two keep it. |
| [life64.en](life64.en) | Life on an 8×8 board held in one integer, wrapping at the edges. The contract states the full rules for every cell, and the proof covers every board. `A` to `K` are the board shifted toward each of its eight neighbors. The rest adds them with full adders. |
| [website.en](website.en) | `website.en [8080] [4]` serves HTML pages, a JSON endpoint and 404s, and escapes text from the URL. The contract on `escape` rules out raw angle brackets for every input. |
| [web.en](web.en) | A smaller server with the same arguments |
| [compose.en](compose.en) | Map, filter, fold, scan and zip |
| [transfer.en](transfer.en) | Amounts are integer cents. Transfers never change the total. |
| [parallel.en](parallel.en) | Independent work, a nested generator and a checked result at the join |
| [alchemy.en](alchemy.en), [spells.ens](spells.ens) | The alchemical alphabet. These two are not packed. |

## Benchmarks Game

[Binary trees](benchmarks/binary-trees.en), [Fannkuch redux](benchmarks/fannkuch-redux.en) and [spectral norm](benchmarks/spectral-norm.en) are explained in [BENCHMARKS-GAME.md](../docs/BENCHMARKS-GAME.md).

## Concurrency and distribution

| Program | What it shows |
| --- | --- |
| [actors/dispatch.en](actors/dispatch.en) | `dispatch.en [workers=3] [capacity=5] [rounds=3]`. Message 0 issues a batch, 1 holds a balance, 2 appends audit entries. |
| [actors/ring.en](actors/ring.en) | `ring.en [actors=32] [hops=16] [workers=4]`. A token starts at every actor. Each visit is counted, then the token moves on. |
| [actors/router.en](actors/router.en), [routes.en](actors/routes.en) | A message protocol compiled into a verified branch tree. The macro receives syntax, and only the selected arm runs. |
| [channels/pipeline.en](channels/pipeline.en) | The coordinator owns the channels. Workers take immutable snapshots and return scalars. |
| [distributed/node.en](distributed/node.en), [send.en](distributed/send.en), [custom.en](distributed/custom.en) | Networked actors, covered in [DISTRIBUTED.md](../docs/DISTRIBUTED.md). `node.en ID PORT REQUESTS [CHECKPOINT\|- [resume\|new [drop\|normal [BIND [ID IP PORT]...]]]]` and `send.en IP PORT NODE SERIAL SLOT TAG VALUE [ARG1 ARG2 ARG3 PAYLOAD]`. For `send.en`, tag -1 spawns, -2 stops, -3 faults and -4 inspects. The default bind is loopback. |
| [mesh/demo.en](mesh/demo.en), [peer.en](mesh/peer.en) | `demo.en [PRIMARY_PORT [BACKUP_PORT [PAUSE_MS [SUPERVISOR_CREDIT]]]]` and `peer.en NODE PORT [corrupt]`, where `corrupt` returns a wrong state on purpose |

## Working with several agents

[quests/plan.en](quests/plan.en) is a program with three open bodies, and [quests/bodies](quests/bodies) holds an answer to each. It does not build until they are filled. See [QUESTS.md](../docs/QUESTS.md).

## Types and proofs

| Program | What it shows |
| --- | --- |
| [enums](enums) | Safe division, values with several shapes, and imported enums that are read only through their checked cases |
| [generic](generic) | Generic records, trait laws, exact vector lengths and collections with two sort orders |
| [refined](refined) | Domain, value and shape properties checked at calls and returns |
| [traits](traits) | Two named orders on one type, and associated types |
| [lemmas](lemmas) | Induction over wrapping arithmetic and over a finite table |
| [proofs](proofs), [terms](terms) | Native-code proofs and equalities on 64-bit words, including at overflow |
| [closed](closed) | Closed programs for solver-free replay |

## Metaprogramming and tools

| Program | What it shows |
| --- | --- |
| [macros](macros) | Macros receive syntax, not values. `twice!` repeats its argument, so an effect in it would happen twice. |
| [declarations](declarations) | Functions, specifications and tests generated from one invocation |
| [plugins](plugins) | Project rules, such as "every print takes an integer" |
| [live](live) | Two versions of a counter and of a page. Version 2 stores tenths and converts version 1 state once. |
| [bindings](bindings) | `caller.en` runs a provider at a path and subcommand fixed by the application. `invoke.en` launches any path it is given, so never expose it to untrusted callers. |

Files under `rejected/` and files ending in `.bad` or `.reject` must fail to compile. `regress.en`, `typechecks.en`, `shapechecks.en` and `rejections.en` are test drivers that take the compiler path as their argument where they need one.
