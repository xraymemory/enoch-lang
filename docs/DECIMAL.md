# Finite decimal arithmetic

Use [std/platform/decimal](../std/platform/decimal.en) to read decimal text, perform exact coefficient arithmetic, and round under an explicit context. All computation uses Enoch integers, byte strings and [base-10⁹ integer limbs](../std/platform/bigcore.en). No operation converts its input through binary floating point.

```enoch
Ђ "std/platform/decimal"

►() §●==0||●==1{
 c←decimalDefault()
 subtotal←decimalMul("12","15.99",c)
 △¬subtotal.ok{→ 1}
 gross←decimalCalculate(subtotal.value,decimalParse("1.0825"),"*",c)
 △¬gross.ok{→ 1}
 display←decimalMoney(decimalString(gross).data,2,"ROUND_HALF_EVEN",",",".")
 △¬display.ok{→ 1}
 ★display.data
}
```

This multiplies a quantity and unit price, applies a fractional multiplier and formats the final value as `207.71`. Context precision counts significant digits. A number of digits after the decimal point is a separate rounding request.

## Values and contexts

`decimalParse(text)` returns `Decimal{ok,negative,digits,exponent}`. The numerical magnitude is the unsigned coefficient in `digits` multiplied by ten raised to `exponent`. Leading coefficient zeros are discarded. Trailing zeros and the sign of zero are preserved. For example, `-0012.300E+4` gives a negative coefficient of magnitude `12300` with exponent 1. Exact parsing never applies a context.

Input is 1–4,096 bytes of ASCII. A sign is optional. At least one decimal digit is required across both sides of the optional point. An optional `e` or `E` introduces a signed decimal exponent of up to six bytes, including its sign, with absolute value at most 4,096. Forms such as `.5`, `1.`, `-0.00` and `+12e-4` are valid. Whitespace, grouping separators, digit separators, NaN and infinity are rejected.

* `decimalDefault()` uses precision 28, `ROUND_HALF_EVEN`, adjusted exponent bounds −4096 to 4096, no clamp and no traps.
* `decimalContext(precision,mode)` changes the precision and rounding mode. The complete constructor is `DecimalContext(precision,rounding,emin,emax,clamp,traps)`. The predicate `decimalContextOK` checks precision 1–4096, an allowed mode, −4096 ≤ emin ≤ 0 ≤ emax ≤ 4096, and a trap mask of 0–255.
* The adjusted exponent is the stored exponent plus the coefficient length minus one. `decimalEtiny(c)` is `emin - precision + 1`. With clamping enabled, `decimalEtop(c)` is `emax - precision + 1`. Otherwise it is `emax`. High stored exponents may require appending zeros while keeping the numerical value.
* `decimalCreate(text,c)` parses and applies the context, retaining the quantum where possible. A `DecimalResult` has fields `ok`, `value`, `flags` and `error`. Failed operations carry an invalid value and a nonempty message. `decimalString(●)` returns an `Outcome` containing the formatted value or the error.

There is no ambient mutable context. To keep sticky flags for several operations, combine their `flags` fields with bitwise OR. Test with `decimalHas(●,mask)`. A trapped signal turns an otherwise valid result into a failure while retaining the flags. Invalid input, resource exhaustion, division by zero and overflowing finite results always fail. The library does not produce special floating values or saturate an overflow.

| Bit | Mask helper | Meaning |
|---|---|---|
| 1 | `decimalInvalid()` | Invalid input, operation, context or working limit |
| 2 | `decimalDivisionByZero()` | Nonzero dividend and zero divisor |
| 4 | `decimalOverflow()` | Adjusted exponent exceeds the upper bound |
| 8 | `decimalUnderflow()` | Tiny and inexact result during ordinary rounding |
| 16 | `decimalSubnormal()` | A tiny result below the normal exponent range |
| 32 | `decimalInexact()` | A nonzero discarded part |
| 64 | `decimalRounded()` | Digit removal, including removal of only zeros |
| 128 | `decimalClamped()` | Forced change to the stored exponent, including tiny results rounded to zero |

## Rounding

`decimalRound(text,places,c)` targets exponent `-places`, so negative places round to tens, hundreds and larger units. `decimalQuantize(text,quantum,c)` takes the exponent of the second literal and ignores its coefficient. The requested exponent must be in the context's representable range. A coefficient too wide for the precision causes failure. Quantization never raises the underflow flag. Positive stored exponents can still be reduced to the clamp ceiling.

| Mode | Decision on a nonzero discarded part |
|---|---|
| `ROUND_DOWN` | Toward zero |
| `ROUND_UP` | Away from zero |
| `ROUND_FLOOR` | Toward negative infinity |
| `ROUND_CEILING` | Toward positive infinity |
| `ROUND_HALF_DOWN` | Nearest, with ties toward zero |
| `ROUND_HALF_UP` | Nearest, with ties away from zero |
| `ROUND_HALF_EVEN` | Nearest, with ties ending at an even retained digit |
| `ROUND_05UP` | Away from zero if the last retained digit after truncation is 0 or 5, otherwise toward zero |

The rounding decision takes the final retained digit, the first discarded digit and a bit indicating whether anything after it was nonzero. The [decision routine](../std/platform/decimalcontext.en) specifies a separate equation for each mode. A quotient also supplies the nonzero-remainder bit, so a repeating decimal cannot accidentally become an exact tie.

## Arithmetic and display

| Operation | Behavior |
|---|---|
| `decimalAdd(a,b,c)`, `decimalSub`, `decimalMul`, `decimalDiv` | Text operands. Addition aligns the integers to the smaller exponent, multiplication adds exponents, and division preserves the difference of the input exponents where exact representation permits. |
| `decimalCalculate(x,y,op,c)`, `decimalDivideValues(x,y,c)` | Operate on parsed decimals. `op` is `"+"`, `"-"` or `"*"`. |
| `decimalFma(a,b,addend,c)`, `decimalSum(items,c)` | Accumulate exact intermediates and round once. A sum accepts up to 1,024 text values and 65,536 input bytes. |
| `decimalScaleBy(text,amount,c)` | Add an integer in −8192…8192 to the exponent before applying the context. |
| `decimalDivideInt(a,b,c)`, `decimalRemainder`, `decimalRemainderNear` | Integral quotient truncated toward zero and the corresponding signed remainder. The near variant uses the nearest integral quotient, choosing even at a tie. An integral quotient wider than the precision is invalid. |
| `decimalPowInt(text,power,c)` | Integer exponents −4096…4096. The input coefficient length times the absolute power must be at most 8192. Negative powers divide one by the exact power. Zero raised to zero is invalid. |
| `decimalSqrt(text,c)` | Nonnegative inputs including signed zero. Precision at most 512 and coefficient length at most 1,024. Uses nearest-even, independent of the context's rounding mode. The integer root iteration is bounded at 64 steps and checks the two adjacent squares before accepting. |
| `decimalToRatio(text)`, `decimalFromRatio(ratio,c)` | Convert to a reduced signed integer or `n/d` in an `Outcome`, or divide two signed integers under the context. A ratio input has at most 4,096 bytes. Rational conversion discards the scale and sign of zero. |
| `decimalCompare(a,b)`, `decimalSameQuantum(x,y)` | Compare two text values numerically, returning `"-1"`, `"0"` or `"1"` in an `Outcome`. Compare parsed values' stored exponents separately. |
| `decimalNormalize(x)`, `decimalNegate(x)`, `decimalMagnitude(x)` | Strip trailing coefficient zeros, flip the sign or clear the sign of a parsed decimal. Normalization gives zero exponent 0. |
| `decimalText(x)`, `decimalPlain(x)`, `decimalScientific(x,engineering)` | Use standard text with exponent notation for positive stored exponents or adjusted exponents below −6, force plain form, or force scientific form. Engineering exponents are multiples of three. |
| `decimalFixed(text,places,mode)`, `decimalMoney(text,places,mode,group,point)` | Produce fixed-place text with 0–4095 places and a precision ceiling of 4096. Grouped display inserts a separator every three integer digits. Each separator is a distinct single period, comma, apostrophe, underscore or space. |

Working storage is bounded at 9,000 coefficient digits and exponent magnitude 65,536, including alignment, guard digits, powers and exact intermediates. Some operations can fail on individually valid inputs before rounding. Plain display accepts stored exponents in −9000…9000. The lower-level integer routines also enforce their own limb and division limits. Keep `DecimalResult` values if the caller needs flags. Formatting helpers return only an `Outcome`.

## Verification and tests

The contracts cover representation, sign and exponent conditions, context validity, trap handling, local digit and carry equations, all eight rounding decisions and working bounds. The larger arithmetic routines depend on the [integer library](PLATFORM-DATA.md). The proofs do not establish a complete correspondence to an external decimal standard or a global mathematical equality for every arbitrary-precision operation.

```sh
bin/enochc verify std/platform/decimal.en
bin/enochc run tests/platform-decimal.en
bin/enochc run tests/platform-decimal-limits.en
```

The [native test program](../tests/platform-decimal.en) checks both signs across 3,200 rounding decisions, 2,048 fractional divisions against integer remainder arithmetic, 160 signed integer cases, a 4,096-digit carry, explicit powers and square roots. The closed tests also cover subnormal flags, clamping, traps, signed zeros, malformed inputs, exponent bounds and ties.

The [working-limit suite](../tests/platform-decimal-limits.en) checks a 4,096-digit repeating quotient, an 8,190-digit multiplication, a 512-digit square root, the exact power 2⁴⁰⁹⁶, 1,024 summed terms, and deliberate over-limit requests.
