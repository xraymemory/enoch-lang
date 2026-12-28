# Syntax values and verified macros

A macro is an Enoch function from syntax to syntax. The compiler passes in **unevaluated expression trees**. A macro can inspect, construct, discard or duplicate them. The returned tree must match its insertion site. Both the macro library and the expanded caller pass verification.

| Invocation | Site | Required output |
|---|---|---|
| `name!(args)` | Expression, including a contract or test | One expression |
| Name with a backtick tag | [Expression with one raw string argument](EMBEDDED.md#tags-and-spells) | One expression |
| `ჩ name¬(args)` | Standalone statement | One nonempty block |
| `Д name¬(args)` | Top level | One record, function, spec, generator or test, or a nonempty module of these |

`ჩ` and `🝼` are compact spellings of `do`. Ordinary identifiers named `do` retain their meaning outside the invocation form.

## A two-file example

In `ops.en`:

```enoch
Ђ "std/syntax"

○ twice(x Syntax)Syntax
 § syntaxBuilt(●)
 § ¬●.ok||syntaxKind(●)=="binary"&&syntaxText(●)=="+"&&syntaxArity(●)==2
{«(»(x)+»(x))}
```

In `demo.en` next to it:

```enoch
მ "ops.en"

double(x) § ●==twice¬(x){x+x}
►() § ●==0 ♪ 42{★(twice¬(21))}
```

`twice!(21)` becomes `21+21`. In the contract, `twice!(x)` becomes `x+x`. The two copies are separate expression trees. **Duplicating syntax duplicates evaluation**: if an argument has an effect, introducing it twice can cause that effect twice. Bind a computed value to a local first when it must be evaluated once.

The runnable [demo](../examples/macros/demo.en) and [macro library](../examples/macros/ops.en) also show:

- `foldConstants!(affine!(3,4,30))`: the inner template builds `4*3+30`, then the outer macro inspects and folds that tree to the integer literal `42`. `nodeTag!` distinguishes a folded literal from the original binary expression. Unsupported operations, including division, are left in the program for ordinary verification.
- `duration!(minutes(5))`: the macro dispatches on the call name `minutes` and emits `5*60`. The tag needs no runtime `minutes` declaration. Unknown units are rejected with `syntaxError`.
- `everyPositive!([1,2,3])`: a template generates a bounded quantifier. `answer!()` demonstrates an entry point with no parameters.

Run from the repository root with a self-hosted compiler containing macro support:

```sh
bin/enochc verify examples/macros/demo.en
bin/enochc build examples/macros/demo.en -o build/macro-demo
build/macro-demo  # prints 42, then 300
bin/enochc verify examples/macros/inspect.en
bin/enochc expand examples/actors/router.en > build/router-expanded.en
bin/enochc run build/router-expanded.en 4  # 14, 20, 36
```

`expand` first verifies the macro library, then the transformed caller. It prints the merged program as ordinary Enoch and checks it by reparsing it. The [router](../examples/actors/router.en) uses [a dispatch macro](../examples/actors/routes.en) to turn `dispatch!(m.tag,cases(on(...),...),fallback)` into a conditional tree. Duplicate tags or a nontrivial selector are rejected, so repeated field reads do not duplicate effects. Each generated handler still has to meet the actor protocol.

## Blocks, declarations and private bindings

In [generate.en](../examples/declarations/generate.en), the block transformer uses its argument exactly once.

```enoch
○ echoOnce(arg Syntax)Syntax
 § syntaxBuilt(●)
{
 quote {
  value←»arg
  △ value>=0{★value}▽{★-value}
 }
}
```

The [caller](../examples/declarations/blocks.en) contains the following lines.

```enoch
მ "generate.en"
Д checkedCounter¬(count,isFive,generatedCounter)

►() §●==0 ♪ 42 ♪ 1{
 value←41
 _eno_block24_value←7
 ჩ echoOnce¬(count(value+1))
 ჩ echoOnce¬(-1)
 ✔ value==41&&_eno_block24_value==7
 0
}
```

`checkedCounter!` publishes a function with a precondition, postcondition and ranked loop, a transparent specification, and a test with indexed iteration. Each `do` inserts statements directly into the enclosing block. Each invocation gets a fresh private `value`. The caller's variables keep their values even if their spelling looks like a generated name. An inserted `return` returns from the enclosing routine, and inserted output must satisfy the enclosing `emits` clauses.

`quote { ... }` accepts ordinary statement syntax as the tail of a function, after `return`, or on the right of a simple local binding. It marks local names as private keys. Function names, field selectors, callback names and vector element types keep their ordinary roles. A key used for a formal parameter must match `syntaxParameter(key,type)`. The first assignment to a new key introduces a private local. Later writes can update that local, including its fields or elements. A branch-local or loop-local binding ends at the block boundary. A splice can supply a readable argument but cannot turn the caller's local or a field of it into a writable target.

The [sequence example](../examples/declarations/sequence.en) generates a coroutine, a test and an application of a caller-defined lemma. A checked `apply` carries an explicit marker. An ordinary call inside an assertion stays ordinary even if the generated nodes have identical source offsets. A macro cannot declare a lemma by inserting a marker in a contract list. The expansion printer emits the already checked lemma as a pure function and its application as an assertion, retaining the entire proof body and all predicates.

```sh
bin/enochc run examples/declarations/blocks.en
bin/enochc expand examples/declarations/sequence.en
bin/enochc run examples/declarations/regress.en ./bin/enochc
bin/enochc coverage std/syntax.en
```

The regression runner builds and replays three native examples and rejects 19 invalid programs. Four of the negative cases also request the SMT script to distinguish a failed proof from a malformed macro. They exercise a zero divisor, a wrong postcondition, a nondecreasing loop measure and an output mismatch.

## Quote and splice

`quote(expr)` is an expression of type `Syntax`. It builds the same kinds of nodes as the parser, with original byte offsets. For example `quote(print("hello"))` represents a call and a string; it does **not** print. Unbound names can occur in syntax data. The [inspection example](../examples/macros/inspect.en) proves properties of a quoted call, renames an identifier and checks that the original remains unchanged. No macro library is needed to manipulate syntax in an ordinary program; import `Ђ "std/syntax"`.

Inside a quotation, `splice(expr)` evaluates the operand in the surrounding program or transformer. The operand must return `Syntax`. Its nodes retain their original offsets. To nest computed templates use an explicit splice:

```enoch
«(»(«(»(scale)×»(x)))+»(bias))
```

Both forms take exactly one argument. They are contextual call spellings, not general keywords. There is no runtime `eval`. Small splice-free templates (up to 64 nodes) lower to transparent record/vector construction, usable in a `spec` or contract. Composite templates with splices and larger templates use the checked `syntaxForm` builder; use an ordinary `pure` function for these, not a transparent `spec`.

## The data model

[std/syntax.en](../std/syntax.en) defines ordinary Enoch records with the parser's field order:

```enoch
Node{kind ß,text ß,at,args []ი}
Syntax{ok β,error ß,nodes []Node,root}
```

`root` and `args` are zero-based indices in that value's own arena. Children precede their parent. `at` is a byte offset in the source that supplied the node, not a line number or a global offset in a merged program. For example, `quote(score+1)` has an `id` leaf, an `i` leaf and a `binary` root whose `text` is `"+"` and whose arguments point to the two leaves. See the [node reference](../bootstrap/front.md) for all expression shapes.

| Operation | Purpose |
|---|---|
| `syntaxRoot(t)`, `syntaxNode(t,id)`, `syntaxOperand(t,k)` | Read a node, returning an empty sentinel on an invalid index. |
| `syntaxKind(t)`, `syntaxText(t)`, `syntaxArity(t)`, `syntaxChildID(t,k)` | Inspect the root or get an argument index (`-1` if absent). |
| `syntaxChild(t,k)` | Copy the selected subtree into a standalone, rebased arena. |
| `syntaxInt(n)`, `syntaxIntAt(n,at)`, `syntaxBool(b)`, `syntaxString(bytes)`, `syntaxName(name)` | Build literal or identifier syntax. A signed negative integer includes a unary minus. |
| `syntaxAtom(kind,text,at)`, `syntaxForm(kind,text,at,children)` | Build a leaf or a composite. `children` is `[]Syntax`; each occurrence gets fresh node IDs. |
| `syntaxBinary(op,a,b)`, `syntaxCall(name,args)` | Construct a binary operator or call. |
| `syntaxBound(key)`, `syntaxParameter(key,type)`, `syntaxQuantifier(op,key,lo,hi,predicate)` | Introduce or refer to a private key. Quantifier scope covers only the predicate. |
| `syntaxBlock(items)`, `syntaxConcat(a,b)` | Construct a block or combine two blocks, preserving statement order. Matching private keys in the combined block refer to the same binding. |
| `syntaxAssign(key,value)`, `syntaxStore(target,value)` | Introduce or update a private local, or update a path rooted in one. |
| `syntaxExpression(x)`, `syntaxReturn(x)`, `syntaxYield(x)`, `syntaxDone()` | Construct an expression statement, return, yield or bare generator return. |
| `syntaxAssert(predicate)`, `syntaxApply(lemma,args)` | Assert a condition or explicitly invoke a checked lemma. |
| `syntaxIf(condition,yes,no)`, `syntaxFor(guard,clauses,body)` | Use blocks for all bodies. A conditional loop requires one final `dec` clause after any `inv` clauses. |
| `syntaxEach(key,xs,clauses,body)`, `syntaxIndexedEach(index,key,xs,clauses,body)` | Finite iteration accepts invariants. The index is visible in the invariants and body, the element only in the body. |
| `syntaxField(name,type)`, `syntaxRecord(name,fields)` | Publish a record and its fields. |
| `syntaxPure()`, `syntaxContract(kind,predicate)` | Build a purity marker or contract. An ordinary function or generator needs a postcondition about `result`. |
| `syntaxFunction(name,params,type,clauses,body)`, `syntaxGenerator(name,params,type,clauses,body)` | Supply a block or a single expression. A generator's single expression becomes a yield. |
| `syntaxSpec(name,params,type,body)`, `syntaxTest(name,body)` | Build a transparent single-expression definition or a closed test. A test's single expression becomes an assertion. |
| `syntaxModule(decls)` | Group multiple declarations for one `derive`. |
| `syntaxCopy(t,id,before,depth,limit)` | Copy a subtree with a custom node budget, reserving room for its parents. |
| `syntaxRename(t,from,to)` | Change matching `id` nodes while preserving other payloads, all edges and offsets. This is textual identifier renaming, not scope-aware substitution. |
| `syntaxError(reason)` | Reject an input with a short diagnostic. |

`syntaxValid` checks the successful header and root range. `syntaxBuilt` describes a successful root-last value **or** a well-formed failure. `syntaxShape` additionally constrains successful results' kind, payload, offset, arity and ordered child indices. These predicates are useful in contracts; they are not permission to execute an arbitrary arena. The expansion gate independently validates the complete tree.

## Import, scope and verification

A root program can select one macro library using `მ "relative/path.en"`. A `use` import does not select a transformer library. The library has its own namespace, may import ordinary modules such as `std/syntax`, and cannot import or invoke other macro libraries. An entry point must be an explicitly `pure` function or a `spec` with zero or more `Syntax` parameters and a `Syntax` result.

1. The driver loads, checks and proves the library and runs its closed tests before invoking its functions. Failure in an unused definition still rejects the library.
2. Nested argument invocations expand inside out. Evaluation is bounded and checks the transformer's preconditions. Returned data must be one unshared tree with valid payloads, arities, edge roles and backward edges. No file directives, macro invocations, generated `main` or fabricated implementation names may be inserted.
3. The driver resolves, type-checks, proves and tests the expanded program. A proved transformer does not excuse a bad result: a generated division by zero, invalid binding, false assertion or untracked output still fails the caller's own checks.

Private keys are freshened against names in the entire merged caller, the returned syntax and the input expressions. Expression and statement macros must obtain free lexical variables from an input with the same spelling and source byte offset. That check tracks which names an argument grants access to. Offsets alone carry no authority. Generated declarations must bind all lexical reads internally, including every reference in a contract. Only `post` and `emits` may bind the special result identifier. Public declaration names, call targets and field names resolve in the caller. The normal checker rejects collisions and shadowing.

Ordinary `quote(expr)` preserves identifier spellings. The expander conservatively rejects a generated `all` or `any` binder matching a free input name. For a private binder in an expression use `syntaxQuantifier` and `syntaxBound`, as shown in [derive.en](../examples/declarations/derive.en). Plain syntax values can contain arbitrary identifiers while being inspected.

The expander accepts at most 8,192 input nodes per invocation in total and 8,192 output nodes. One derived module may contain up to 256 declarations. Expression inspection and block validation have depth bounds of 256 and 128 respectively. A module shares 128 million weighted evaluator units. A single call has at most 32 million units. Exhaustion of either budget rejects the program. Use `syntaxView(tree,index)` to inspect a child without copying it. Its arena is an immutable prefix with the original child ID and may include earlier siblings. Use `syntaxChild` for a self-contained result. General-purpose syntax copying separately limits construction to 65,536 nodes and 256 levels.

## Diagnosing malformed forms

The parser reports a byte offset. These are the diagnostic texts before the offset or file prefix:

| Example | Diagnostic |
|---|---|
| `მ ops.en` | `expected a quoted macro path` |
| `twice!x` | `expected ( after macro !` |
| `twice!(,x)` | `expected a macro argument` |
| `twice!(x y)` | `expected , or ) in macro invocation` |
| `twice!(x` at end of input | `unterminated macro invocation` |
| `quote()` or `splice(x,y)` | `quote and splice require one expression` |
| `splice(x)` outside quotation | `splice outside quote` |
| `quote(quote(x))` | `use »(«(...)) for a nested template` |
| `quote(twice!(x))` | `cannot generate a macro invocation` |

A syntactically valid invocation without an import reports `macro invocation requires a macro module`. A missing, impure or wrongly typed entry point, or the wrong number of arguments, reports `expected a named pure or spec (Syntax, ...)Syntax macro of this arity`. A conflicting binder reports `possible quantifier capture`. Transformer-specific errors can be returned as `syntaxError("...")`.
