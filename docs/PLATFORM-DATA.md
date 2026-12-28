# Native data and numeric modules

The seven imports below expose all 126 public function names from the former data and numeric bindings. They contain Enoch definitions, tables and tests. No runtime path launches a provider. The shared [binary64 kernel](../std/realkernel.en) is linked from [std/real](../std/real.en) using the compiler's closed set of checked numeric definitions.

Run `bin/enochc run examples/library.ens` for a combined example with Unicode, regular expressions, a number larger than 64 bits, a square root and a UTC date. Run `bin/enochc build examples/library.ens --keep-all -o build/library` to retain the entire import graph for a machine-code audit.

## Verification and limits

These numbers are from the installed RC-D self-hosted compiler. Each row describes an import closure, so shared functions appear in several rows. The API column counts the original public names. Extra helpers and extensions are available too.

| Import | API | Functions | Obligations | Consistency checks | Closed tests |
|---|---:|---:|---:|---:|---:|
| `std/platform/big` | 11 | 71 | 1,238 | 54 | 4 |
| `std/platform/encoding` | 17 | 87 | 841 | 75 | 4 |
| `std/platform/html` | 2 | 81 | 954 | 36 | 6 |
| `std/platform/math` | 52 | 169 | 2,080 | 134 | 12 |
| `std/platform/quote` | 3 | 66 | 815 | 42 | 4 |
| `std/platform/regex` | 12 | 200 | 2,262 | 161 | 15 |
| `std/platform/unicode` | 29 | 82 | 1,057 | 58 | 6 |

`bin/enochc verify std/platform/regex.en` shows the source obligations and closed tests for one closure. Contracts include structural bounds, arithmetic identities, domain conditions and failure cases. They have different strengths. In particular, the numerical approximation routines have no proved global error bound, and the regex implementation has no proved equivalence to a separate formalization of Go's regex language. The larger native regressions below add evidence about behavior outside the closed examples.

Some old signatures were transparent `spec` declarations backed by an unavailable service. Many working replacements are ordinary `pure` functions with contracts. Call them in executable code and reason using their postconditions. A `spec` body can only call transparent definitions and approved primitives.

## Binary encodings, HTML and quotation

`std/platform/encoding` implements standard and extended-hex Base32, padded and raw standard and URL Base64, hexadecimal, 16-byte hex dumps and unframed Ascii85. The shared [base codecs](../std/py/base64.en) prove per-block inverse digit equations and bound the carry in each decoder. Their input limit is 32 MiB. The decoder joins bounded chunks once. For a byte error offset use `goBase64Decode`, `goBase32Decode` or `goHexDecode` directly.

`ascii85Encode` compresses a complete zero group to `z`. The encoder accepts up to 26,843,544 bytes so its maximum output fits a 32 MiB `Outcome`. The decoder ignores bytes through ASCII space and rejects overflowing groups, embedded `z` digits and a single-digit final group. It accepts the raw alphabet without Adobe framing. `Outcome.ok` distinguishes an empty success from an invalid input.

`std/platform/html` escapes both quotes as numeric references, resolves named and numeric references once and preserves unknown names. The underlying [HTML name table](../std/py/texthtmlnames.en) is compiled into the module. Escape input is bounded at 357,913,941 bytes and unescape input at 268,435,455 bytes.

`std/platform/quote` has `goQuote` and `quoteASCII` for double-quoted literals. Their input limit is 536,870,911 bytes. Invalid UTF-8 bytes are represented by individual hexadecimal escapes. `goUnquote` handles double-quoted, raw and single-character forms. Octal and two-digit hexadecimal escapes produce bytes. Four- and eight-digit Unicode escapes produce UTF-8 and reject surrogates. The unescaper accepts up to 32 MiB plus the delimiters and rejects malformed UTF-8 inside interpreted literals. These forms follow the [Go literal grammar](https://go.dev/ref/spec#String_literals).

## Integers and fractions

`std/platform/big` accepts signed base-ten integer input through 9,001 bytes, including a leading sign. No space, underscore or alternate radix is accepted. `bigAdd`, `bigSub`, `bigMul`, `bigQuo`, `bigRem` and `bigCmp` return an `Outcome` with canonical decimal text. Quotients truncate toward zero. Remainders have the dividend's sign and strictly smaller magnitude than the divisor. `bigGcd` returns the nonnegative greatest common divisor.

The implementation uses base-10⁹ limbs. Diagonal multiplication emits one output limb at a time. Its two-word bound avoids signed overflow of the sum of a full diagonal. Long division checks the sign and magnitude of the remainder and recomputes the input from the quotient, divisor and remainder before returning. Arithmetic has a 2,048-limb internal limit.

`ratNormalize`, `ratAdd`, `ratSub`, `ratMul`, `ratQuo` and `ratCmp` accept signed integers, integer fractions and finite decimal literals including decimal exponents. Inputs are limited to 4,096 bytes and exponent magnitudes through 4,096. The exponent field is at most six characters including its sign. Fractions are reduced with a positive denominator. An integer result omits the denominator. Both comparison functions return `"-1"`, `"0"` or `"1"`.

## Binary64

`std/platform/math` adds rounding, remainder, neighboring values, powers, inverse circular and hyperbolic functions, logarithms, error functions, gamma and order-zero and order-one Bessel functions to the shared kernel. The implementation handles signed zero, subnormal values, NaNs, infinities and domain errors explicitly. The API follows the [Go math package](https://pkg.go.dev/math) where specified in the individual contracts.

`parseReal` consumes a signed decimal integer, decimal fraction or decimal exponent using the exact rational parser. It also recognizes case-insensitive `NaN`, `Inf` and `Infinity`, with an optional sign for infinities. Invalid input and finite overflow return the supplied fallback. Hexadecimal floating literals and digit separators are outside this grammar. `fma` aligns exact integer significands, performs a signed multiply-add and rounds once. Parsing and fused arithmetic choose between adjacent values using the doubled integer remainder and ties-to-even rule.

`formatReal` compares candidate digit strings with the exact binary64 midpoints. It uses decimal exponent notation below 10⁻⁴ or from 10⁶ upward. `formatFixed` accepts `-1` for shortest fixed-point output or `0..4096` digits after the decimal point. It rounds the exact dyadic decimal expansion, including midpoint ties.

The special functions use the [DLMF error-function series](https://dlmf.nist.gov/7.6), [continued fraction](https://dlmf.nist.gov/7.9), [log-gamma expansion](https://dlmf.nist.gov/5.11), [Bessel definitions](https://dlmf.nist.gov/10.2), [integer-order power series](https://dlmf.nist.gov/10.8) and [large-argument expansions](https://dlmf.nist.gov/10.17). Transcendental results are binary64 approximations. Equality to another library's last bit should not be assumed.

## Dynamic regular expressions

`std/platform/regex` performs unanchored, leftmost-first searches. Use `\A` and `\z` to anchor both ends. `regexCompile(pattern)` returns an inspectable program or a diagnostic. `regexSearch(program,text,from)` takes a byte offset, and `regexMatches(program,text)` yields nonoverlapping results. A match contains byte offsets, including both ends of group zero. A missing capture has offsets `-1,-1` and appears as an empty group string.

- `regexValid`, `regexMatch`, `regexFind` and `regexFindAll` cover validity, boolean search, the first matched bytes and all matched strings.
- `regexGroups` and `regexOffsets` report the first match. `regexNames(pattern,text)` returns the pattern's capture names, including an empty name for group zero, independently of the subject.
- `regexReplace` accepts numbered and named dollar references, braced names and a doubled dollar for a literal dollar sign. `regexReplaceLiteral` inserts bytes directly. `regexSplit` and `regexQuote` split subjects and escape metacharacters.
- `wildcardMatch` uses path-component glob rules. A star cannot cross a slash.

The grammar includes alternation, ordinary and named captures, noncapturing groups, dot, ranges, negation, POSIX ASCII classes, Unicode properties, word boundaries, anchors, quoted literal runs, counted repetition and greedy or lazy quantifiers. Flags `i`, `m`, `s` and `U` can be scoped to a group. Digit, word and whitespace shorthands are ASCII. Unicode property names use the tables below. Inline comments, lookaround, backreferences and conditional groups are unsupported. The grammar is an independent subset with extensions including Unicode escapes.

Limits are 4,096 pattern bytes, 2,048 compiled instructions, 32 captures, 63 nested groups, 256 terms per class and a repeat count of 1,000. String outcomes have a 32 MiB bound. Invalid patterns return false or an empty vector for APIs without an error channel. `regexFind` distinguishes no match from a successful empty match.

The ordered Thompson interpreter visits each reachable instruction at most once per subject position within a search. An accepted branch can be displaced only by a higher-priority continuation. At UTF-8-safe segment boundaries the engine retains just the ordered active threads, captures and provisional result. This bounds temporary storage independently of subject length for a single search. Collecting all matches still requires space for the results.

## Unicode 17.0.0

`std/platform/unicode` uses the [Unicode 17.0.0 Character Database](https://www.unicode.org/Public/17.0.0/ucd/) and the [Unicode License v3](../std/platform/unicode-license.txt). `unicodeCategory` returns the two-letter general category. `unicodeIn` accepts short and long category names, script aliases, scripts and binary properties. The generated data includes 4,144 category runs, 2,996 case and simple-fold rows, and 12,061 intervals over 231 scripts and properties. Enumerated `InCB` values are excluded. Name lookup is case-sensitive.

The rune and string APIs implement simple one-code-point mappings. `runeFold` cycles in ascending code-point order within a simple-fold class. `equalFold` compares canonical simple-fold keys. `titleUnicode` maps every code point to its simple titlecase value. Normalization, locale-sensitive special casing and multi-character case expansions are outside this API. `repairUTF8` replaces each contiguous run of malformed bytes once. `runeCodes` emits one replacement per invalid byte, and `fromRunes` encodes invalid scalar values as U+FFFD.

### Regenerate the tables

Download `UnicodeData.txt`, `CaseFolding.txt`, `Scripts.txt`, `PropList.txt`, `DerivedCoreProperties.txt` and `PropertyValueAliases.txt` from the pinned directory above. Keep LF line endings and the accompanying license. The [verified generator](../tools/platform-ucd.en) takes an input directory and a destination directory. It emits only byte-escaped Enoch string literals and a fixed set of declarations. The category, case and property files are separate so consumers such as quotation need only the category data. Version and structural checks assume the input files were obtained from the trusted distribution.

```sh
mkdir -p build/unicode-data build/unicode-generated
for name in UnicodeData CaseFolding Scripts PropList DerivedCoreProperties PropertyValueAliases
do
  curl -fsSL "https://www.unicode.org/Public/17.0.0/ucd/$name.txt" -o "build/unicode-data/$name.txt"
done
bin/enochc build tools/platform-ucd.en -o build/platform-ucd
build/platform-ucd build/unicode-data build/unicode-generated
for name in unicodeclassesdata unicodecasedata unicodepropsdata
do
  cmp "build/unicode-generated/$name.en" "std/platform/$name.en"
done
```

## Native regressions

```sh
for name in arithmetic codecs math regex unicode
do
  bin/enochc build "tests/platform-data-$name.en" --keep-all -o "build/test-$name"
  "build/test-$name"
done
```

- [Arithmetic](../tests/platform-data-arithmetic.en) compares 512 small integer pairs with a signed-word oracle, checks 64 larger products and verifies a 4,096-digit square and division.
- [Codecs](../tests/platform-data-codecs.en) round-trip 257 binary prefixes, all byte values and 32 KiB multi-chunk data.
- [Binary64](../tests/platform-data-math.en) checks 8,392 round trips over every binary exponent, exact midpoints, fused cancellation, error-function inverses and a Bessel identity.
- [Regex](../tests/platform-data-regex.en) scans an ambiguous failed pattern and checks a successful Unicode capture crossing segment boundaries on a million-byte subject. It also checks replacement, splitting and match collection.
- [Unicode](../tests/platform-data-unicode.en) audits every stored category interval, case row, fold orbit and script or property interval endpoint.
