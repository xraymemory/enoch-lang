# Native numeric and iterable modules

These modules are Enoch source. They use Enoch values, contracts and generators. Neither CPython nor a Python extension is required to compile or run them. The names in the first columns indicate corresponding Python or Go behavior on the stated domains. These are bounded native ports, with different calling conventions from Python and Go. Domain violations fail a proof or a checked external call. Module-level imports bring in transitive declarations.

```enoch
Ђ "std/py/math"
Ђ "std/py/itertools"

►() § ●==0{
 d←mathDivisors(84,30)
 ✔ mathIsGcd(84,30,d.steps,d.greatest)
 ★(d.greatest)
 ტ pair ε iterPairwise(Ψ(Ψ(║(ი),8),13)){
  ★(pair.x+pair.y)
 }
 0
}
Ж knownGcd{✔ mathGcd(84,30)==6}
```

Read [mathgcd.en](../std/py/mathgcd.en) for signatures and specifications. Enoch callers can call imported functions directly. Generate a fresh replay with `bin/enochc verify std/py/math.en -o build/math.smt2` after creating the `build` directory. The complex-number and vector modules currently depend on `std/platform/math`, whose external `host(...)` calls are not available in the standalone compiler.

## Integer operators and ratios

Import `std/py/numbers` for checked signed arithmetic. `i` is signed 64-bit throughout.

| Source operation | Enoch | Domain and meaning |
|---|---|---|
| Python `operator.add/sub/mul/neg/pos/abs` | `numAdd`, `numSub`, `numMul`, `numNeg`, `numPos`, `numAbs` | The mathematical answer must fit. `numCanAdd`, `numCanSub` and `numCanMul` expose the domain predicates |
| Python comparisons, truth tests | `numEq`, `numNe`, `numLt`, `numLe`, `numGt`, `numGe`, `numTruth`, `numNot` | Signed integers |
| Python integer bitwise operations | `numAnd`, `numOr`, `numXor`, `numInvert`, `numLshift`, `numRshift` | Nonnegative shift count. Left shift must fit. A right shift past the width gives the sign extension |
| `//`, `%`, `divmod` | `numFloorDiv`, `numMod`, `numDivmod` | Nonzero divisor. Quotient rounds down and the residual has the divisor's sign. Quotient overflow is excluded |
| `operator.pow` | `numPow` | Nonnegative exponent, exact powers. The checked `numPowerDomain` covers every base for exponents 0 and 1, then bounded bases through exponent 62 |
| True division | `numTrueDiv` | Exact `NumRatio(numerator,denominator)` with positive denominator. Sign normalization must fit |

Import `std/py/numbersfraction` for a rational arithmetic profile corresponding to Python `fractions.Fraction`. `numFraction(n,d)` reduces the signed inputs. `numReduce(r)` additionally returns the divisor and its certificate. Operand magnitudes for rational arithmetic are at most 2,147,483,647, and denominators are positive. These bounds keep even the sum of two cross-products within signed 64 bits.

`numRatioCompare` returns −1, 0 or 1. `numRatioAdd`, `numRatioSub`, `numRatioMul`, `numRatioDiv`, `numRatioMod`, `numRatioReciprocal`, `numRatioNeg` and `numRatioAbs` preserve exact rational values. Results can be unreduced and can exceed the input bound of a later operation. `numRatioFloor`, `numRatioCeil`, `numRatioFloorDiv` and `numRatioRound` produce integers. Rounding breaks half ties toward the even integer. `numRatioText` prints the supplied representation, omitting a denominator of one.

## Integer mathematics

`std/py/math` includes `numbers`, `mathgcd` and `mathreduce`. Except for records that explicitly represent ratios or traces, these functions return integers or booleans. Signed floating zero and floating exceptional values have no separate representation in this integer profile.

| Python counterpart | Native Enoch API | Exact domain |
|---|---|---|
| `math.isqrt` | `mathIsqrt(n)` | Every nonnegative `i`. The postconditions sandwich the input between adjacent squares, with a sentinel for the last representable square |
| `math.factorial`, `perm`, `comb` | `mathFactorial(n)`, `mathPerm(n,k)`, `mathComb(n,k)` | `0≤n≤20` and `k≥0`. A request with `k>n` produces zero |
| `math.gcd`, `lcm` | `mathGcd(a,b)`, `mathLcm(a,b)`, `mathDivisors(a,b)` | Two signed inputs with magnitudes ≤2,147,483,647. Zero inputs are supported |
| `floor`, `ceil`, `trunc`, `modf` | `mathFloor(a,b)`, `mathCeil(a,b)`, `mathTrunc(a,b)`, `mathModf(a,b)` | Round or split the exact ratio `a/b`. A quotient must fit. `mathModf` requires a positive denominator |
| `fabs`, `copysign`, `fmod`, `remainder` | `mathFabs`, `mathCopysign`, `mathFmod`, `mathRemainder` | Integer arguments in [−2⁵³, 2⁵³], nonzero divisors. `mathFmod` truncates the quotient and `mathRemainder` chooses the nearest even quotient on ties |
| `math.fma` | `mathFma(x,y,z)` | Integer multiplicands up to 2²⁶ in magnitude and addend up to 2⁵² in magnitude |
| `math.isclose` | `mathIsclose(a,b,p,q,t)` | Exact rational relative tolerance `p/q` and integral absolute tolerance `t`. Input magnitudes, numerator and denominator bounded by 10⁹. Tolerances must be nonnegative and `q>0` |
| `math.fsum` | `mathFsum(a)`, `mathPrefixSum(a)` | Up to 10⁶ terms of magnitude ≤10⁹. The sum is in the exact binary64 integer interval |
| `math.sumprod` | `mathSumprod(a,b)`, `mathPrefixDot(a,b)` | Two equal lengths up to 10⁶, terms of magnitude ≤10⁶ |
| `math.prod` | `mathProd(a)`, `mathPrefixProd(a)` | Up to 18 factors of magnitude ≤10, initial product 1 |

The strongest reusable contract for the divisor pair is on `mathDivisors`. It provides a trace in terminal-step-first order. Each division satisfies `x=q*y+r` and `0≤r<y`, adjoining steps match and the last forward remainder is zero. A common divisor of `x,y` divides `r=x−qy`. Conversely a common divisor of `y,r` divides `x=qy+r`. Therefore the trace preserves the set of common divisors through the terminal step. The zero-divisor base case returns an empty trace. The decreasing second argument proves termination.

The reduction certificates start with the identity and include every prefix. Each recurrence and the bound on the final component are verification obligations. Scalar wrappers check their prefix witness internally and publish simpler result bounds. Use the prefix form when a caller needs the full recurrence in a proof.

## Word operations

`std/py/numbersbits` implements the 64-bit profile of Go `math/bits`. Each `i` carries exactly its two's-complement bit pattern. For example, use `-1` to supply the unsigned word 2⁶⁴−1. A negative return likewise denotes an unsigned value with its top bit set.

* `numLeadingZeros64`, `numTrailingZeros64`, `numLen64`, `numOnesCount64`, `numRotateLeft64`, `numReverse64` and `numReverseBytes64` use Go's width-specific behavior. `numLogicalRight` shifts zeros into the high end. Python `int.bit_length` and `int.bit_count` use `numBitLength` and `numBitCount`, which count the magnitude.
* `numAdd64(a,b,carry)` and `numSub64(a,b,borrow)` return `NumCarry(word,carry)`. The second field holds borrow for subtraction. The input carry or borrow must be 0 or 1.
* `numMul64(a,b)` returns `NumProduct(high,low)`. `numDiv64(hi,lo,d)` returns quotient and remainder with the precondition `hi<d` in unsigned order. `numRem64(hi,lo,d)` requires only `d≠0`.
* The verifier checks the division step relation, its remainder bound and the 64-step loop invariant. The public division postcondition states the remainder bound and the zero case. The differential suite checks complete quotients against independent arbitrary-width integer arithmetic.

## Statistics and sorted order

`std/py/statistics` includes the four specialized modules below and `statisticsmoments`. All operate on dynamic integer vectors. Ratios are exact and can be unreduced.

| Module | Operations | Limits and representation |
|---|---|---|
| `statisticsorder` | `statSort`, `statOrder`, `statSorted`, `statMiddle`, `statMedianLow`, `statMedianHigh` | Stable insertion order by value and original position. Median functions require a nonempty vector |
| `statisticsorder` | `statBisectLeft`, `statBisectRight` | Python `bisect` boundaries for ascending vectors. The left boundary also implements Go `sort.SearchInts` |
| `statisticsquantiles` | `statMedian`, `statMedianGrouped`, `statQuantileAt`, `statQuantilesSorted`, `statQuantiles` | 1…10,000 observations of magnitude ≤10⁹. Group width is 1…10⁹. The caller supplies consistently spaced midpoints. Quantiles take 1…10,000 divisions and a boolean for inclusive versus exclusive interpolation. The indexed and sorted variants require sorted inputs |
| `statisticsmode` | `statFrequencyTrace`, `statFrequency`, `statFrequencies`, `statMode`, `statMultimode`, `statArgmax` | Encounter-order ties. `statMode` requires nonempty input. `statMultimode` returns an empty vector for an empty sample |
| `statisticsmoments` | `statMean`, `statWeightedMean`, `statPvariance`, `statVariance`, `statCovariance` | 1…1,000 observations of magnitude ≤10,000. Weights have the same bound, are nonnegative and have positive total. Sample variance and covariance require at least two observations. Paired lengths match |
| `statisticsfit` | `statLinearRegression(a,b,origin)`, `statCorrelation(a,b)` | Same limits as covariance. A regression constrained through the origin uses `origin=true`. Both records expose a `defined` flag and exact moments. The Pearson value is represented by `cross / sqrt(xx·yy)` with separated factors |
| `statistics` | `statFmean(a)` | 1…10⁶ observations of magnitude ≤10⁹. Returns a record with exact integer `total`, `n` and a binary64 `average` |

`statSort` returns a stable order certificate and the corresponding values. The checker proves that every index is in range, adjacent pairs strictly increase in lexicographic order of `(value,index)` and every returned value projects from the recorded source index. Strict order makes indices distinct. A length-`n` sequence of distinct indices drawn from `0…n−1` is a permutation. `statMiddle` exposes the same witness with both middle values.

`statCenter` stores `n·x−Σx` for each observation and a checked summation trace. The covariance and variance functions multiply these centered terms, then divide by `n²(n−1)` or `n³` as appropriate. The sorting and frequency implementations prioritize small, inspectable examples. They can require quadratic work and allocation. Vector length limits are representational or arithmetic bounds, not performance targets.

## Finite itertools

Import `std/py/itertools`. Unless specified, inputs are `[]i`. Generators expose lazy values to Enoch `for … in` and JSON arrays to `call`. The protocol's output and fuel limits still apply. A generator contract applies to each emitted value. The current proof system does not derive complete sequence equality, emission count or ordering from generator postconditions. The oracle suite checks complete streams on concrete inputs.

| Python operation | Enoch interface |
|---|---|
| `count`, `cycle`, `repeat` | `iterCount(start,step,n)` yields exactly the first `n` terms with bounds of 10⁹. `iterCycle(a,rounds)` takes a nonnegative number of passes. `iterRepeat(x,n)` is finite |
| `chain` and `chain.from_iterable` | `iterChain(a,b)` and `iterChainFromIterable(groups)` |
| `compress` | `iterCompress(a,mask)` takes `[]b` selectors and stops at the shorter input |
| `islice` | `iterIslice(a,start,stop,step)` with nonnegative bounds and a positive step, each ≤2³¹−1 |
| `pairwise`, `zip_longest` | `iterPairwise(a)`, `iterZipLongest(a,b,fill)` and `iterZip(a,b)` yield `IterPair(x,y)` |
| `batched`, `groupby` | `iterBatched(a,n)` includes a short tail. `iterGroupby(a)` groups adjacent equal integers. Both yield records with `start`, exclusive `stop` and `values`. A group also includes `key` |
| `dropwhile`, `takewhile`, `filterfalse` | `iterDropwhile(a,op,x)`, `iterTakewhile(a,op,x)` and `iterFilterfalse(a,op,x)` use one of `== != < <= > >=` as a string comparator |
| `starmap` | `iterStarmap(op,pairs)` accepts `+ - * min max` over pairs of magnitudes ≤10⁹ |
| `tee` | `iterTee(a)` returns two immutable snapshots. `iterTeeN(a,n)` returns `n` snapshots. Each consumer can traverse independently |
| `accumulate` | `iterAccumulate(a)` for the prefix-sum domain above, plus `iterAccumulateMin` and `iterAccumulateMax` |
| `product` | `iterProduct(a,b)` produces pairs. `iterProductRepeat(a,r)` produces repeated Cartesian rows |
| `combinations`, `combinations_with_replacement`, `permutations` | `iterCombinations(a,r)`, `iterCombinationsWithReplacement(a,r)` and `iterPermutations(a,r)`. Dedicated `iterCombinations2`, `iterCombinationsReplacement2` and `iterPermutations2` avoid the general candidate bound |

General arity uses lexicographic index rows. Equal values at different positions stay distinct. The candidate space is capped by `iterSmall(n,r)` where `n` is the source length. Allowed nonnegative pairs satisfy at least one bound in `(10,6)`, `(31,4)`, `(100,3)` or `(1000,2)` componentwise. This keeps enumeration within one million candidates before filtering. Empty rows and an empty input have the usual Cartesian identity behavior.

## Recheck

```sh
bin/enoch test std/py/math.en
bin/enoch test std/py/numbersfraction.en
bin/enoch test std/py/numbersbits.en
bin/enoch test std/py/statistics.en
bin/enoch test std/py/itertools.en
```

`make ports` runs the Enoch module sweep. The historical [numeric oracle](../tests/numeric_oracles.py) used the earlier JSON interface to sample edge cases, ratios, statistics, combinatorics and generator streams. See [verification scope](VERIFICATION.md) for the distinction between proved source properties and independent differential checks.

