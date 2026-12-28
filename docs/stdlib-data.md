# Native path and data libraries

These modules are Enoch source. They use value records, vectors, byte strings, bounded quantifiers and explicit contracts. The same functions are used by native programs and by the compiler's closed evaluator. Historical differential tests used other languages as oracles; those are not build dependencies. No function below imports foreign code or starts another process.

```enoch
Ђ "std/py/urllib"
Ђ "std/py/json"

►() §●==0{
 page←urlSplit("https://example.org/a?tag=cat&tag=tree")
 fields←urlParseQSL(page.query)
 ★jsonDumps(goURLValuesGet(fields,"tag"))
}
```

Inspect the actual signatures and contracts directly in the [URL module](../std/py/urllib.en), or use the self-hosted verifier to check the whole dependency closure.

```sh
bin/enochc verify std/py/path.en
bin/enochc verify std/py/urllib.en
bin/enochc verify std/py/base64.en
bin/enochc test std/py/json.en
bin/enochc verify std/py/csv.en
```

The tests use fixed seeds. They supplement symbolic proofs of the stated contracts. A length or range contract establishes that particular property. Full semantic equivalence to another implementation would require stronger specifications. Where an API can fail on data it typically returns a record with `ok b`. Offsets count bytes. Limits below refer to bytes unless otherwise stated.

## POSIX paths

`Ђ "std/py/path"` provides pure, lexical `posixpath` behavior. `pathBasename`, `pathDirname`, `pathSplit`, `pathSplitext`, `pathSplitdrive`, `pathSplitroot`, `pathIsabs`, `pathNormcase`, `pathJoin`, `pathNormpath` and `pathCommonprefix` follow their Python namesakes. Split results use named records such as `{head,tail}` or `{root,ext}`. Join and commonprefix take two arguments. Commonprefix compares bytes. Normalization accepts inputs through 4096 bytes, preserves precisely two initial slashes and resolves lexical dot segments. No symlink lookup, home-directory discovery, Windows drive handling or filesystem access occurs.

`Ђ "std/py/pathgo"` adds Go `path` operations `goPathBase`, `goPathClean`, `goPathDir`, `goPathExt`, `goPathIsAbs`, `goPathJoin`, `goPathMatch` and `goPathSplit`. This preserves differences such as `Base("") == "."`, `Ext(".env") == ".env"` and `Join("a","/b") == "a/b"`. Match consumes UTF-8 runes, recognizes stars, question marks, ranges, inverted classes and backslash quoting, and returns `{matched,error}`. The Unix `filepath` subset adds `goFilepathFromSlash`, `goFilepathToSlash`, `goFilepathIsLocal` and `goFilepathVolumeName`.

## UTF-8

`Ђ "std/py/utf8"` implements Go-style `unicode/utf8` primitives. The `utf8` prefix applies to `RuneLen`, `RuneStart`, `ValidRune`, `FullRune`, `DecodeRune`, `DecodeLastRune`, `EncodeRune`, `AppendRune`, `Valid` and `RuneCount`. `utf8At(data,index)` decodes a nonempty suffix. Decoders return `UTF8Rune{code,width,ok}`. Invalid encodings report U+FFFD, false and width one. Empty input reports width zero. An actual encoded U+FFFD reports true and width three. `utf8Runes` and `utf8Codes` are generators. `utf8ReplaceErrors` consumes the longest legal prefix of each malformed sequence, matching UTF-8 decoding with replacement, up to 8192 input bytes.

## URL parsing and queries

`Ђ "std/py/urllib"` provides the following forms.

| Python or Go operation | Enoch |
|---|---|
| `urllib.parse.quote`, `quote_from_bytes`, `quote_plus` | `urlQuote`, `urlQuoteFromBytes(raw,safe)`, `urlQuotePlus`, `urlEscape(raw,safe,plus)` |
| `unquote`, `unquote_plus`, `unquote_to_bytes` | `urlUnquote`, `urlUnquotePlus`, `urlUnquoteToBytes` |
| `urlsplit`, `urlunsplit` | `urlSplit`, `urlSplitWith(raw,defaultScheme,fragments)`, `urlUnsplit` |
| `urlparse`, `urlunparse` | `urlParse`, `urlParseWith(raw,defaultScheme,fragments)`, `urlUnparse` |
| `urljoin`, `urldefrag` | `urlJoin(base,relative)`, `urlDefrag` |
| `parse_qsl`, `parse_qs` | `urlParseQSL`, `urlParseQSLWith(raw,keepBlank,strict,separator)`, `urlParseQS` |
| `urlencode` | `urlEncode(pairs)`, `urlEncodeWith(pairs,safe,plus)` |
| `net/url` escape and unescape | `goURLQueryEscape`, `goURLPathEscape`, `goURLQueryUnescape`, `goURLPathUnescape` |
| `ParseQuery`, `Values.Get`, `Values.Has` | `goURLParseQuery`, `goURLValuesGet`, `goURLValuesHas` |

URL records use `scheme`, `netloc`, `path`, `query` and `fragment`, with a separate `params` field in `URLParsed`. Network locations remain opaque. The API handles structural splitting of valid URLs and does not implement hostname validation, IDNA conversion, port validation, DNS or protocol access. Reference resolution preserves explicit empty query and fragment markers as in Python 3.14. Escaping works on byte strings up to 1 MiB. Unquoting and splitting accept 8192 bytes, joining accepts 4096 combined bytes. Text unquote uses UTF-8 replacement. Byte unquote preserves invalid bytes. Go-style unescape reports a malformed percent escape through `{ok,text,offset}`.

Queries preserve order and duplicates. A pair is `{key,value}` and a group is `{key,values}`. Ordered parsing accepts 4096 input bytes, grouped parsing accepts 2048. Ordered encoding accepts up to 128 pairs with at most 1024 combined bytes per key/value pair. Supply repeated pairs for repeated keys. There is no dynamic object coercion.

## CSV

`Ђ "std/py/csv"` supports Python-style `csvRead(data)`, streaming `csvReader(data)`, `csvWrite(row)`, streaming `csvWriter(rows)` and `csvWriteRows(rows)`. Rows have type `[]s`. Default output uses CRLF and minimal quoting. `csvExcel()`, `csvExcelTab()` and `csvUnix()` provide dialects. Pass a dialect to `csvReadWith` or `csvWriteWith` to get a checked result record. `csvScan` reads a logical row from a byte offset, retaining quoted physical line endings.

`CSVDialect` contains integer ASCII delimiter and quote codes, an escape code (−1 disables it), booleans `doubleQuote`, `skipSpace` and `strict`, a mode and a line ending. Modes 0, 1 and 3 correspond to minimal, all and none. Values remain strings. The module does not infer numeric types. `goCSVReadAll` and `goCSVReadWith(data,delimiter,fields,trimSpace)` implement Go-style blank line suppression, embedded CRLF conversion and field-count checks. `fields` uses zero for first-row inference and −1 for variable widths. `goCSVWrite(row,delimiter,useCRLF)` selects Go-style output. Whitespace tests use ASCII.

The scanner accepts 8192 input bytes. Writers accept up to 128 fields per row and 2048 bytes per field. `csvWriteRows` materializes up to 64 rows. The generator handles additional rows without building a combined string.

## Base encodings

`Ђ "std/py/base64"` accepts arbitrary binary data for `base64Encode`, `base64UrlEncode`, `base64EncodeAlt`, `base32Encode`, `base32HexEncode` and `base16Encode`. The corresponding `Decode` functions return `BaseDecoded{ok,data,offset}`. `base64Decode` ignores nonalphabet bytes in Python's permissive mode. `base64DecodeAlt(raw,alt,validate)` selects strict validation and custom symbols, including `"+/"` for the standard alphabet. `base32DecodeWith` controls the alphabet, ASCII case folding, optional 0/1 substitutions, padding and Go newline handling. `base16DecodeWith` controls case folding.

Go counterparts include `goBase64Encode`, `goBase64Decode`, `goBase32Encode`, `goBase32Decode`, `goHexEncode`, `goHexDecode` and the corresponding `EncodedLen` and `DecodedLen` functions. Boolean arguments choose URL/hex alphabets and padding. The strict Go Base64 flag checks unused trailing bits. Decode failures expose an offset in the result record. Encoders and decoders accept inputs through 32 MiB. Decoders accumulate bounded chunks and join them once. The Enoch block contracts include the inverse equations reconstructing every source byte from the Base64, Base32 or Base16 digits.

## JSON

`Ђ "std/py/json"` implements recursive-descent JSON token and container parsing. `jsonLoads(raw)` returns `JSONValue{ok,kind,raw,start,stop}`. Successful kinds are `null`, `boolean`, `number`, `string`, `array` and `object`. Raw lexemes preserve integer precision, exponents and container text. `jsonRawDecode(data,index)` ends after a single value and does not skip leading whitespace. `jsonElements` and `jsonMembers` stream validated containers. Member order and duplicates are preserved. `jsonGet(data,key)` selects the last matching key. `jsonAt(data,index)` selects a nonnegative array index. Missing selections report `ok=false`. `jsonAsString`, `jsonAsBool` and `jsonAsInt` accept explicit fallback values. Integer conversion requires the strict signed 64-bit decimal form.

`jsonDumps` serializes a string with ASCII escaping. `jsonQuote` lets the caller choose ASCII and HTML-sensitive escaping. `jsonDumpsInt`, `jsonDumpsBool` and `jsonDumpsNull` serialize other typed primitives. `jsonDumpsArray` takes already serialized element strings. `jsonDumpsObject` takes parallel vectors of key strings and serialized values. Both validate every value before composing output. `goJSONValid`, `goJSONMarshalString`, `goJSONCompact`, `goJSONHTMLEscape` and `goJSONIndent` cover Go-style syntax checking, string encoding and layout operations.

The parser and selectors accept up to 16 MiB and 128 nested containers. Formatting and string serialization keep their separate 8 KiB input bounds. Selection validates the entire document before returning a hit. It skips strings without allocating decoded copies, compares decoded keys, and retains the last matching value by its byte offset. Escaped strings decode in blocks of up to 512 escapes. [The boundary tests](../tests/platform-json-large.en) exercise large strings, surrogate pairs, arrays and malformed tails. Use UTF-8 JSON, without a BOM. Python-style loading rejects invalid UTF-8. The byte-oriented Go syntax check focuses on JSON token structure. Unpaired escaped surrogates decode to U+FFFD. Nonfinite numeric extensions, callbacks and arbitrary Python/Go object reflection are outside these APIs. Composite writers accept up to 128 values with keys of up to 1024 bytes. Check each encoder's result before using it as input to another bounded operation.


## Calendar, dates and durations

`Ђ "std/py/calendar"` supplies Gregorian `calendarIsLeap`, `calendarLeapdays`, `calendarWeekday`, `calendarMonthRange` and `calendarMonthCalendar`. Monday is zero. Set another first weekday explicitly with `calendarMonthCalendarFrom(year,month,first)`. Its rows have type `[7]i`, with zeros outside the month. `calendarIterWeekdays`, `calendarIterMonthDays` and `calendarIterMonthDays2` are generators. Month and weekday names and abbreviations are English. `calendarTimegm` is UTC arithmetic. Leap-year testing applies to all signed integers, interval leap counts use years −999999…999999 and date operations support years 1…9999.

`Ђ "std/py/datetime"` includes the calendar module.

| Type | Fields |
|---|---|
| `PyDate` | `year, month, day` |
| `PyTime` | `hour, minute, second, microsecond` |
| `PyDateTime` | `date PyDate, time PyTime` |
| `PyDelta` | `days, seconds, microseconds` |

* `dateNew`, `timeNew` and `datetimeCombine` have validity preconditions. `dateToOrdinal` and `dateFromOrdinal` use the 1…3652059 domain. The inverse is proved with two decreasing binary searches and leap-interval identities.
* `dateWeekday`, `dateISOWeekday`, `dateDayOfYear`, `dateISOCalendar` and `dateFromISOCalendar` implement Monday-based indices, the ISO 1…7 weekday and the Thursday ISO week-year rule. `goTimeWeekday` uses Sunday = 0. `goTimeYearDay` starts at one.
* `dateISOFormat` and `dateFromISOFormat` cover extended and compact calendar dates. `timeFromISOFormat` accepts hours, optional minutes and seconds and a dot or comma fractional second truncated to microseconds. `datetimeFromISOFormat` combines a date with a T or space separator and a time, with midnight for a date alone. Parsers return `{ok,value}`. These APIs handle timezone-free fields. Named zones and timezone offsets require separate facilities.
* `datetimeUnixMicro`, `datetimeFromUnixMicro` and `goTimeUnixMicro` use a signed integer count of microseconds since 1970-01-01T00:00:00 UTC. `datetimeTimestamp` floors to a whole second. `datetimeFromTimestamp` and `dateFromTimestamp` interpret seconds in UTC. No operation reads a clock.
* `dateAddDays` and `dateDiff` use whole days. `datetimeAdd` and `datetimeDiff` implement exact microsecond arithmetic within the supported date range. `deltaNew` normalizes components, including negative offsets. `deltaAdd` and `deltaSub` support up to ±999999999 normalized days when the result fits. `deltaFromMicros` and `deltaTotalMicros` have narrower signed-integer conversion domains. `deltaWholeSeconds` floors.

```sh
bin/enochc test std/py/datetime.en
bin/enochc test std/py/calendar.en
```

## IP addresses and networks

`Ђ "std/py/ipaddress"` handles dotted-decimal IPv4 and network prefixes. `Ђ "std/py/ipaddress6"` adds IPv6 and includes the IPv4 functions. These functions are pure numeric and lexical operations. They perform no network activity.

* `ip4Parse(raw)` returns `{ok,address}`. `ip4New(a,b,c,d)` and `ip4FromPacked(s)` build a network-order integer. `ip4String`, `ip4Packed`, `ip4Octet` and `ip4ReversePointer` format or project it. Decimal components reject leading zeros.
* `ip4Network(address,prefix)` computes the network, broadcast, netmask, hostmask and number of addresses. `ip4CIDR(raw,strict)` accepts numeric prefixes or contiguous dotted netmasks and hostmasks. Strict mode rejects nonzero host bits. `ip4Contains`, `ip4Overlaps`, `ip4SubnetOf` and `ip4HostRange` work on intervals. Host ranges include both /31 endpoints and the sole /32 address.
* IPv6 uses `[8]i` in network order to preserve all 128 bits. `ip6Parse` returns `{ok,words,zone}` and accepts compressed notation, dotted IPv4 tails and optional scope IDs. `ip6String` and `ip6Exploded` format the words without a zone. `ip6Packed` and `ip6FromPacked` use exactly sixteen bytes. `ip6ReversePointer`, `ip6FromIPv4` and `ip6MappedIPv4` support reverse names and address conversion. `goIP6String` and `goNetip6String` apply their respective mapped-address spelling conventions.
* `ip6Network`, `ip6Netmask` and `ip6Broadcast` operate on all eight words. `ip6CIDR(raw,strict)` accepts numeric prefixes, defaulting to /128. `ip6Contains`, `ip6Overlaps` and `ip6SubnetOf` compare whole words and final partial words. Numeric prefix spellings accept up to three decimal digits.
* The families include loopback, multicast, link-local and unspecified predicates. `goIP4IsPrivate` tests the RFC 1918 ranges. `goIP6IsPrivate` tests unique-local IPv6 in fc00::/7. These fixed range tests make no assertion about public routability or Python-version-specific classifications.

```sh
bin/enochc test std/py/ipaddress.en
bin/enochc test std/py/ipaddress6.en
```

