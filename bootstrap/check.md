# Bootstrap semantic annotations

Import `check.en` for the parser, merger, and checker. `bootCheck(t Syntax)Checked` consumes a merged tree. Imports are resolved by the driver and the remaining `use` declarations have no code generation step. See [front.md](front.md) for tree order.

```enoch
Checked{ok β,error ß,types []ß,bindings []ი,slots []ი,patterns []ß}
```

Consume annotation arrays only when `ok`. All arrays have exactly `len(t.nodes)` entries, indexed by node ID. `types` is the canonical type spelling, including brackets on arrays and vectors. A missing type is an empty string. `bindings` defaults to -1. `slots` defaults to 0 except at function declarations. `patterns` holds the [checked DFA table](regex.md) at each pattern literal ID, or the empty string elsewhere. The original source literal is unchanged. Argument 4 of `serve` and argument 6 of `actors` are handler IDs, not local values. `capture(path,args)` and `wallMicros()` are external effects; they cannot appear in contracts, macros or closed tests. The actor ABI requires the exact `Mail`, `Turn` and `ActorReport` layouts in `std/actors.en`.

| Node | Type | Binding |
|---|---|---|
| Function declaration (`fn`, `spec`, `gen`, `test`) | result (`i` for tests) | declaration ID |
| `type` | canonical type | −1 |
| Record declaration | declared type | declaration ID |
| Record field declaration | field type | zero-based field index |
| Function parameter field | parameter type | slot |
| Local or parameter reference, new assignment target | local type | slot |
| `result` in `post` or `emits` | result type | −2 |
| `get` | selected field type | field index, including Frame and Outcome |
| `call` | result type | function or record declaration ID, −1 for a builtin |
| `each` | element type | element slot. Child 3, when present, is the separate index ID with its own integer slot |
| `all` or `any` binder ID | integer | slot |
| Name or type argument to `vec` | element type | −1 |

Each function allocates parameters first in signature order. Every local, including loop and quantifier binders, gets a new zero-based slot in that function. The slot count includes the temporary binders. Lexically disjoint blocks may use identical names with separate slots. No active shadowing is permitted. A final `expr` statement in a non-generator, non-test function is treated as a return. A fallthrough in `main` returns integer zero. The underlying AST remains unchanged.

Helpers include `checkNode(tree,id)`, `checkArg(node,k)`, `checkChild(tree,node,k)` and `checkGlobal(tree,name)`. Missing IDs yield an empty node or −1. `checkElement(type)` returns the byte or element type. `checkField(tree,type,name)` returns `CheckField{typ s,index}`. `checkParams(tree,decl)` returns the parameter list, or the record node itself for constructor arguments. `checkParameterType(tree,params,i)` and `checkReturn(tree,decl)` recover declaration types.

## Acceptance checks

`bootCheck` resolves all declarations before relying on their effects or layouts, so declaration order is immaterial. Fixed arrays have 1…65536 elements. Each by-value type, including elements nested beneath a vector, is bounded to 512 KiB. An unresolved cycle in the record dependencies is an error, even via `[]`.

Calls include contract expressions, callbacks and async targets. A dependency pass rejects mutual recursion and propagates external effects and output through calls. Pure functions, specs, generators, tests, async targets and handlers cannot observe external effects. A function with `emits` can call a printing function only when the callee also has `emits`. Printing directly or indirectly in a loop cannot be summarized by an `emits` contract.

Ordinary functions and generators must mention `result` in a `post`, not merely in `emits`. Direct recursion is limited to ordinary functions with a `dec`. Condition loops need their own `dec`; finite loops supply it implicitly. A library need not define `main`, but an entry point must be an ordinary `main()i` without preconditions.

These are static checks, **not a verification certificate**. The proof pass must still show definedness, termination, assertions, non-vacuity, postconditions and any claimed output trace. All closed tests must also pass on the same merged tree. Features outside the bootstrap proof or lowering subset can be rejected by those later passes even if the types are valid.

