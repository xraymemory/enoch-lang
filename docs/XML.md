# XML and XML-RPC in Enoch

`std/platform/xml` provides a pull reader, an event generator, an escaped writer and an indexed document tree. `std/platform/xmlrpc` adds typed XML-RPC messages. Both run entirely in Enoch. Neither module opens files, fetches URLs nor resolves external resources. A caller supplies the bytes and chooses any transport.

## Reading an XML document

```enoch
Ђ "std/platform/xml"

►() §●==0||●==1{
 doc←xmlParse("<catalog xmlns='urn:books'><book id='7'>雪 &amp; tea</book></catalog>")
 △¬doc.ok{★doc.error;→ 1}
 book←xmlFindChild(doc,doc.root,"urn:books","book")
 △ book<0{→ 1}
 ★xmlAttributeValue(doc,book,"","id").data
 ★xmlContent(doc,book,■).data
}
```

The output is `7` followed by `雪 & tea`. Names contain `prefix`, `local` and the resolved namespace `uri`. The default namespace applies to elements. An unprefixed ordinary attribute has an empty URI. Prefix bindings are scoped, apply to the entire opening tag and revert on close. The implicit `xml` prefix has its standard namespace. Declaration attributes are retained in the XMLNS namespace.

`xmlParse` returns `XmlTree{ok,error,at,root,events}`. On failure `root` is `-1` and the event list is empty. `at` is the source byte offset of the detected error, sometimes the start of an offending token. On success it is the input size. Element IDs are start-event indices, local to that document.

| Operation | Result |
|---|---|
| `xmlValid(bytes)` | Consume the event stream and check the entire document. |
| `xmlElement(doc,id)`, `xmlElementNamed(doc,id,uri,local)` | Check the index and optionally the expanded name. |
| `xmlElementEnd(doc,id)`, `xmlParent(doc,id)` | Matching end-event index or enclosing element index. Missing entries return `-1`. |
| `xmlChildren(doc,id)`, `xmlFindChild(doc,id,uri,local)` | Ordered direct children or the first matching direct child. |
| `xmlAttributeValue(doc,id,uri,local)` | An `Outcome` distinguishing missing attributes from present empty values. |
| `xmlContent(doc,id,deep)` | Text and CDATA in document order. `false` selects direct character data and `true` includes descendants. |
| `xmlSerialize(doc)` | Re-encode the event stream, checking the writer state at every step. |

The tree stores mixed content in one flat event arena. Subtree operations scan the relevant interval. No recursive heap of parent or child pointers is constructed.

## Streaming

Initialize `r=xmlReader()`. Feed at most 65,536 bytes through `r=xmlFeed(r,chunk,final)`. Drain `xmlNext(r)`, replacing `r` with the returned `reader` after each pull. The last feed sets `final=true`, including for an empty final chunk.

| Event kind | Meaning |
|---|---|
| `need` | A token is incomplete. Supply more bytes. |
| `start`, `end` | A resolved element name and its zero-based nesting depth. A start includes attributes. A self-closing tag produces a start and a synthetic end, both with `empty=true`. |
| `text`, `cdata` | Decoded character data. Adjacent text events can belong to the same logical content. |
| `comment`, `instruction`, `declaration`, `bom` | XML comment, processing instruction, XML declaration or UTF-8 byte order mark. |
| `eof` | A final input ended with exactly one closed document element. |
| `error` | Terminal failure. Read `event.text` and `event.at`. |

`event.at` and `event.end` are absolute byte offsets with an exclusive upper bound. Entity decoding and line-end normalization leave the source offsets unchanged. Each ordinary pull strictly decreases `2*len(buffer)+len(openElements)`. The synthetic closing event consumes a stack entry without requiring another input byte. A reader holding an error keeps reporting the failure.

`xmlEvents(text)` is the bounded-input convenience generator. It feeds 32 KiB chunks and yields all ordinary events and a possible final error. It handles `need` and `eof` internally. Consume the generator to completion before treating a stream as a valid document. An earlier event cannot predict that a later closing tag is correct.

## Writing

```enoch
Ђ "std/platform/xml"

►() §●==0||●==1{
 name←XmlName("b","book","urn:books")
 attrs←Ψ║(XmlAttribute)xmlNamespace("b","urn:books")
 attrs←Ψattrs xmlPlainAttribute("id","a&b")
 events←Ψ║(XmlEvent)xmlStart(name,attrs)
 events←Ψevents xmlTextEvent("<title>")
 encoded←xmlEncode(Ψevents xmlEnd(name))
 △¬encoded.ok{★encoded.error;→ 1}
 ★encoded.data
}
```

This produces `<b:book xmlns:b="urn:books" id="a&amp;b">&lt;title&gt;</b:book>`. `xmlEmpty(name,attrs)` emits a complete empty element. `xmlVersion10()` supplies an optional UTF-8 declaration. To stream pieces, begin with `w=xmlWriter()`, call `step=xmlWrite(w,event)` and consume `step.data` only when `step.writer.error==""`. Replace `w` with `step.writer` and finally check `xmlFinish(w).ok`.

The writer checks that every markup fragment reparses as one event with matching names, resolved namespace URIs and values. Supply namespace declarations explicitly. `xmlEscape` and `xmlEscapeAttribute` are also available independently. Attribute tabs and newlines and literal carriage returns are escaped as numeric references so reading recovers the supplied values. `xmlUnescape` decodes ordinary character data once.

Serialization preserves structure and values. Original quote choices, numeric-reference spellings, empty-tag shorthand and source line endings may change. Comments and CDATA must be representable as one legal XML token. A successful streaming prefix can precede a later failure. Use `xmlEncode` or `xmlSerialize` for a complete checked result before writing externally.

## Accepted profile and bounds

The grammar is a UTF-8 profile of [XML 1.0 Fifth Edition](https://www.w3.org/TR/xml/) with [Namespaces in XML 1.0](https://www.w3.org/TR/xml-names/). It accepts an optional initial UTF-8 BOM and XML 1.0 declaration. Invalid UTF-8, disallowed characters, duplicate expanded attributes, mismatched tags, undeclared prefixes, reserved namespace misuse and multiple roots fail. A declaration with another encoding or version fails. Namespace names are opaque non-whitespace strings without URI dereferencing or full URI syntax validation.

Only the five predefined named entities and valid numeric character references are supported. DTDs, internal or external entity declarations, custom entities, XInclude processing, schemas, XPath, canonical XML and alternate character encodings are outside this profile. XInclude-shaped elements are ordinary elements without side effects.

| Quantity | Bound |
|---|---:|
| Source stream offsets | 2³¹−1 bytes |
| Input chunk / buffered bytes | 65,536 / 131,072 |
| One markup token, including comments and CDATA | 65,536 bytes |
| Ordinary text per event | Up to 32 KiB, split at safe boundaries |
| Qualified name / reference | 1,024 / 32 bytes |
| Element depth / attributes per element / active namespace bindings | 128 / 256 / 1,024 |
| Tree input, string output or collected writer output | 32 MiB |
| Stored tree or collected writer events | 65,536 |

## XML-RPC

The [XML-RPC protocol](https://xmlrpc.com/spec.md) codec works on XML payloads only. Method invocation, network dispatch, HTTP and authentication belong to the caller.

```enoch
Ђ "std/platform/xmlrpc"

►() §●==0||●==1{
 args←ΨΨ║(XmlRpcValue)xmlRpcInt(41)xmlRpcString("a & b")
 request←xmlRpcCall("catalog.lookup",args)
 △¬request.ok{→ 1}
 parsed←xmlRpcDecode(request.data)
 △¬parsed.ok||λparsed.values!=2{→ 1}
 ★parsed.method
 ★xmlRpcRoot(parsed.values[0]).word
}
```

`xmlRpcDecode` returns an `XmlRpcMessage` with `kind` equal to `call`, `response` or `fault`. Calls have a method and zero or more values. A response has exactly one value. A well-formed fault is a successful decode with `faultCode` and `faultString`. Malformed messages have `ok=false` with a diagnostic. Encode these forms using `xmlRpcCall`, `xmlRpcResponse`, `xmlRpcFault` or `xmlRpcEncode`.

| Constructor | XML value |
|---|---|
| `xmlRpcInt(n)` | Signed 32-bit `int`. The decoder also accepts `i4`. |
| `xmlRpcBool(b)` | `boolean` with lexical `0` or `1`. |
| `xmlRpcDouble(x)` | Finite binary64, serialized in fixed notation without an exponent. |
| `xmlRpcString(s)` | Escaped string. Untyped `value` content also decodes as a string. |
| `xmlRpcBytes(s)` | Standard padded Base64 with canonical trailing bits. Whitespace is ignored during decoding. |
| `xmlRpcDate(s)` | A valid Gregorian date and time in `YYYYMMDDTHH:MM:SS` form, years 1 through 9999, without a zone suffix. |
| `xmlRpcArray(items)` | Ordered array of values. |
| `xmlRpcStruct(names,items)` | Members with unique string names in source order. |

Use `xmlRpcEncodeValue` and `xmlRpcDecodeValue` for a standalone `value`. A successful value contains a postorder node arena and a root ID. `xmlRpcRoot` and `xmlRpcNodeAt` retrieve nodes. `xmlRpcMember` and `xmlRpcChild` retrieve local child IDs. Scalar fields are `word` for integers and booleans, `value` for binary64 and `text` for strings, dates and raw binary bytes.

Messages are limited to 16 MiB, 4,096 value nodes, 32 value levels, 256 entries per container or parameter list, 1,024 bytes per method or member name and 8 MiB per string or binary value. XML syntax bounds also apply. Namespaces, attributes, extension value types such as `nil` and `i8`, duplicate struct keys and mixed typed and untyped contents are rejected.

## Verification

```sh
bin/enochc verify std/platform/xml.en
bin/enochc verify std/platform/xmlrpc.en
bin/enochc build tests/platform-xml.en --keep-all -o build/xml-test
build/xml-test
bin/enochc build tests/platform-xmlrpc.en --keep-all -o build/xmlrpc-test
build/xmlrpc-test
```

The XML closure verified 119 functions, 1,367 obligations, 66 consistency checks and 8 closed tests. The XML-RPC closure verified 412 functions, 5,186 obligations, 288 consistency checks and 27 closed tests. The [streaming regression](../tests/platform-xml.en) checks every fragment width of a 354-byte namespaced document, mixed-content round trips, malformed input and size boundaries. The [RPC regression](../tests/platform-xmlrpc.en) checks nested values of all eight types, calls, responses, faults, 20 rejection cases and the nesting limit.

The contracts check properties including source progress, index bounds, scope transitions, failure shapes and resource bounds. The regressions exercise interoperability fixtures and round trips. No proof of full correspondence with the W3C or XML-RPC specifications is claimed.
