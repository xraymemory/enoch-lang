# Lemmas, induction and independent proof terms

## Reusable facts in source

A lemma states one or more properties in the same language as a function contract. An application is a checked assertion. Importing a lemma imports its proof obligations. There is no unchecked user axiom or rule for assuming a proposition.

```enoch
თ successor(x)
 † x<9223372036854775807
 კ x+1>x
{}

თ advance(x,n)
 † 0<=x
 † 0<=n&&n<=9223372036854775807-x
 კ x+n>=x
 ნ n {
  ▬ {}
  ▷ {პ successor(x+(n-1))}
 }
```

For the zero case the verifier checks the base under `n==0`. For a positive step, elaboration inserts an application at `n-1` in the original parameter position. The usual argument, precondition and strict descent checks justify that application. The body then proves the step. Negative, non-integer and missing induction variables do not create an induction hypothesis. The verifier requires the induction rank to be nonnegative on the declared domain.

See [arithmetic](../examples/lemmas/arithmetic.en) and [a recurrence over a finite prefix](../examples/lemmas/recurrence.en). Run `bin/enoch run examples/lemmas/rejections.en` to exercise failures including invalid bases, missing preconditions and calls with effects.

## Check a proof without a solver

To check an emitted function against its source and postcondition, see [solver-free machine proofs](LEAF-PROOFS.md). The commands below check source equations independently of any executable.

```sh
bin/enoch-proof prove examples/terms/arithmetic.en replace build/replace.proof
bin/enoch-proof replay examples/terms/arithmetic.en replace build/replace.proof
bin/enoch-proof extract examples/terms/arithmetic.en replace build/replace.goal
bin/enoch-proof build/replace.goal build/replace.proof
bin/enoch-proof derive examples/terms/shift.goal build/shift.proof
bin/enoch-proof examples/terms/shift.goal build/shift.proof
```

The first two commands derive and then check a proof against this function.

```enoch
○ replace(x,y,factor)
 † x==y
 §●==x×factor
{(y×factor)×1}
```

The source mode accepts one pure i64 function, up to 32 parameters and 32 distinct terms. The body may contain up to 128 straight-line assignments to integer locals followed by one result expression or explicit return. The extractor processes assignments in order, reading the old value before changing the name's binding. It accepts addition, subtraction, multiplication, unary minus, `square`, `cube`, `isolate` and canonical decimal literals. It rejects unused unsupported statements too. The preconditions may equate parameters, and the single postcondition must equate `result` to an expression in those parameters. These preconditions always have a witness at all zeroes. Arithmetic wraps modulo 2⁶⁴. The checker handles the maximum-to-minimum wrap example in [arithmetic.en](../examples/terms/arithmetic.en).

The [extractor](../tools/proofsource.en) resolves parameter slots from the checked source. Replaying a source proof reconstructs the complete canonical statement and function name before reading the derivation. Changing the statement, including a constant or a target, invalidates the old header. Formatting changes that preserve the statement are harmless.

### Check reassociation and distribution

The [algebra example](../examples/terms/algebra.en) contains both directions of distributivity, reassociation of addition and multiplication, a local variable updated twice, and the square and cube primitives. The checker matches child indices in the supplied term graph. Changing the operator, a referenced term or the conclusion breaks the proof.

```sh
bin/enoch-proof replay examples/terms/algebra.en distribute examples/terms/distribute.proof
bin/enoch-proof replay examples/terms/algebra.en retract examples/terms/retract.proof
bin/enoch-proof prove examples/terms/algebra.en localCopy build/locals.proof
bin/enoch-proof replay examples/terms/algebra.en localCopy build/locals.proof
```

The `assoc` rule recognizes a parenthesization change with the same operator on both sides. `dist` recognizes `x*(y+z) = x*y+x*z`. Reverse direction requires an explicit symmetry step. All of these equalities are modulo 2⁶⁴. A separate prefix induction establishes either a rejected rule index or the truth of all conclusions for an arbitrary supplied valuation satisfying the model. The test suite mutates a rule name and the source independently.

For supported total integer trees the source verifier can [compare 64-bit terms directly](../bootstrap/proveword.en). This follows the identity between a signed word and its unique low 64 bits. Addition, subtraction and multiplication are reduced to that width. Shift counts use the low six bits and right shift is arithmetic. Regular operand checks still run before the comparison. Division, remainder, effects and unsupported or oversized syntax keep the general proof path.

### Trust boundary

* [proof.en](../std/proof.en) defines the proof rules and proves `proofSound` over arbitrary well-formed term graphs, derivations and valuations satisfying the given equalities. The induction is over previous proof steps. Its own source proof uses Enoch's usual Z3 gate.
* [prooffile.en](../std/prooffile.en) reads goals and steps separately. A step can use a declared hypothesis or an earlier result, never a forward reference. The last step must establish the external goal.
* [proofsearch.en](../std/proofsearch.en) searches for equational proofs with bounded congruence closure and elementary arithmetic rewrites. A separately parsed proof must pass the kernel before the tool writes it. Failure to find a proof is inconclusive.
* The compiled [proof tool](../tools/proof.en) calls no external solver at replay. Its assurance depends on the program parser, source-to-goal translation, kernel implementation and the executable running them. An unbound `.goal` checks the statement in that file only. Use `replay FILE.en NAME PROOF` to bind it to code.

General source and machine proof exports are replayable SMT queries. They use a solver and have wider scope than this equational kernel. See [verification](VERIFICATION.md) and [machine checks](BACKEND-PROOF.md).
