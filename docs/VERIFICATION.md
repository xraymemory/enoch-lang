# Verification in Enoch 0.6

Use the same source for checks, proofs and execution.

```sh
bin/enochc verify examples/search.en
bin/enochc test std/actorbatch.en
mkdir -p build
bin/enochc verify examples/web.en -o build/web.smt2
z3 build/web.smt2
bin/enochc build examples/web.en -o build/web
```

The last command checks the in-memory dependency closure and compiles from those checked nodes. Every attempt regenerates its obligations. A failed proof prevents publication. `smt` exports diagnostic requests. `verify -o` records the actual requests after success. A saved script has no authority to authorize compilation. Plugins and transformer modules must pass their own checks before the expanded program is considered.

Each function and each actor receiver gets a fresh context. [The source driver](../bootstrap/stream.en) uses groups of up to 32 functions or receiver checks. Generated binder definitions take all active indices as explicit arguments. The expected answer for each obligation is recorded separately from solver input. Accept only a successful process with every response present, in order and with the expected polarity. After all groups succeed the [closed evaluator](../bootstrap/reduce.md) runs the tests on the same tree.

Transformers, plugins and application scopes are separated by `(reset)` in a combined replay. `bin/enoch-replay FILE.smt2` submits complete contexts in windows and rejects a mismatch, unknown or malformed answer. This tool reads the query annotations in the supplied file. Only the compiler builds its expected answers directly from checked source, translation scope and generated challenges.

The machine checker keeps a separate count of goals. Each group sent to an independent solver ends in `(exit)`. The saved combined replay instead has a `(reset)` between groups. An explicit unresolved answer can trigger a retry with a longer timeout. A failed solver, malformed reply, wrong count, or counterexample cannot authorize an image. The first bit-vector tactic has 900 ms for equality propagation and direct SMT reasoning before it can fall back to bit-vector expansion.

## Claim and scope

The checker targets total correctness of ordinary Enoch computations relative to contracts, environment and resources. For every non-test function, including imported functions, it generates obligations for

* safety of executed expressions and contracts, including indexing, slicing, division, remainder, byte construction and string length,
* preconditions of each call and postconditions of each return or yield,
* every explicit assertion reachable on the modeled paths,
* invariant initiation, preservation, and well-founded termination of condition loops and direct recursion,
* the transport obligations below.

The static checker separately enforces types, effect restrictions, value isolation and structured joins. A generator postcondition constrains **each value yielded**. It can hold vacuously for a generator that yields nothing. The checker uses the fact that each generator execution is finite under its own proof and the progress assumptions below. It makes no general inference about the number or order of yields.

An ordinary function or generator must have a postcondition mentioning `result`. A transparent, nonrecursive `spec` instead supplies its defining expression. The proof gate checks that the input domain is consistent and that postconditions exclude some candidate result, either by a direct scalar constraint or by a separate solver probe. Satisfiability in an abstract model is not proof of a concrete witness or of specification quality. The checker cannot infer what the author meant. To establish a functional requirement, state it. For example, [search.en](../examples/search.en) specifies first occurrence and absence, [transfer.en](../examples/transfer.en) specifies the exact changes and total, and [web.en](../examples/web.en) specifies routing outcomes. No finite test suite alone establishes those universal statements.

Closed tests are not universal SMT obligations. **Every test in the dependency closure must reduce successfully before execution or executable emission.** Tests cannot perform external effects, and exhausted fuel, a failed assertion or an undefined operation blocks the build. They can exercise a particular example whose result a modular contract intentionally leaves open. Test bodies do not run in the resulting application. `enochc test` checks the whole module and requires at least one test. A test never justifies a production assumption. Ordinary builds do not require a minimum number of tests. `enochc coverage FILE` adds a strict [closed-test coverage policy](../bootstrap/reduce.md#strict-closed-test-coverage): enter every function and take both edges of each counted body decision. It fails on a miss, including `main`, which pure tests cannot invoke. It does not assert coverage of every combination of paths. `make test` exercises a completely covered pure fixture, incomplete coverage refusals, and a separate native integration suite.

## Judgment

For a checked function `f` a symbolic state is `(P,ρ,r)`. `P` is its reachability predicate, `ρ` maps source slots to immutable SMT terms, and `r` is the current postcondition result. Let `H` denote the ordered stream of accumulated assumptions. The core operations are

```text
assume(P,A)      append P ⇒ A to H
require(P,A)     ask whether H ∧ P ∧ ¬A is satisfiable
                 only after UNSAT append P ⇒ A to H
branch(P,C)      P ∧ C
fresh(T,P)       new constant x:T, then assume(P,Well(T,x))
```

A failed, timed-out, unknown, malformed or missing solver response cannot discharge a required obligation. The driver chooses an SMT search order per independent context. That choice does not change the statement. It requires unsatisfiability of every negated safety or correctness obligation. Precondition consistency probes use the opposite polarity. They reject a provably empty domain and also fail on an unknown answer. Satisfiability in an overapproximation alone does not establish that a concrete input exists.

At entry introduce fresh typed parameters. Assume each precondition only **after** checking its own evaluation with the previous preconditions in scope. Probe joint consistency when there are preconditions. For a declared measure, prove it is defined and nonnegative. Symbolically execute the body once. A return evaluates its expression and requires every postcondition in order with `result` bound to that expression. Its continuation path becomes false. A yield checks the same postconditions and continues symbolically. A return from a generator supplies no value and ends that path.

### Expressions and paths

The expression translation `E(P,ρ,e)` returns a term and appends guarded hypotheses or obligations while traversing the operands in language order. The static judgment fixes every sort. The implementation uses fresh named definitions for sharing, and mathematical integers with `W` from [the specification](SPEC.md) at every wrapping operation.

| Source operation | Symbolic operation or extra requirement |
|---|---|
| Scalar or variable | Literal or `ρ(x)` |
| Product construction and field | SMT datatype constructor or selector |
| Fixed array | Constant array and ordered stores, with checked selects |
| Component assignment | Evaluate indices once and require range membership. Rebuild constructors and stores along the path |
| `x+y` for bytes | Require `len(x)+len(y)≤2147483647` and form the concatenation |
| `x[k]` | Require `0≤k<len(x)`. A byte is in 0…255 |
| `x[l:h]` | Require `0≤l≤h≤len(x)`. The result has length `h−l` |
| Integer `+ - *` or unary minus | `W` of the mathematical expression |
| `x/y` and `x%y` | Require `y≠0`. Use signed truncation as defined in the language, including the minimum-integer case |
| Bitwise operations | Convert to 64-bit vectors, mask shift distances by 63 and interpret the output as signed |
| `p?a:b` | Evaluate the arms under `P∧p` and `P∧¬p` respectively, combine by `ite` |
| `p&&q` or `p||q` | The corresponding lazy conditional with one constant arm |
| `✔ p` | `require(P,E(P,ρ,p))` |
| `all` and `any` | Universal implication or existential conjunction over the domain `l≤k<h` |

Inside a bounded quantifier every safety obligation and derived fact is universally closed over all enclosing binders under their domain guards, even for `any`. This accounts for strict evaluation of all iterations. A `spec` definition is substituted with actual parameters and independently checked as a total function.

An if evaluates its condition `C` and forks immutable copies of the environment. The continuation path is the disjunction of the two surviving paths. For every preexisting slot where both branches survive, join with `ite(C,ρyes(x),ρno(x))`. If one branch always returns, use the surviving environment. Variables introduced inside a branch do not escape.

### Calls and induction

For an ordinary call, evaluate arguments once, substitute these for the callee's parameters, and require the preconditions in order. For a direct recursive call additionally require the callee's measure to be strictly below the current invocation's entry measure. Missing recursive measures fail verification. The call graph has no mutually recursive components. This gives an induction order by dependency, then by nonnegative measure.

A `spec` is a transparent single expression. Ordinary functions use a fresh typed result constrained only by their postconditions, with actuals and result substituted. Those guarantees are justified by checking the callee's body for every permitted input. A false summary prevents the whole program from verifying, regardless of whether the caller happened to use it. There is no user-level `assume` statement or unchecked external-function declaration.

A task application is translated at launch as an ordinary pure call. Its symbolic value is retrieved at join. No thread can write a caller's store, send an external effect, observe a shared mutable value or hold an outstanding join across a suspension. Thus in an execution free of traps and resource failures reordering task reductions with parent reductions preserves data and trace. The sequential proof applies to every such interleaving. Termination assumes the scheduler eventually runs each started computation.

### Loops

Let `M` be the set of outer slots assigned anywhere in the body, including updates to fields, arrays and nested loops. Compute it statically by slot identity. For a condition loop, let `I` denote the ordered invariants, `C` its guard and `d` its required integer measure.

1. Check definition and truth of `I` on entry.
2. Replace **only** slots in `M` by fresh typed symbols and assume `I` in this arbitrary head state. The base and preservation checks justify definedness of the invariant expressions themselves.
3. Check the guard. On `I∧C` require `d≥0`. Save `d` and check one symbolic iteration.
4. On every surviving back edge, require that `I` is defined and true and that the new measure is defined and strictly below the saved one. Early returns follow the function's return rule.
5. Continue after the loop from the arbitrary head restricted to `I∧¬C`. No body unrolling bound is used.

A finite collection loop instead retains the original source term `A` and uses a cursor initialized to 0, arbitrary in `[0,len(A)]` at the head, incremented on a back edge and equal to `len(A)` on exit. Its built-in rank is `len(A)−cursor`. For a generator loop check the generator preconditions **once** on the original arguments. At a fresh head choose whether a value exists. On the yielding path only, introduce a typed value satisfying the generator's postconditions. Prove the loop invariant for every permitted value. On the exhausted path use only the head invariant. This covers empty producers and consumers returning early.

## Byte strings, records and arrays

The default encoding represents byte strings by an uninterpreted sort with a length function and distinct literal tags. Equal operands imply equal results. It records exact lengths for concatenation, lowercase conversion and slicing, bounds for trim and decimal formatting, and exact range laws for searches and prefix tests. Selected ground operations on literals are evaluated directly. A successful proof in this abstraction holds regardless of any additional details of the byte contents. For binary64 the verifier uses the solver’s IEEE floating-point theory. It checks both signed zero divisors and the input range for truncation to a signed machine word.

When byte facts are insufficient, a second encoding uses SMT strings with one character per **byte**. A source UTF-8 character can therefore occupy several SMT characters. Operators use sequence concatenation, substring, index-of, prefix, suffix, character codes, decimal conversion and recursive ASCII lowercase/trim definitions. Unobserved arbitrary strings may range over a larger alphabet, a conservative enlargement. Observed bytes have explicit range facts. `--exact` selects this representation for the run. A timeout, unknown reply or counterexample blocks the entire build; trying a different encoding requires a separate verification. The default representation also records prefix/suffix projections of concatenation and propagates quantified byte laws through call dependencies.

Fixed arrays use SMT arrays indexed by integers. Only the declared finite domain is observable. Element membership constraints are introduced at checked selections. Array and record equality are not language operations. Records use SMT datatypes with selectors. Fresh integers are bounded to the signed domain. String lengths are between zero and `2^31−1`.

## Proofs about bits

An integer is a mathematical integer in most proof requests, because that suits sizes, indices and sums. Every `&`, `|`, `^`, `~` and shift then has to turn its operands into 64 bits and the answer back into an integer. A long chain of these can exhaust the solver, even when the claim is easy.

When a function with bit operations comes back as `unknown`, [provebits.en](../bootstrap/provebits.en) states it again. Each integer `zN` gets a twin `zNw`, its 64 bits, and bit operations read the twins directly. Three facts justify the rewriting:

- Turning 64 bits into a signed integer and back gives the same bits.
- Wrapping `+`, `-` and `*` give the same bits as the 64-bit operations.
- Two integers in the 64-bit range are equal, or ordered, exactly when their bits are as signed words. A comparison is rewritten only if both sides visibly lie in that range, so a length or an array element keeps its integer form.

A quantifier such as `∀(k,0,64,...)` whose bounds are in range also ranges over words. The queries, their order and the expected answers stay the same. The rewritten function is used only if the solver settles all of it, and it goes into the saved replay in place of the original. Otherwise the ordinary retries run on the original request.

[life64.en](../examples/life64.en) is an example. It keeps an 8×8 Game of Life in one integer, updates all 64 cells at once with full adders, and proves the rules of Life for every cell of every board. `make test-bits` proves it, breaks it in four ways, and expects a board that shows each mistake.

## External effects

Each `emits` clause describes one typed print event, in order. Both arms of a branch contribute guarded events; only events on the chosen path count. Every return must have exactly the specified count, types and values. A printing callee of a traced function needs its own summary. The current system rejects output in loops under fixed output contracts. No `emits` clause means there is no output assertion, not an assertion of silence.

`print` records a specified effect and returns zero. `arg(i)` is a stable function from integer indices to bounded byte strings. Nonpositive indices have length zero. The verifier does not model all correlations between argument indices. In particular an arbitrary argument must be treated as untrusted.

The clock may move backward. `wallMicros` therefore returns a fresh signed word. Files, `capture`, `host`, `osCall`, `exchange` and `meshSocket` return a bounded `Outcome`, including possible failure. The checker never assumes that another process implemented a declared mathematical function. An application that depends on particular data must validate it. See [platform effects](PLATFORM.md) for argument limits, process lifetimes, clock sources and socket state.

External operations are forbidden in specifications, pure functions and closed tests. The compiler recognizes a separate set of literal numeric host names for already checked Enoch functions in the real-number library. That case creates an ordinary call edge and requires the kernel definition to be present, total and pure.

For a valid service configuration, introduce arbitrary nonempty `data` of length at most the configured input limit. Require the handler preconditions. Let `F` satisfy its verified summary. Require

```text
0 ≤ F.used ≤ len(data)
len(F.out) ≤ 1048576
F.used > 0 ∨ F.close ∨ len(F.out) = 0
```

This obligation is universal over callbacks and therefore inductive over every finite prefix of the transport trace. Invalid configurations return 1. A valid service may serve indefinitely or return 0 or 1. Return-value proofs apply on return. No proof of termination is claimed for an intentionally running service or an indefinitely blocked external effect.

[The HTTP library](../std/http.en) adds properties about accepted header boundaries, method selection, waiting for incomplete input, response lengths, header construction and omission of the body on HEAD. [The web application](../examples/web.en) supplies route contracts. These do not characterize every input accepted by the parser. Tests cover concrete byte streams, persistent connections, rejected framing, ordinary responses and slow clients.

## Reproducing a failure

```enoch
inc(x) §●>x {x+1}
```

The solver can choose `x=9223372036854775807`. Its successor wraps to the signed minimum. Requiring `x<9223372036854775807` makes that postcondition provable. The self-hosted verifier reports the enclosing declaration, failed obligation and local byte offset. `bin/enochc smt FILE -o build/request.smt2` exports the request even if the claim will not hold. A counterexample can involve an abstract call result, abstract byte contents or a loop head admitted by a weak invariant. Such models can be spurious. Check concrete inputs with a closed test, strengthen the contract or invariant where appropriate, and rerun verification.

## Actors and macros

For `actors`, every referenced pure callback gets a **separate proof** even for an empty initial inbox or a dead call site. Take arbitrary `1 ≤ n ≤ 1,048,576`, `0 ≤ me < n`, signed state, and an envelope delivered to `me` with `−1 ≤ from < n`. Prove the receiver’s preconditions on that domain. Its proved summary or transparent definition must imply an action in 0…2, a vector of at most eight messages, and, for an arbitrary element, `from == me` and a destination in range. A specific initial workload cannot justify a weaker protocol.

The scheduler’s **external contract** relates the status, immutable input, final state length and message counts. Failure is possible; the verifier does not predict a particular schedule or final state. The separate [actor model](ACTOR-LAWS.md) proves FIFO projection, state isolation, commutation on distinct recipients and whole-epoch conservation. Differential tests compare the native workers with an independently written queue simulator. Neither check is a mechanized proof of native interprocess synchronization.

[Quotation](MACROS.md) produces syntax records. The transformer module is verified and tested before evaluation. The checker validates expression, statement and declaration results, enforces binder rules, and then checks the final program's types, effects, assertions and tests. A [plugin](PLUGINS.md) may reject a typed expansion. The compiler does not infer an extension author's intent or a promise to evaluate arguments once.

## Linked program and executable checks

[Link selection](../bootstrap/linksource.en) runs after every source check and closed test. Its proposed projection retains the entry point, record layouts and transitive dependencies, including callbacks. An independent pass checks the original IDs, node contents and edges of each surviving definition and the order of the retained declarations. A failed projection uses the original tree. `--keep-all` retains the complete inventory. The projection can remove a function from an image. It cannot make a failing source proof acceptable.

The [native gate](../bootstrap/native.en) checks the image, decoded instructions, relocation targets and startup code. For eligible declarations it constructs source and machine models independently. A selected mismatch must be unsatisfiable. Each group of up to 24 selected declarations starts with a satisfiable context. Shared runtime and actor checks go in the final group. Use `certificate` to inspect the counts and remaining declarations. `attest` recompiles the source and compares the resulting bytes before reporting success.

Build, run, script execution, tracing and attestation require every declaration in the original inventory to fit the machine model. The checker compares each emitted function against the native instructions and refuses to release an image if any function is uncovered. `--require-equivalence` additionally lowers and checks the unpruned inventory before compact linking. `--keep-all` makes the two images coincide. A partial `certificate` is a diagnostic. It has no authority to release or execute machine code. The [machine guide](BACKEND-PROOF.md) describes the model and its assumptions.

The signed integer encoder has two equivalent forms for wrapping to 64 bits. Straight-line addition chains can use the shifted residue directly, avoiding a branch at each intermediate sum. [The selection rule](../bootstrap/provering.en) changes only the definition of `wrap` in a generated prelude. [The equivalence test](../tests/wrap-law.en) checks both formulas on an arbitrary unbounded integer and requires counterexamples to four incorrect alternatives.

## Trust and limits

This implementation depends on the front end, logical encoding, effect model, solver, syntax evaluator, compiler and native runtime, OS, hardware, and sufficient resources. The [separate equational kernel](PROOFS.md) checks explicit proof terms for a restricted family of scalar equalities. Source and machine replay elsewhere use Z3. The project has no universal semantics-preservation theorem for all language constructs, syscalls and hardware. Passing proofs cannot supply missing intent or establish confidentiality.

The ordinary source search budget is 5,000 ms per query. Only an otherwise valid reply with an explicit `unknown` permits a retry. The verifier isolates the unresolved declarations. If one works on bits, it is first tried in the [pure-bit encoding](#proofs-about-bits). Then the verifier tries the opposite search order and, for remaining unknowns, the original order with a 20,000 ms limit. Retried answers come from fresh solver output and the complete reconstructed transcript must pass again. Machine queries use 10,000 ms with a 45,000 ms retry. Counterexamples, invalid transcripts and final unknowns always block output. Contention and solver versions can affect completion. Verification remains incomplete for nonlinear arithmetic, mixed bit-vector and integer operations, quantified formulas, strings and weak summaries.

