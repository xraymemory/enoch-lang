# Native text and binary library

The modules below use Enoch code and immutable values. They neither import Python nor ask another process to execute a standard-library call. The path prefix `std/py/` groups ports and related operations. Several modules implement both Python and Go conventions.

Choose a focused import when the application uses only one part of the library. Each import adds its transitive functions and closed tests to the program's proof.

```enoch
Ђ "std/py/string"

►() §●==0 {
 parts←textSplit("red,green,blue",",",-1)
 joined←textJoin(textReverseParts(parts)," / ")
 △ joined.ok{★joined.value}
 ★textUpper("ready")
 0
}
```

```sh
bin/enochc verify std/py/textwrap.en
bin/enochc test std/py/textbinary.en
bin/enochc verify std/py/bytesparts.en
bin/enochc verify std/py/textformat.en
bin/enochc verify std/py/textcodec.en
```

## Common conventions

* `s` holds arbitrary bytes. Unless specified as Unicode-aware, a position, length or field width counts bytes. String and byte APIs share this representation. Integer values use signed 64-bit arithmetic.
* A `TextResult` is `{ok b,value s}`. Failure carries an empty value. Always inspect `ok` because an empty success is common. Invalid arguments that must be ruled out by callers appear as `pre` conditions. This explicitly separates statically proved input domains from data-dependent parse failures.
* `textSplit` and `textRSplit` take a Python **number of splits**. A negative number selects all splits. `textGoSplit` takes the Go **number of output items**, with zero yielding an empty vector.
* `textFind` and `textRFind` use −1 for absence. `textIndex` and `textRIndex` require the caller to establish presence. Positions count from zero. Ranges exclude the upper endpoint. Negative bounds in the Python-style range helpers count backward and are clamped.
* An Enoch caller uses positional arguments and can express non-UTF-8 byte strings with escapes such as `"\xff\x00"`. A compiled `for … in` consumer receives each generator value directly.
* The declarations in each `.en` module include the exact signatures, preconditions and postconditions. `bin/enochc verify FILE` checks these across the whole import closure.

## Modules

| Import after `std/py/` | Capabilities |
|---|---|
| [stringbase](../std/py/stringbase.en) | All nine [Python string constants](https://docs.python.org/3.14/library/string.html) as zero-argument definitions. ASCII alphabetic, numeric, word, printable, whitespace and case predicates. |
| [stringcase](../std/py/stringcase.en) | ASCII uppercase, lowercase, title, capitalization, case swap, case folding, ROT13 and byte reversal. The balanced range map preserves byte length and proves the output at every position. |
| [bytessearch](../std/py/bytessearch.en) | Search, rightmost search, range-restricted search and count, slicing, prefix and suffix checks/removal, partition and reverse partition. `TextPartition` returns `head`, `sep` and `tail`. |
| [bytestrim](../std/py/bytestrim.en) | Left, right and two-sided stripping with either the bytes whitespace set or explicit byte sets. Byte and set search, cut, cut-prefix/suffix, common prefix length and lexicographic byte comparison. |
| [textjoin](../std/py/textjoin.en) | Balanced concatenation of `[]s` with separators and explicit overflow reporting. |
| [bytesparts](../std/py/bytesparts.en) | Python [bytes](https://docs.python.org/3.14/library/stdtypes.html#bytes-and-bytearray-operations) split, rsplit, whitespace split with maxsplit, custom field delimiters and splitlines. Lazy `textSplitSeq`, `textFieldsSeq` and `textLines`. |
| [bytespad](../std/py/bytespad.en) | Repetition, left and right justification, Python-style center bias, sign-preserving zero fill and arbitrary single-byte fill. |
| [bytesedit](../std/py/bytesedit.en) | Replacement including empty needles, tab expansion with carriage-return and line-feed column resets, 256-byte translation tables and deletion sets. |
| [byteshex](../std/py/byteshex.en) | Lowercase and uppercase hex, left/right grouping, strict hex decoding and `bytes.fromhex` whitespace rules. Corresponds to [binascii](https://docs.python.org/3.14/library/binascii.html) and [encoding/hex](https://pkg.go.dev/encoding/hex) functionality. |
| [bytes](../std/py/bytes.en) | Aggregates the byte operations above, [UTF-8 primitives](../std/py/utf8.en) and strict UTF-8/ASCII decoding. |
| [stringgo](../std/py/stringgo.en) | [Go strings](https://pkg.go.dev/strings) and [bytes](https://pkg.go.dev/bytes) conventions for rune counts and lookup, empty separators, split-after, fields, Unicode-space trimming, replacement and invalid UTF-8 runs. |
| [stringtemplate](../std/py/stringtemplate.en) | Default Python `string.Template` delimiter and names. Validate, enumerate unique identifiers in occurrence order, substitute or preserve missing fields with `safe=true`. Keys and values are parallel vectors. |
| [string](../std/py/string.en) | Imports the preceding string and byte families and adds Unicode whitespace tokenization, Unicode line breaks and `capwords` with ASCII case mapping. |
| [textwrap](../std/py/textwrap.en) | [Wrapping and filling](https://docs.python.org/3.14/library/textwrap.html) with eight-column tab stops, hard breaks, optional hyphen breaks, indentation, dedenting and shortening with a caller-supplied placeholder. `textWrap` returns `{ok b,lines []s}`. Width counts decoded code points. |
| [textnumber](../std/py/textnumber.en) | Signed integer formatting and parsing in bases 2…36 including the signed minimum. Python-style versus Go-style whitespace, prefix, underscore and base-zero behavior. [Go boolean spellings](https://pkg.go.dev/strconv#ParseBool). |
| [textformat](../std/py/textformat.en) | Integer and string format specs with ASCII fill, alignment, signs, alternate prefixes, zero padding, grouping and string precision. Escaped braces, automatic, numbered and named fields, `!s` and static string specs. |
| [textio](../std/py/textio.en) | Persistent readers with seek, independent read-at, partial reads, byte/rune lookahead and unread, delimiter-based consumption, and fragment builders. Advance by passing the returned `next` to the next operation. `textFinish` combines immutable fragments and checks the stored byte count. |
| [textbinary](../std/py/textbinary.en) | Little/big-endian 1-, 2-, 4- and 8-byte words plus [Go-style varints](https://pkg.go.dev/encoding/binary) and signed zigzag conversion. Width zero means incomplete input, negative means overflow. Raw 64-bit words use signed integer bit patterns. |
| [textstruct](../std/py/textstruct.en) | [Python struct](https://docs.python.org/3.14/library/struct.html) integer and bytes profile. Standard `< > ! =` prefixes and little-endian LP64 native `@` alignment. Repeated `x c b B ? h H i I l L q Q`, byte fields `s p`, native `n N`, layout inspection, pack, unpack and incremental framed iteration. Use `textIntArg` or `textBytesArg` to build a value vector. |
| [textcodec](../std/py/textcodec.en) | Native [character codecs](https://docs.python.org/3.14/library/codecs.html) for ASCII, Latin-1, UTF-8, UTF-8 with signature, UTF-16 and UTF-32, including both explicit byte orders and automatic BOM handling. Generic UTF-16/32 default to little endian. Strict, ignore and replacement policies. Encoding expects the input text to be valid UTF-8. |
| [texthtml](../std/py/texthtml.en) | [HTML escaping](https://docs.python.org/3.14/library/html.html) with Python or Go quote spellings, numeric references and longest-match named reference decoding. [Entity data](../std/py/texthtmlnames.en) groups all 2,231 [HTML names](https://html.spec.whatwg.org/multipage/named-characters.html) by first letter, including legacy semicolon-free entries. |
| [textqp](../std/py/textqp.en) | [Quoted-printable](https://docs.python.org/3.14/library/quopri.html) body encoding/decoding with tab quoting and Python header mode. Handles soft line breaks and permissive doubled equals. |
| [textmime](../std/py/textmime.en) | [MIME Base64 lines](https://www.rfc-editor.org/rfc/rfc2045) and [encoded words](https://www.rfc-editor.org/rfc/rfc2047) for unstructured values. UTF-8 Q and B encoding splits between complete code points at the 75-byte word limit, with decoding for the supported codec names. |
| [textmail](../std/py/textmail.en) | Ordered, duplicate-preserving mail header parsing, unfolding, rendering, case-insensitive lookup and canonical header names. Media-type parsing and formatting support ordinary and quoted parameters with backslash escapes. |
| [texttar](../std/py/texttar.en) | Pure byte-oriented [USTAR](https://docs.python.org/3.14/library/tarfile.html#tarfile.USTAR_FORMAT) archive construction, checksum validation, cursor iteration, lookup and unpack. File and directory constructors and link metadata. No filesystem extraction. |

## Verification and scope

Postconditions state what is established. Among the stronger properties are exact byte maps, rightmost-match exclusion of every later index, preservation of unaffected builder fragments, sign-preserving padding, exact hex nibble positions, endian word projections, cursor movement and bounded varint framing. For operations like wrapping, templates and mixed-field parsing, contracts often specify output limits, error representation, special cases and progress. Arbitrary-input equivalence to a reference language is not established by those weaker contracts. Every loop carries either a structural bound or a decreasing measure.

Some conventions deliberately narrow the input domain. The byte methods make no locale-dependent changes. ASCII transforms preserve bytes above 127. The wrapping algorithm treats non-ASCII characters as letters when testing word-internal hyphens. It implements the common paragraph layout options, without arbitrary subclass callbacks, sentence-spacing heuristics or all `TextWrapper` attributes. String formatting does not evaluate Python expressions, traverse arbitrary objects or implement floating-point and locale-dependent formatting. The binary profile excludes pointer fields, floating-point fields and zero-sized Pascal fields. Packed unsigned numeric input is limited to nonnegative `i` values. Use `textPutWord` for the high unsigned 64-bit patterns. Binary and text APIs do not expose mutable aliases. The codec table is fixed. No host codec registry or custom exception callback is used.

The MIME helpers process individual values and bodies, with no mail transport or multipart state machine. The header parser accepts LF or CRLF, preserves duplicate fields, unfolds continuations with a single space and leaves the body unchanged. The media-type profile rejects duplicate parameters and does not combine RFC 2231 continuations. Quoted-printable follows CPython's text-line conventions, including conversion to the first encountered line ending. For arbitrary binary payloads use Base64.

The USTAR profile uses octal fields, literal path names and 512-byte blocks. It supports regular files, directories and link metadata, skips ownership names, and stops at two zero records. It does not process PAX extended attributes, sparse entries, GNU extensions or compression. Entry names are data, including any directory separators. The API has no operation that writes an entry to a host path.

Use `make ports` to run the Enoch module sweep. The [historical differential tests](../tests/text_oracles.py) use the former interpreter interface to check generated values and boundary cases, including HTML references. They are not part of the standalone build.

