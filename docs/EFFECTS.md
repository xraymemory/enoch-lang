# External requests in the machine proof

The compiler compares a program's interactions with the outside world. It checks the operation, every argument, the path condition and the ordering of requests. This includes the return of a request whose value the caller ignores. The environment supplies a fresh reply or stops at each step. Two calls with the same inputs can receive different replies.

For each site, the checker asks whether either side could issue the wrong request, skip an active request, change the handler or return a different result when given the same sequence of replies. It checks the mismatch formulas for all words allowed by the model. A single counterexample blocks the build.

## What a reply means

The symbolic [effect record](../bootstrap/certeffect.en) contains the pre-call path. A separate Boolean determines whether the environment returns at all. When it does return, an `Outcome` whose `ok` field is false is a normal result. User code handles it explicitly. Machine and source may use the same arbitrary return word only under the obligation that their events match.

This is a conditional trace argument. The runtime must implement its declared ABI, immutable values must have valid representations, and corresponding environmental choices must agree. Programs run at different times can observe different process IDs, clock values, file contents and network traffic. A successful request alone establishes no theorem about a server, executable or external proof solver.

| Source operation | Machine check |
| --- | --- |
| `read`, `save` and `solve` | Correct operation and string arguments, with the requested file mode for `save` |
| `osCall` | [Independent mapping](../bootstrap/certeffectshape.en) from a literal operation name to its specific entry, with the other three operands in order |
| `host` and `capture` process calls | Entry with two, four, five or six arguments, including input, deadline, error-stream choice and status-report mode where applicable |
| `wallMicros` and `pauseMillis` | Distinct clock and delay operations |
| `exchange` and `meshSocket` | Endpoint, payload and policy arguments. The four-argument transport also has to set the implicit defaults correctly |
| `serve` | Port, worker count, capacity and the exact address of a checked `(s)Frame` function. A different function with the same signature fails equivalence |

### Callback dependency

A service is eligible only if its handler and every ordinary dependency of the handler are eligible. The receiver is resolved independently from the source name. The machine must materialize its code address in the callback register immediately before calling `serve`. The proof treats transport scheduling as part of the platform contract. It does not prove eventual availability or successful packet delivery.

### Reviewed runtime

The [ABI checker](../bootstrap/certabi.en) compares the decoded executable prefix against a [frozen table](../bootstrap/certabitable.en) for the selected architecture. It verifies each register, opcode, immediate, internal target and syscall number in every retained routine. It also checks ordering, section boundaries, fall-through edges, internal transfers and the runtime's fixed data bytes. Code generation can drop unreferenced routines. It cannot supply a user-defined label in place of a runtime entry.

The [table reader](../bootstrap/certabiread.en) decodes an instruction header and a variable-length signed word. It refuses missing digits, trailing continuation bits and redundant high zero digits. Table equality is an identity check against a trusted implementation. Proving its complete behavior from the OS semantics remains separate work.

After an intentional ABI change, `tools/runtime-abi.en` can propose a replacement. Review the change to the implementation and compare the proposed table with the committed reference. The build and test commands never overwrite the reference. No foreign toolchain or host-language runtime is involved.

## Reproduce

```sh
bin/enoch build examples/web.en --keep-all --require-equivalence -o build/web
bin/enoch attest examples/web.en --keep-all --image build/web
bin/enoch certificate examples/web.en --keep-all -o build/web.smt2
bin/enoch-replay build/web.smt2
bin/enoch run tests/backend-effect-guards.en
make web-bench
```

[The negative tests](../tests/backend-effect-guards.en) reassemble each altered image, including fresh relocations and signatures. The byte decoder must succeed before the semantic rejection is counted. No modified image is executed. The [HTTP client](../bench/web/client.en) separately tests the running server, including complete response bytes and ordering on pipelined connections.
