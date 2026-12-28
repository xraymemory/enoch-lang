# Verified expression macros

A root module can import one macro library with `მ "ops.en"`. Ordinary `use` imports and the macro library live in different namespaces. In the library, import `std/syntax` and expose an explicitly `pure` or transparent `spec` function taking zero or more `Syntax` arguments and returning `Syntax`.

```enoch
// ops.en
Ђ "std/syntax"
○ twice(x Syntax)Syntax § syntaxBuilt(●){
 «(»(x)+»(x))
}
```

```enoch
// app.en
მ "ops.en"
double(x) §●==twice¬(x){x+x}
Ж arithmetic{✔ twice¬(twice¬(10)+1)==42}
```

The argument to `twice!` is an expression tree, not an evaluated value. Each splice copies the argument; an effectful argument would therefore occur twice. `quote` and `splice` construct ordinary `Node` and `Syntax` records. There is no string-to-code operation. Macro code can inspect the trees, compute, reject an input with `syntaxError`, or build another expression. See `examples/macros/ops.en` for nested templates, unit tags and constant folding.

Run `bin/enochc expand examples/macros/demo.en` to inspect the verified program as ordinary Enoch. `bin/enochc verify examples/macros/demo.en -o demo.smt2` records both proof requests with a solver reset between modules.

## Pass interface and trust boundary

1. Load, check **and prove** the complete macro library, including its closed tests. The expander's inputs `defs` and `c` must be that exact module and its annotations. A `Checked` value alone is **not** a proof certificate.
2. `bootExpand(t Syntax,defs Syntax,c Checked)Syntax` traverses only the merged root's reachable declarations, expanding argument expressions inside out. It omits the `macro` directive and preserves ordinary `use` declarations. With no macro nodes it returns the original tree. For inspection, `bootExpandExpr(defs Syntax,c Checked,name s,args []Syntax)Syntax` returns just one expression in its own arena. Neither function executes generated code.
3. Check and prove the resulting program again, including its tests. Syntax validation does not resolve the caller's declarations or discharge type, safety, purity, assertion or contract obligations. Only this second successful gate permits emission.

The bridge checks the exact field names, order and types of `Node` and `Syntax` before constructing their values in the reducer. It calls `reduceEval` on the resolved declaration, so preconditions, assertions, termination measures and postconditions also apply to the actual syntax inputs. A failing reduction or bad payload produces `ok == false` and a nonempty diagnostic, not a partial program.

## Valid output and names

A returned arena must describe one unshared expression tree. Its root is last; every edge points backward and each non-root ID occurs exactly once as a child. Arbitrary child order is allowed. Cycles, aliases, hidden subtrees, declarations, statements, further macro invocations, unelaborated quotation wrappers, malformed spellings, operators and primitive argument shapes are rejected. Quoted names must be single identifiers under the frontend scanner. String nodes contain decoded bytes, not source fragments. Rebased IDs are fresh per occurrence and the original byte offsets are retained.

This is conservative capture checking, not automatic renaming. A generated `all` or `any` binder cannot shadow an enclosing quantifier or have a name free in any argument. A free name resolving to an enclosing caller quantifier must have appeared free in an argument with the same spelling and source offset. Binders affect only the predicate, not the bounds; callback names, `serve` and `actors` handlers, field selectors and vector types are not lexical reads. Generated references to ordinary caller names are deliberate and are resolved by the final checker. Some harmless rewrites can be rejected rather than risk implicit capture.

The module shares 128,000,000 weighted work units across traversals, calls and payload copies. Each invocation can spend up to 32,000,000 of the remaining units. The verified balance rule charges only consumed work. The expander isolates each invocation so its temporary pool can be released before the next one. Each invocation permits at most 8,192 total input nodes and 8,192 output nodes. An expression tree has a depth limit of 256, at most 1 MiB of node text and no single payload over 65,536 bytes. The module traversal is bounded at 512 nested nodes and 500,000 emitted nodes. Budget, size and nesting failures reject expansion.
