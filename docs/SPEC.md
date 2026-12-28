# Enoch 0.6 language specification

This document, [the grammar](grammar.ebnf), and [the verification rules](VERIFICATION.md) specify Enoch 0.6. Verification is mandatory before executable emission and execution. The self-hosted compiler checks contracts over the entire dependency closure and evaluates every closed test. The closed evaluator also checks the contracts on each concrete execution. A verified native image may erase contract evaluations, but retains explicit assertions. Generating an SMT request alone is not verification. Resource exhaustion and defects in the implementation are outside the mathematical semantics. See section 10 for concrete limits.

The [closed evaluator](../bootstrap/reduce.md) checks tests with a step budget and a serial task schedule. Native code supports parallel tasks, actors, process invocation, clocks, files and networking. The [memory profile](MEMORY.md) governs storage. The observable language values have no pointer identity.

## 1. Source and tokens

A source file is valid UTF-8. The self-hosted compiler reports zero-based **byte** offsets within a module, usually with the enclosing declaration name. LF advances the line. ASCII space, tab and CR are whitespace. Outside a string, `//` starts a comment through the character before the next LF or end of file. Comments do not consume the LF. No implicit Unicode normalization or case folding occurs.

Use longest matches for identifiers, integers, and the two-character tokens `!= == >= <= && || << >> //`. Use ASCII letters and underscores for portable identifiers. The self-hosted lexer validates UTF-8 and also accepts non-ASCII characters outside the reserved spell vocabulary. Only ASCII digits occur in integer literals. Leading zeros in decimal literals have no special meaning. Hexadecimal uses `0x`. The largest positive literal is `9223372036854775807`. The token pair consisting of unary `-` followed by integer magnitude `9223372036854775808` is the one additional signed literal.

Strings use double quotes. A source character other than LF, a double quote or backslash contributes its UTF-8 bytes. The escapes below give the other possibilities. The decoded sequence need not be UTF-8.

| Spelling | Bytes |
|---|---|
| `\\`, `\"` | Backslash, double quote |
| `\a \b \f \n \r \t \v` | 7, 8, 12, 10, 13, 9, 11 |
| `\xHH` | One byte, exactly two hex digits |
| `\OOO` | One byte, exactly three octal digits, value ≤ 255 |
| `\uHHHH`, `\UHHHHHHHH` | UTF-8 for a Unicode scalar value |

Reject invalid escapes, surrogate code points, and values greater than U+10FFFF. Escapes are decoded by the [Enoch scanner](../bootstrap/frontlex.en).

Outside parentheses and brackets, LF emits `;` if the last emitted token is an identifier, keyword, integer, string, `)`, `]` or `}`. Other LFs disappear. The grammar accepts separators before blocks and between contract clauses. Write a continuing operator at the end of a line. The line break in `return` followed by LF ends a bare return. Blocks admit a final simple statement without a separator. A compound statement needs no trailing separator. Array repetition uses an explicit `;`.

## 2. Modules and declarations

In a root file, `schema("name.txt")` inserts the bytes of an adjacent regular file as one string token before template and macro expansion. A filename in backticks is equivalent. The loader snapshots every distinct name once and charges its full size at each occurrence. An invalid path, forbidden file kind or failed read fails the compilation. The [embedding rules](EMBEDDED.md) define the filename alphabet, accepted suffixes and limits. An ordinary identifier followed by a backtick tag is an expression macro invocation with a single raw string argument. The special `re` tag keeps its regex semantics.

A program is a root file with the transitive closure of its `use` declarations. A relative path ending in `.en` resolves against the importing file's directory. Paths starting with `std/` name Enoch modules without an extension. The compiler reads them from `std/` relative to its working directory. Standard modules may import only standard modules. Resolve in depth-first source order, retain a file once by cleaned path or standard module name, and reject cycles. All declarations in this closure share a global namespace. Their order does not affect resolution. Tests run in dependency order and then in source order within each file.

[Spells](SPELLS.md) are the only written form of keywords, types and built-in functions. This document refers to them by name: `post` means the glyph `§`, and `len` means `λ`. The scanner rejects a source that writes one of these names in letters, and reports the glyph to use. `★※☴²↑6` groups as `★(※(☴(²,↑(6))))`. Prefix arities are in [the compiler table](../bootstrap/frontspell.en). Explicit parentheses select an ordinary argument list, including overloaded arities. An initial top-level `post` introduces a script’s implicit `main`. A separator terminates each clause. `emits` specifies typed output events in order.

The language elaborates [type templates and refinements](TYPES.md), [lemmas and induction](PROOFS.md) and [syntax transformations](MACROS.md) before checking the concrete program. Every specialization, including generated trait laws and refined type domains, has ordinary proof obligations. An unused template fails expansion. An unused concrete function is checked even when omitted from the final image.

A root `მ "library.en"` selects a separate verified transformer module. `name!(args)` supplies expression syntax, `ჩ name¬(args)` supplies a statement transformation and `Д name¬(args)` generates declarations. `quote` and `splice` build syntax data. Generated local binders use a private namespace. The expander validates binding and declarations before the final type and effect checks. A [project plugin](PLUGINS.md) inspects the expanded tree with annotations and can reject the program. Its result cannot discharge an application obligation.

A function whose body is the word `quest` is an [open quest](QUESTS.md). The compiler rejects it, and `enoch-quest` checks the code around it. A body of `todo`, optionally followed by an expression, returns that expression or the zero value of the result type. A name followed by `{` at declaration start defines a record. A name followed by `(` defines a function. Omitted field, parameter, and result types independently default to `i`. Thus `f(a,b s)` takes an integer and a byte string and returns an integer. Attributes `pure`, `spec`, `gen` and `test` have the meanings below. A `test` takes no arguments, has no return value and cannot be called. A root for native execution must contain one `main()i` in its closure, without a precondition. Main cannot be a test, generator, specification or ordinary call target. A library needs no main.

Records have at least one field and no duplicate field names. Values have no references, aliasing, null, implicit conversions, uninitialized state or pointer identity. Record types are nominal. Recursive value types are invalid. The global declaration namespace excludes builtin function and type names. Locals, fields and declarations have distinct lookup contexts. A syntactic call always resolves globally.

## 3. Values and static judgments

Let `I = {z ∈ ℤ | −2^63 ≤ z < 2^63}`, `B = {false,true}` and `S = ⋃(0≤n≤2^31−1) {0,…,255}^n`. The value interpretation is

```text
V(i)       = I
V(b)       = B
V(s)       = S
V(f64)     = IEEE 754 binary64 values
V([n]T)    = V(T)^n                       1 ≤ n ≤ 65536
V([]T)     = finite sequences of V(T)     0 ≤ length ≤ 2^31−1
V(R)       = V(T₀) × … × V(Tₘ₋₁)          in declared field order
Frame      = record(used i, out s, close b)
Outcome    = record(ok b, data s, error s)
```

Task handles are local capabilities and never members of `V`. `Γ` maps active names to an immutable or mutable binding with a unique slot and type. `Δ` contains record layouts and function signatures. The expression judgment `Δ,Γ ⊢ e : T ! E` combines the rules below with the union of the direct effects and the effects of all operands, including both arms of a conditional. Type checking visits even branches that cannot execute.

| Form | Premises | Result |
|---|---|---|
| Literal or variable | Declared in `Γ` or a literal above | Its type |
| `R(e₀,…,eₘ₋₁)` | Exact field types, in order | `R` |
| `f(args)` | Ordinary function, exact arity and types | Declared output |
| `[a,…]` | At least one element, all same `T` | `[count]T` |
| `[a;n]` | `a:T` and integer literal count | `[n]T` |
| `a.f` | Record declares `f:T` | `T` |
| `a[k]` | `k:i`, array, vector or string | Element type or `i` for a byte |
| `a[l:h]` | `a:s` or `a:[]T`, both indices `i` | Same sequence type |
| `+` | Both `s`, both `i` or both `f64` | Same |
| Unary `-` and binary `- * /` | Same numeric type | Same |
| Unary `~`, `% << >> & ^` and bitwise OR | All `i` | `i` |
| `< <= > >=` | Same numeric type | `b` |
| `== !=` | Same scalar type `i`, `b`, `f64` or `s` | `b` |
| `!`, logical conjunction and disjunction | All `b` | `b` |
| `p?a:b` | `p:b`, both choices same `T` | `T` |
| `all(k,l,h,p)`, `any(k,l,h,p)` | See section 6 | `b` |

Builtin signatures appear in section 8. A handle can occur only in the `await` rule of section 7. Conditional choice associates right. Other binary operators associate left. Prefix operators associate right. The complete precedence order appears in the grammar.

### Statements and scope

In `x=e` where `x` has no active binding, check `e` first, then introduce a mutable local with its type, scoped to the current block. Otherwise update the existing binding. No explicit binder may shadow an active binding. Function parameters, loop binders and quantifier indices are immutable. A field or array element update needs a mutable local root and exactly matching right-hand type. String bytes cannot be assigned. Result, parameters and locals do not share mutable storage.

A conditional or condition loop requires `b`. Each branch and loop body has its own scope. A statement expression discards its value. Only the final top-level expression statement of an ordinary function becomes `→ e`, even when followed by a separator. A function must return its declared type on all syntactic fallthrough paths. A return terminates a path. An if terminates precisely when both arms terminate. No loop is assumed to terminate a path for this analysis. Main alone gets `→ 0` on fallthrough. A statement after unconditional termination is ill-typed. Generators may fall through or return without a value. Tests allow neither explicit return nor yield.

Calls form a graph including generator uses, async targets, specification functions and transport and actor callbacks. Reject cycles involving more than one function. Self-recursion is allowed only for ordinary functions. The checker propagates effects through calls. External effects include printing, command-line inputs, network service, files, solver calls, process capture, wall time and actor scheduling. Pure code may use structured parallelism but cannot perform external effects. Declared pure functions, generators, spawned functions and transport and actor callbacks must be pure. Additional rules for specifications appear in section 6.

## 4. Expression semantics

Write `⟦e⟧(σ,ω) = (v,ω′)` for evaluation in store `σ` and external world `ω`. A failure produces `Trap(position,reason)` and no later steps on that path. The world supplies immutable argv, an append-only output trace, nondeterministic transport events and a scheduler. Expressions cannot change the caller's ordinary store. Syntactic binders extend it with fresh slots. Evaluate every operand **once in left-to-right order**, carrying the world forward, with these exceptions.

* `p&&q` evaluates `q` only if `p` is true. `p||q` evaluates `q` only if `p` is false.
* `p?a:b` evaluates only the chosen arm.
* Finite quantifiers evaluate the predicate once per index in increasing order.
* The fourth argument of `serve` names a function. Its body runs only on a callback.
* `async` and `await` are elaborated as statements under section 7.

Constants denote themselves. A variable reads its slot. A record or array literal forms the ordered product of its values. Repetition evaluates its operand once and copies that value. Projection selects the designated component. Indexing requires `0 ≤ k < length`. Slicing requires `0 ≤ l ≤ h ≤ len(a)` and returns bytes at indices `l,…,h−1`. Violations trap. Byte concatenation `x+y` traps when the sum of the lengths exceeds `2^31−1`. Equality is mathematical equality in the scalar domain. In particular, string equality compares length and every byte.

### Machine arithmetic

All equations below have mathematical intermediates. `mod` always returns a nonnegative residue for a positive modulus.

```text
U(x) = x mod 2^64
W(x) = ((x + 2^63) mod 2^64) − 2^63
k(y) = U(y) mod 64
Q(x,y) = sign(x) · sign(y) · floor(|x| / |y|)    when y ≠ 0
```

Addition, subtraction, multiplication and negation give `W` of the mathematical result. Division gives `W(Q(x,y))`. Remainder gives `x − Q(x,y)·y`. Both trap on zero divisor. Thus `−2^63 / −1` gives `−2^63` and its remainder is zero. Bit operations act pointwise on the 64 bits of `U` and use `W` to interpret the result. Left shift gives `W(x·2^k(y))`. Arithmetic right shift gives `floor(x/2^k(y))`. Order is signed. Overflow never grants the optimizer permission to assume a branch is unreachable.

Binary64 expressions use IEEE operations rounded to nearest with ties to even. Both signed zeros are excluded as divisors. Ordered equality equates signed zeros but not NaNs; `sameReal` instead distinguishes signed zeros and treats NaNs as one class. The compiler converts decimal literals using integer rounding, rejecting literal overflow. `real(x)` rounds a signed integer to binary64; `integer(x)` requires `−2^63 ≤ x < 2^63` and truncates toward zero.

## 5. Control and calls

A statement transforms `(σ,ω)` to a new pair and a control value. Control values are `next`, `→(v)`, a suspension `yield(v,κ)`, or a trap. `κ` contains the remaining statements, loop positions, arguments and local slots. A block threads `next` into its successor. It propagates other control values, with the rest of the block stored in `κ` on suspension. Remove block bindings on ordinary exit. In the absence of a final outcome, the trace is the limit of its finite prefixes.

* **Assignment** evaluates target indices from the root outward, checking each bound before the next index, evaluates the right side, and replaces the selected component by rebuilding its product path. No earlier copy of the root changes.
* **Conditional** executes just the block selected by the condition.
* **Return** evaluates the value and checks all applicable postconditions before returning. **Assert** evaluates its predicate and traps if false.
* **Call** evaluates arguments, creates a fresh store of immutable parameter copies, checks preconditions in source order, checks an optional measure, then executes the body. Restore the parent store on return and deliver the returned value. A recursive edge with a measure must decrease it. The callee returns only a value, never any of its bindings.
* **Condition loop** checks invariants in order at the head, including before the first test. If the test is false, exit. Otherwise evaluate an optional measure `d` and require `d≥0`. Run the body. On `next`, require the re-evaluated measure to be strictly smaller than `d` if present, then repeat from the head. An early return has no back edge.
* **Collection loop** evaluates its array or string once, taking a snapshot `A`. Let `k=0`. At the head, the optional index binder denotes `k` and is visible in the invariants. Check the invariants. Exit if `k=len(A)`. Otherwise bind the element to `A[k]` and execute the body. On `next` increment `k` and repeat. The element binder is visible only in the body. A string yields integer byte values. No explicit `dec` is permitted here.

## 6. Contracts and quantifiers

`pre`, `post` and `inv` require boolean expressions. One optional `dec` is integer-valued. Contracts may use immutable reads of currently in-scope ordinary values, operators, constructors, quantifiers, pure builtins and `spec` calls. They cannot spawn, await or call ordinary functions. A `spec` function consists of one expression or one value return using this same vocabulary, with no attached contracts and no recursion. It is a transparent definition usable in code and proofs.

Evaluate preconditions at entry. A function measure, when present, must be nonnegative at entry. Each postcondition has access to the original parameters and to `result`, which denotes the returned or yielded value. Invariants have access to locals in scope at the loop head. A false check or undefined contract expression is a failure. Checked test reduction evaluates these conditions; native code can eliminate proved contracts but retains explicit `assert` checks.

For `all(k,l,h,p)` or `any(k,l,h,p)`, check `l,h:i` in the outer environment and `p:b` with a fresh immutable integer `k`. These expressions use the contract vocabulary. Evaluate `l,h` once. Form the booleans `p[k←j]` for **every** integer `l≤j<h`. All must be defined, even if the result is already known. `all` is their conjunction with empty identity true. `any` is their disjunction with empty identity false.

## 7. Parallel tasks and coroutines

**Task rule.** Only `t=async f(args)` with fresh `t` introduces a handle. Evaluate the argument expressions in the parent. The child receives immutable value copies and a fresh store. It may run concurrently, on another thread or inline. It computes a single pure result or traps. A join waits until that result is available. In the lexical block that created the handle, `await t` must be the entire right side, statement expression, returned expression or yielded expression. It consumes `t` exactly once.

The checker tracks an outstanding set per block. A join requires membership in that block's set, then removes the member. Leaving the block requires its set to be empty. Returning or yielding requires all active sets to be empty after evaluating the result. Handles cannot be copied, stored, passed, reassigned, captured by another task or consumed in an inner block. A loop therefore completes every iteration's children before its back edge. No child has access to a parent handle.

For terminating, nontrapping pure computations, every allowed scheduling order yields the same values. The standalone compiler permits up to eight live scalar task workers. Linux workers use guarded thread stacks, separate allocation contexts and protected borrowed inputs. macOS uses child processes with copy-on-write memory. [Both backends](TASKS.md) publish one scalar result per task and recover worker storage when joined. Aggregates, nested tasks, actor-turn tasks and resource-limited launches use an inline schedule. No relative timing guarantee is given for concurrent failures. Waiting and external scheduling are subject to the progress assumptions in the verification document.

**Generator rule.** `gen g(args)T` denotes a suspended producer of zero or more values of `T`. Its only use is `for v in g(args) … { … }`. Evaluate arguments once. At each consumer loop head check its invariants, then start or resume the producer. The first start performs the generator's entry checks. A yield evaluates its operand, checks generator postconditions with that value, and suspends immediately after the yield. Bind the value to `v` in the consumer body. On consumer `next` repeat the head. Generator return or fallthrough ends the loop. Returning from the consumer discards the suspended continuation. There is no cleanup code or live unjoined task at a suspension. A consumer may itself be a generator. No explicit index or `dec` belongs to this kind of loop.

## 8. Builtins

The following are common primitives. `bin/enochc spells --json` lists the glyph vocabulary and prefix arities. See the [syntax rules](MACROS.md) for quotation and expansion and the [platform library](PLATFORM.md) for native effects.

| Signature | Meaning |
|---|---|
| `len(s) i` or `len([n]T) i` | Byte count or array length |
| `find(s,s) i` | Least starting index of the second contiguous sequence in the first, −1 if absent, 0 for an empty needle |
| `starts(s,s) b`, `ends(s,s) b` | Prefix or suffix, including the empty sequence |
| `lower(s) s` | Add 32 to each byte in 65…90, leave all other bytes unchanged |
| `trim(s) s` | Drop the longest prefix and suffix consisting only of bytes 9 and 32 |
| `number(s,i) i` | Parse an optional ASCII minus followed by one or more ASCII decimal digits. Use argument two on any mismatch or value outside `I` |
| `str(i) s` | Canonical decimal, one minus for a negative, no redundant leading zeros, `"0"` for zero |
| `str(b) s`, `str(f64) s`, `str(s) s` | Boolean text, the binary64 print representation without LF, or the original byte sequence. Signed zero is preserved. |
| `isolate(T) T` | Evaluate the operand once and return its value. The runtime may reclaim region-local storage while preserving every reachable result component. |
| `byte(i) s` | Single byte. Trap unless the value is in 0…255 |
| `arg(i) s` | One-based program argument, empty when outside the supplied vector. Effect `env` |
| `print(T) i` | For scalar `T`, append bytes followed by LF to the output trace and return zero. Integers use `str`, booleans use `true` or `false`, strings are raw. Effect `io` |
| `serve(i,i,i,handler) i` | Enter the transport relation in section 9. Effect `net` |
| `actors([]i,[]Mail,i,i,i,receiver) ActorReport` | Bounded actor dispatch; see below. Effect `schedule` |
| `vec(T) []T`, `push([]T,T) []T`, `setAt([]T,i,T) []T` | Empty vector, persistent append and replacement at a checked index. Vectors support `len`, indexing and half-open slicing. |
| `indices(i) []i`, `map`, `filter`, `fold`, `scan`, `zipWith`, `reversed`, `sum`, `product` | Finite sequence operations. Named callbacks are transparent `spec` functions. `scan` stores the accumulator after each item. `zipWith` stops at the shorter length. |
| `real(i) f64`, `integer(f64) i`, `finite`, `isNan`, `sameReal` | IEEE binary64. Integer conversion truncates only in range; `sameReal` distinguishes signed zeros and identifies NaNs. |
| `matches(literal,s) b` | Whole-string byte automaton. The native compiler accepts a [bounded pattern dialect](../bootstrap/regex.md). |
| `argc() i`, `argv() []s`, `target() s` | Argument count, immutable argument vector and compilation target. Argument access has effect `env`. |
| `read(s) Outcome`, `save(s,s,i) Outcome`, `solve(s) Outcome` | Read bytes, atomically save a file with the specified mode, or obtain an external solver transcript. `Outcome{ok b,data s,error s}` is data, never proof authority. |
| `capture(path s,args []s) Outcome`, `host(path s,args []s) Outcome` | Launch an executable with explicit argument boundaries. No shell or PATH lookup is implicit. Success requires a normal zero exit. The output limit is 32 MiB. |
| `capture(path,args,input,ms[,merge])` and the corresponding `host` overload | Supply binary stdin and a timeout of 1…600,000 ms. `merge` defaults to true. False suppresses stderr in the child and captures stdout alone. |
| `capture(path,args,input,ms,merge,report)` and the corresponding `host` overload | A false report flag preserves the five-argument policy. With a true flag a successful capture contains the four-byte little-endian kernel wait status followed by up to 33,554,428 output bytes. [The typed interface](PLATFORM.md#retaining-diagnostics-from-a-child) retains nonzero exit diagnostics and separately reports child success. |
| `osCall(key s,a s,b s,n i) Outcome` | Select an [approved operation](../bootstrap/osnames.en) by literal name. Runtime arguments have no authority to choose a syscall. |
| `exchange(address s,port,data s,ms[,datagramLimit,ipv6]) Outcome` | A deadline-bound TCP exchange or one connected UDP request and response. See [networking](PLATFORM.md#networking) for the wire representation and limits. |
| `meshSocket(op,address s,port,data s,ms) Outcome` | Stateful TCP or UDP operations on a process-owned endpoint. No raw descriptors are passed through the source API. |
| `pauseMillis(i) i` | Wait from 0 to 60,000 ms. A nonzero status reports failure. |
| `wallMicros() i` | Wall-clock microseconds or −1 on failure. The clock can move backwards. Effectful. |
| `join([]s,s) s`, `little(i,i) s`, `unlittle(s,i,i) i` | Join byte strings or encode and read little-endian integer fields. |
| `scatterI(i,[]i,[]i,i) []i`, `scatterS(i,[]i,[]s,s) []s` | Construct dense lookup vectors from index/value pairs and a default. |

### Actor dispatch

`actors(states,inbox,workers,capacity,rounds,receiver)` uses the ordinary `Mail`, `Turn` and `ActorReport` records from `std/actors`. State is one signed word per logical actor, and envelopes carry destination, sender, tag and value. An initial sender is −1. A pure `receiver(me,state,m Mail,n)Turn` handles one delivery. A turn commits a new state, stops, or resets to the initial state, and sends zero to eight messages attributed to `me`. Invalid senders and destinations are rejected, not silently rewritten.

The scheduler drains a finite queue per round. Each live recipient handles its own messages FIFO. Distinct recipients may run simultaneously. Outboxes concatenate in **input position, then send position** order, not worker completion order. New mail first becomes eligible in the next round. Messages for stopped actors count as drops. Status 0 means quiescence; 1 invalid input; 2 round limit; 3 next queue over capacity; 4 worker/setup failure. A capacity failure reports the entire pending count without executing a partial round. Status 1 or 4 returns the original states and no committed turns. The primitive schedules a local batch. [Distributed actors](DISTRIBUTED.md) add network delivery, dynamic spawning, receipts, checkpoints, restart policies and supervision in the library. See the [laws and runnable examples](ACTOR-LAWS.md).

## 9. Transport relation

`serve(port,workers,limit,h)` requires a pure, ordinary `h(s)Frame`. A port outside 0…65535, workers outside 1…64 or limit outside 1…1,048,576 yields 1 without callbacks. Port 0 requests an ephemeral port. The native binding accepts IPv4 TCP on `127.0.0.1`. Startup or service failures can yield 1. A normal external stop yields 0. A running service may continue indefinitely.

The world chooses connection openings, incoming byte sequences, positive fragment sizes, write availability, disconnects, timeouts, shutdown, and an interleaving of independent connections. For a single connection let `D` denote buffered input and `W` the unsent suffix of prior output. Initially both are empty. A connection step is one of

1. Append incoming bytes to `D` without exceeding `limit`.
2. When `D` is nonempty and output capacity is available, compute `h(D) = (u,Y,c)`. Require `0≤u≤len(D)`, `len(Y)≤1048576` and `u>0 ∨ c ∨ len(Y)=0`. A checked transport drops the connection on violation. Otherwise append `Y` to `W`, remove the first `u` bytes of `D`, then follow the rules below.
3. Write a prefix of `W` in order and remove exactly that prefix. A transport error may discard the connection and remaining data.
4. Stop or expire the connection. An external stop may leave queued bytes unsent.

When `c` is true, never invoke `h` again on this connection and close after draining pending output, subject to external failure. With `u=0` and `c=false`, wait for additional bytes or drop a full input buffer. Otherwise, process the remaining suffix in order. Implementations may batch frames. They may pause reads until queued writes drain. This relation specifies safety of byte order and consumption, with no promise of delivery, fairness, latency or HTTP compliance. HTTP is a [library of Enoch functions](../std/http.en).

### Interactive evaluation

`eval` admits one closed, pure scalar expression. `repl` admits one cell per input line. A definition must be a record, `spec`, `pure` function or closed test. Other cells bind a name, assert a condition or query a value. Definitions are checked ahead of the ordered value bindings. An edit replaces the matching declaration or binding at its existing position. A new assertion persists after verification. A query has no effect on stored source.

For a candidate revision, construct a pure function containing the checked statements and an explicit zero result. Verify that function, the definitions and all closed tests. Reduce the statements in order in a fresh store. An error at any step leaves the active source and previous revision unchanged. Successful results are displayed from the reduced value before its storage can be reclaimed. Undo exchanges the two revisions. See [live programs](LIVE.md) for limits and the separate native execution path.

## 10. Implementation profile

* `interpret FILE` and `-i SOURCE` apply the ordinary source proof gate and reduce the checked entry with the supplied argument vector. The [interpreter](LIVE.md#direct-interpretation) releases its buffered output only on successful evaluation. Reaching a native-only effect, a failed check or an exhausted fuel budget is a refusal.
* The command-line exit status for `main` is its result modulo 256. A direct native trap writes a diagnostic and exits with status 70. Compiler diagnostics use status 1.
* Nesting budgets are implementation limits, not recursion theorems. `enochc` uses 128 for expressions and statements and 256 for spell expansion. Fixed arrays have 1…65536 elements. Each composite type costs at most 512 KiB in the conservative layout model. This does not guarantee stack space for arbitrary combinations or recursion.
* Standalone output is 64-bit native code on `darwin-arm64`, `linux-arm64` or `linux-amd64`, using the operating system directly. The socket runtime polls up to 4096 live connections per worker with a 15-second inactivity cutoff. Actor workers are processes; the number of actors is independent of the worker count. A user `async` task may run inline. Resource and OS limits may be lower.
* Source-level guarantees presume sufficient memory, stack, file descriptors and execution time, a correct compiler and runtime, and an environment satisfying section 9. See [verification scope](VERIFICATION.md) and the [bootstrap notes](BOOTSTRAP.md).

