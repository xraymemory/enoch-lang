# Generics, traits, algebraic data types and refinements

Enoch specializes types and elaborates contracts before checking the ordinary Enoch program. `expand` shows the concrete declarations. `verify` proves those declarations and reduces their closed tests. The proof concerns every concrete instance present in that program. Adding a new type argument creates fresh obligations.

```sh
bin/enochc expand examples/generic/outcomes.en
bin/enochc run examples/generic/outcomes.en
bin/enochc run examples/refined/chained.en
bin/enochc run examples/generic/regress.en ./bin/enochc
bin/enochc run examples/generic/typechecks.en ./bin/enochc
bin/enochc run examples/generic/shapechecks.en ./bin/enochc
```

The [new integration suite](../examples/generic/typechecks.en) invokes the tested Enoch compiler directly. The positive cases include imported declarations, qualified constructors, nested matches, arrays and inherited refinements. Several negative fixtures must produce an actual SMT request before the suite accepts their proof failure. A syntax error in one of those programs would fail the test.

The [generic collection library](COLLECTIONS.md) uses these mechanisms for typed options and results, ordered scans, sets, dictionaries, heaps and iterators. The [job queue example](../examples/generic/collections.en) defines separate equality, priority, textual ordering and selection rules on one record type.

## Concrete specialization

```enoch
Γ[L,R] Pair{left L,right R}
Γ[L,R]☆ swap(p Pair::[L,R])Pair::[R,L]{
 Pair::[R,L](p.right,p.left)
}

►() §●==0 ♪ 42{
 answer←swap::[ß,ი](Pair::[ß,ი]("items",42))
 ★answer.left
}
```

Write `name::[types]` in a type, constructor, or call. Arguments can be named types, fixed arrays, vectors, or nested specializations. For example `id::[[2]i]` and `id::[[]i]` produce independent instances. Enoch checks exact arity. Type parameters begin with an uppercase ASCII letter and cannot be repeated. Keep the declaration head on the same line as the closing bracket.

Each distinct argument tuple has its own generated declaration. Repeated or directly recursive uses share it. A generated name encodes argument lengths, with separate encoding for collection shapes. A phantom parameter still gets a concrete type check. The compiler substitutes at type positions and in `vec(T)`. A field named `T`, a variable named `T`, a quoted syntax expression and a string containing `T::eq` retain their original meaning.

The compiler requires every template and trait in the closure to be used. A reusable library can include a small closed test for a representative instance, as in [outcomes.en](../examples/generic/shared/outcomes.en). That test also makes the library independently checkable.

## Static value parameters

Use `N:i` to bind a natural number during specialization. A single declaration can combine types, trait-constrained types and value parameters. Each value contributes to nominal identity even if no field mentions it.

```enoch
Γ[T,R:ი,C:ი] Matrix{cells [R][C]T}

Γ[R:ი,C:ი] ○ matrixAt(m Matrix::[ი,R,C],row,column)
 † 0<=row&&row<R&&0<=column&&column<C
 § ●==m.cells[row][column]
{m.cells[row][column]}

►() § ●==0{
 m←Matrix::[ი,2,3]([[1,2,3],[4,5,6]])
 ★(matrixAt::[1+1,0x3](m,1,2))
}
```

The call prints 6. The [shape library](../examples/generic/shared/shapes.en) also proves the pointwise transpose equation for every row and column, appends to a fixed array, and carries an exact-size array inside an enum payload. [Its consumer](../examples/generic/shapes.en) uses a zero-length vector, a protocol packet and a matrix from that imported library.

* Value arguments accept decimal and hexadecimal integer literals, parentheses and binary `+`, `-`, `*`, `/`, `%` with ordinary precedence. Every operand, intermediate and final value must be in 0…65,536. Division truncates toward zero, and divisors must be nonzero. A value expression admits up to 128 tokens and 64 expression nodes. Runtime locals, function calls, shifts, signed literals and arbitrary compile-time execution are excluded.
* Values are canonicalized before specialization. For example, `Matrix::[i,2,3]`, `Matrix::[i,1+1,3]` and `Matrix::[i,0x2,3]` share one declaration. Reversing dimensions produces a different type. This also applies to records whose storage layout is unchanged by the value. See [the nominal rejection](../examples/generic/rejected/nominal.bad).
* Inside a value-parameterized declaration the bound number can occur in array counts such as `[N+1]i`, repetition counts such as `[0;N+1]`, nested specializations, expressions, loop bounds and contracts. Zero is valid as a value or a vector length. Fixed arrays retain the 1…65,536 size requirement and normal layout checks. The core checker and verifier still process each concrete body.
* Value binder names are reserved inside their declaration. A parameter, local or quantifier cannot shadow one. Field projections such as `object.N`, qualified method names, strings and quoted syntax keep their own names. The spelling `i` after a binder colon is reserved for bounded values and cannot name a trait.

The [shape regression driver](../examples/generic/shapechecks.en) exercises cross-file specialization and malformed, out-of-range and mismatched arguments. It also requires seven invalid programs to reach proof planning before verification rejects them.

## Trait signatures and laws

```enoch
Σ Eq(A){
 eq(A,A)β
 უ reflexive(x){A::eq(x,x)}
 უ symmetric(x A,y A){A::eq(x,y)==A::eq(y,x)}
}

☆ eq_i(a,β)β{a==β}

Γ[T:Eq] ○ same(a T,β T)β
 § ●==T::eq(a,β)
{T::eq(a,β)}

►() § ●==0 ♪ ■{★(same::[ი](5,5))}
```

Methods use type-only inputs and an explicit output type. Each signature must mention the trait parameter. The implementation for method `eq` at type `Point` is a total `spec eq_Point(a Point,b Point)b{…}`. An adapter for **every** declared method must type-check, including unused methods. Its ordinary spec check excludes effects, partial functions with unproved safety and unexpected input or result types. Use a named wrapper record when implementing a trait for a collection.

A `law` is a universally quantified boolean expression over its parameters. An unannotated law parameter takes the trait's type. Write `A::method(...)` to select a declared method. For each required instance, the compiler emits an ordinary pure boolean function returning true. It must prove both `§●` and the law expression on all inputs. No law becomes a solver assumption. The generated function cannot hide an additional precondition. An implementation with the correct type and an incorrect relation is rejected even when the caller never calls the offending method. See [the non-reflexive implementation](../examples/generic/rejected/false-law.bad) and [the unused-method example](../examples/generic/rejected/unused-law.bad).

### Named implementations and associated types

A named implementation lets the same type carry different verified behaviors. The [ordering example](../examples/traits/order.en) proves the order laws separately for ascending and descending integers. Specialization resolves each method statically, including through nested generic calls.

```enoch
Σ Order(T){
 ahead(T,T)β
 უ irreflexive(x){¬T::ahead(x,x)}
}
☆ smaller(a,β)β{a<β}
☆ larger(a,β)β{a>β}
Σ Ascending:Order(ი){ahead←smaller}
Σ Descending:Order(ი){ahead←larger}
Γ[T:Order] ☆ choose(a T,β T)T{T::ahead(a,β)?a:β}
►() § ●==0 ♪ 2 ♪ 11{
 ★(choose::[ი:Ascending](11,2))
 ★(choose::[Descending](11,2))
}
```

The compiler generates a checked adapter for every method and a proof obligation for every law, including on an unused named implementation. An explicit implementation argument such as `i:Ascending` must match the declared receiver and the required trait. `Ascending` alone infers the receiver. A plain `T` passed to a nested generic with the same constraint forwards the selected implementation.

The [associated-type example](../examples/traits/associated.en) defines `Project(R,Key)`. The parameter `R` names the receiver. A binding such as `Key=s` supplies the type written as `T::Key` in the generic signature. The same record can yield a text key or an integer priority. Every associated type and every method must be bound exactly once.

## Variants and exhaustive matches

```enoch
Γ[T]ე Option{None;Some(T)}
Γ[T,E]ე Result{Ok(T);Err(E)}

☆ summarize(r Result::[Option::[ი],ß],fallback){
 ╗ r{
  Ok::[Option::[ი],ß](item)←>╗ item{Some::[ი](x)←>x;None::[ი]←>fallback}
  Err::[Option::[ი],ß](why)←>-λwhy
 }
}
```

Use `Some::[i](42)` when the name is unique. `Option::[i]::Some(42)` also works and resolves an ambiguous variant. The same rule applies to pattern names and recognizers such as `isSome::[i](item)` or `Option::[i]::isSome(item)`. Ordinary enums use bare constructors and predicates, for example `Count(42)` and `isCount(item)`.

A match subject is a stable variable, an outer pattern binding or `result`. Use a local to evaluate a complex expression once before matching. Each arm has exactly one expression. Arms may appear in any order and every variant is required exactly once. The checker rejects mixed enums, wrong arity, duplicate bindings and capture of active local names. An arm's binders refer only to that arm. Nested matches are resolved from innermost to outermost. A match works in a postcondition, as in [division.en](../examples/enums/division.en).

Payloads can include scalars, records, other enums, vectors and fixed arrays. The expanded value is a nominal record with a discriminator and typed fields. Constructors fill inactive fields using total values built from zero scalars, empty vectors, repeated arrays, ordinary record constructors or an enum's first constructor. Recursive value layouts and unbounded initializers are rejected. The final variant covers every discriminator outside the earlier cases, even when reasoning about arbitrary formal parameters. User code in the declaration closure must use the variant constructors and cannot name the implementation fields. [The cross-file forgery fixture](../examples/enums/rejected/forge.bad) verifies that crossing a module boundary does not expose them.

## Refinements and lengths

```enoch
√ Nonzero(x ი)←x!=0
√ Invertible(x Nonzero)←100/x>0

○ inverse(n Invertible)ვ(●==100/n){100/n}

○ grow(n ივ(n>=0&&n<2147483647),xs []ი[n],v)[]ი[n+1]
 §●[n]==v
{Ψxs v}
```

A named refinement becomes a transparent predicate over its underlying type. A separate checked function asks whether its domain is consistent, even for unused names. Named bases may refer forward or across imports. Inherited predicates run first and short-circuit. In the example, division is evaluated only after nonzero has been established. Cycles are errors.

A refined parameter contributes a precondition and a refined output contributes a postcondition. An inline `where(predicate)` follows the optional annotation. Omitting the type still means `i`. An index after a vector type specifies length, so `xs []i[n]` requires `λxs==n`. The generated requirements follow signature order, before the original explicit contracts. Only ordinary and pure function signatures accept these annotations. Specs, generators and direct refined record fields are rejected. To constrain fields, define a predicate on the whole record and require it at the function boundary.

### Refined elements and rectangular shapes

```enoch
√ Positive(x ი)←x>0
√ Samples(xs []Positive)←λxs>0

○ gridAt(rows,cols,grid [][]Positive[rows][cols],r,c)Positive
 † 0<=r&&r<rows&&0<=c&&c<cols
 §●==grid[r][c]
{grid[r][c]}
```

`[]Positive` and `[2]Positive` use the ordinary vector or fixed-array representation of the base type. A generated `all` predicate checks each element. A nested collection repeats the quantifier at each level over the actual length of its parent. `Samples` therefore checks every element before evaluating its own nonempty predicate. Inheritance through a collection cannot form a cycle.

Length indices bind successive leading vector dimensions. The grid above requires every element to be positive, `λgrid==rows`, `0<=cols&&cols<=2147483647`, and `λgrid[j]==cols` for every row. A negative inner length fails even on an empty outer vector. Omitting the second index permits ragged rows. An extra dimension without a matching vector type fails elaboration. A single annotation supports up to eight collection axes. Dynamic length expressions use ordinary Enoch integer semantics. The bounded natural arithmetic described above applies to static specialization expressions.

The [element and packet example](../examples/refined/elements.en) also ties an output vector's length to a field of an input record and proves that all entries are octets. [A ragged matrix](../examples/refined/rejected/ragged.bad), [an invalid nested element](../examples/refined/rejected/nested.bad) and [a bad returned pair](../examples/refined/rejected/elementoutput.bad) reach proof generation and then fail.

Refinements can constrain a result without fully describing it. A result bounded by 0 and 100 may still be zero. State its exact value as well when a caller needs that fact. See [the chained example](../examples/refined/chained.en).

## Imports and limits

The loader reads and lexes each normalized file once. It discovers top-level `use` edges, rejects cycles and orders dependencies before consumers. A synthetic boundary separates each file's token stream. Specialization, enum lowering and refinement resolution see the complete closure. The front end then parses each expanded file separately and checks its imports against the original lexical graph. A dependency cannot supply a root-only macro directive. The CLI rejects imports in inline source.

The namespace is shared throughout a closure. Names beginning `__poly_`, `is__poly_`, `__enSum_`, `__refineDomain_` and `__refineIndex_` are reserved when those mechanisms generate declarations. A compilation admits 256 generic definitions or traits, 512 specializations, eight parameters, eight methods and eight laws per trait. Generic argument nesting is limited to 32. An enum admits 2…32 variants and each variant up to 16 payloads. There are at most 256 concrete enum declarations per expansion. Use `expand` to inspect emitted concrete types, proof functions and variable references if the source approaches expansion limits.

