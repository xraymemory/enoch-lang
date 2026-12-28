# Native authoring and comparison modules

These are Enoch source modules. The tools operate on supplied values. Tokenizing shell-like input never invokes a shell. Matching a name against a pattern never visits the filesystem. Parsing a configuration never reads another file.

```sh
bin/enochc verify std/py/shlex.en
bin/enochc verify std/py/fnmatch.en
bin/enochc verify std/py/markup.en
bin/enochc verify std/py/difflibdistance.en
bin/enochc verify std/py/configbase.en
```

## Tokenization and quoting

[`std/py/shlex`](../std/py/shlex.en) provides the POSIX-style, whitespace-splitting behavior of [shlex](https://docs.python.org/3.14/library/shlex.html). `shlexSplit(input,comments)` returns `{ok,offset,words}`. Empty quotes create a word even when no source bytes contribute to it. Adjacent quoted and unquoted pieces concatenate. Backslashes follow their surrounding quote state. Pass `true` to allow outside-quote `#` comments through the next newline. On an unterminated quote or trailing escape the routine returns no partial vector.

Use `shlexNext(input,start,comments,punctuation)` for one token or `shlexSeq` for lazy iteration. `shlexTokens` accepts the same punctuation option. The empty string disables it. `shlexOperators()` gives the common ASCII punctuation set. A delimiter run forms one token. No shell variable expansion, command substitution, wildcard expansion or evaluation occurs.

`shlexQuote` renders one argument and `shlexJoin` renders an argument vector, using the [text result convention](stdlib-text.md). The size precondition for a single argument reserves five bytes per possible apostrophe plus the outside quotes. This syntax is specific to POSIX-style tokenization. Pass separate argument values directly to an execution API whenever possible.

## Filename patterns

[`std/py/fnmatch`](../std/py/fnmatch.en) implements case-sensitive [filename patterns](https://docs.python.org/3.14/library/fnmatch.html). `fnmatchCase` consumes UTF-8 code points. `fnmatchBytes` consumes individual bytes. Both take the name first and the pattern second. They support `*`, `?`, ranges, leading `!` negation and a leading closing bracket as a literal member. An unmatched opening bracket is literal. A slash or leading dot is an ordinary character. The [separate Go path module](../std/py/pathgo.en) handles component boundaries instead.

`fnmatchFilter` and `fnmatchFilterFalse` preserve input order. The matcher retains the latest retry position and uses a decreasing measure over remaining input and pattern bytes. No recursion, regular-expression engine or host filename normalization is involved.

## XML

[`std/py/markup`](../std/py/markup.en) provides `markupEscape`, `markupUnescape` and `markupQuoteAttr` under the [default SAX conventions](https://docs.python.org/3.14/library/xml.sax.utils.html). The unescaper resolves the three predefined text escapes in one pass. Attribute quoting selects a delimiter and escapes tabs and line endings. `markupGoEscape` uses hexadecimal control references and decimal quote references for Go-style XML text.

`markupValid(value,isName)` checks UTF-8 and the corresponding [XML 1.0 character or name ranges](https://www.w3.org/TR/xml/). `markupElement(name,attributes,content)` emits a single element and rejects malformed names, illegal characters and repeated attribute names. Each `MarkupAttribute` holds `name` and `value`. Content is escaped as text. Name validation does not resolve namespace bindings. No DTD, external references, tree parser or custom entity resolver is present.

## Differences and edit distance

[`std/py/difflibbase`](../std/py/difflibbase.en) operates on `[]s`, often lines with original endings retained. It models [SequenceMatcher](https://docs.python.org/3.14/library/difflib.html) with no junk predicate and `autojunk=False`.

* `diffLongestMatch(a,b)` scans overlapping diagonals without a matrix. Ties choose the earliest first-input offset, then the earliest second-input offset. `diffLongest(a,b,lo,hi,start,stop)` restricts the search to two half-open intervals.
* `diffMatchingBlocks` splits around the best contiguous run, visits the two remainders and appends the conventional zero-size sentinel. `diffOpcodes` emits `equal`, `replace`, `insert` and `delete` with half-open offsets `i1,i2,j1,j2`.
* `diffRatio` returns an exact numerator and denominator. Two empty inputs compare as one. The matching heuristic is distinct from minimum-cost edit distance.

[`std/py/difflibdistance`](../std/py/difflibdistance.en) supplies unit-cost Levenshtein distance over decoded code points with `diffDistance`, or arbitrary integer sequences with `diffDistanceUnits`. The bounds for each dynamic-programming cell are proved inductively. A malformed input byte counts as one replacement code point.

[`std/py/difflib`](../std/py/difflib.en) imports both families. `diffUnified(before,after,oldName,newName,context)` emits a unified diff in a `TextResult`. It preserves the supplied line endings. The file headings and hunk ranges use LF. Equal runs longer than twice the context separate hunks.

The recursive block and diff APIs support 0…1024 items per side. The context argument is in 0…1024. `diffDistance` accepts up to 1024 input bytes per side and `diffDistanceUnits` accepts up to 1024 sequence elements per side. This bounds storage for the comparison algorithms. The separate longest-match scan accepts larger inputs.

## INI configuration

[`std/py/configbase`](../std/py/configbase.en) handles section headers, `=` and `:` assignments, `#` and `;` full-line comments, whitespace continuations and inherited `DEFAULT` values. Sections retain case. Option keys are ASCII-lowercased and blank or indentation handling uses spaces and tabs. The parser accepts CRLF and LF. Duplicate sections and duplicate explicit options are errors. `configParse(raw)` returns an ordered `Config`. On failure `line` identifies the first invalid physical line, and both output vectors are empty.

[`std/py/config`](../std/py/config.en) adds [basic ConfigParser interpolation](https://docs.python.org/3.14/library/configparser.html#interpolation-of-values). `configRaw` reads the stored value, `configGet` expands `%(option)s` and `%%`, and `configGetInt` and `configGetBool` convert the expanded text. Lookup checks local options before defaults. Unknown references, malformed interpolation and depth exhaustion return failure. The limit is ten nested expansions. `configAddSection` and `configSet` return new values. `configWrite` emits a normalized configuration with explicit options, tab-indented continuations and blank section separators. Comments and original spacing are not retained. Extended interpolation, file searching and arbitrary converter callbacks are outside this profile.

```enoch
Ђ "std/py/config"

►() §●==0 {
 doc←configParse("[DEFAULT]\nroot=/srv\n[build]\noutput=%(root)s/out\n")
 ◎←configGet(doc,"build","output")
 △◎.ok{★◎.value}
 0
}
```

## Checking these modules

Inspect the signatures and contracts in the source, then run `bin/enochc verify FILE` to check them. The proof claims include progress, access bounds, valid result ranges, equality of elements within reported longest matches, forward-ordered matching blocks, edit-cost bounds, and selected exact rendering and lookup properties. They do not establish full equivalence to CPython for all inputs.

Use `make ports` to run the Enoch module sweep. The [historical differential tests](../tests/format_oracles.py) used the former interpreter's JSON interface to compare results with CPython and an independent edit-distance matrix.

