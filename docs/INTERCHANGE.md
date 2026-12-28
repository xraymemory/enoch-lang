# Property lists and binary records

Choose [property lists](../std/platform/plist.en) for XML or Apple binary data, [record streams](../std/platform/recordstream.en) for a shared field schema, or [gob](../std/platform/gob.en) for a supported Go wire type. The implementations are native Enoch. All inputs and outputs are byte strings or typed values. No serializer runs code named by the data.

## Property lists

```enoch
Ђ "std/platform/plist"

►() §●==0||●==1{
 keys←ΨΨ║(ß)"name""count"
 values←ΨΨ║(Plist)plistString("雪")plistInt(42)
 doc←plistDict(keys,values)
 wire←plistDumps(doc,■)
 △¬wire.ok{→ 1}
 parsed←plistLoads(wire.data)
 △¬plistEqual(doc,parsed){→ 1}
 id←plistField(parsed,plistRoot(parsed),"count")
 ★plistNode(parsed,id).word
}
```

The example encodes a dictionary and prints 42 after decoding. `plistLoads` detects the binary signature. `plistDumps(p,true)` writes binary and `plistDumps(p,false)` writes XML. A failed value has `.ok=false` and an error description. A writer returns an `Outcome`. Import [plistxml](../std/platform/plistxml.en) for `plistReadXML` and `plistWriteXML` alone or [plistbinary](../std/platform/plistbinary.en) for `plistReadBinary` and `plistWriteBinary`.

The value model covers a subset of the types used by [Python's plistlib](https://docs.python.org/3/library/plistlib.html) and [Apple property lists](https://developer.apple.com/library/archive/documentation/CoreFoundation/Conceptual/CFPropertyLists/CFPropertyLists.html).

| Constructor | Representation |
|---|---|
| `plistBool(b)`, `plistInt(i)` | Boolean or signed 64-bit integer in the node's `.word` |
| `plistUInt(bits)` | Unsigned 64-bit bit pattern carried in an Enoch integer. Values through 2⁶³−1 use ordinary integer nodes. Higher values use `uint` nodes. |
| `plistReal(f64)` | Finite binary64 in `.realValue`, preserving signed zero |
| `plistString(text)`, `plistData(bytes)` | Valid UTF-8 or arbitrary bytes in `.text` |
| `plistDate(micros)` | UTC instant in Unix microseconds, within civil years 1…9999 |
| `plistArray(items)`, `plistDict(keys,items)` | Ordered children and distinct UTF-8 dictionary keys |
| `plistUID(bits)`, `plistNull()` | Binary-only UID bit pattern or null. No keyed objects are instantiated. |

`plistRoot`, `plistField` and `plistAt` return node indices or −1. `plistNode` returns an empty-kind sentinel for an invalid index. The [tree validator](../std/platform/plistbase.en) checks the contiguous postorder representation, exact container ownership, scalar domains, key uniqueness, depth and aggregate weight. `plistEqual` compares canonical trees, including dictionary order and signed zeros. Both writers validate user-built values, reparse their output and check equality before reporting success.

The XML path accepts one object inside a version 1.0 plist. It recognizes the standard Apple public declaration by its exact bytes and removes it before calling the [XML parser](XML.md). There is no DTD interpretation, entity loading or network lookup. Unknown declarations, namespaces, extra element attributes, mixed container content, duplicate keys and nested elements inside scalar values fail. XML dates are canonical UTC text with whole seconds. The writer rejects fractional dates, UID, null and characters outside the XML character domain.

The [binary reader](../std/platform/plistbinread.en) accepts `bplist00` and checks the object-table boundaries, references, offsets and trailer. It handles forward, backward and shared references, expanding shared values into the tree. Cycles, unreachable objects and duplicate keys fail. Object offsets must be strictly increasing and contiguous from byte 8. Offset and reference widths are 1, 2, 4 or 8 bytes. Supported objects include ASCII and UTF-16BE strings, finite 32- or 64-bit real values, integers through the unsigned 64-bit range, dates, data, arrays, dictionaries, UIDs and null. Sets, fill objects and class graphs are outside the profile. Dates use binary64 seconds relative to 2001-01-01 UTC. The reader rounds to microseconds, and the writer rejects a date if decoding would lose a microsecond.

| Property-list resource | Limit |
|---|---|
| Input, output or aggregate decoded strings and bytes | 4 MiB each |
| One string or byte value | 1 MiB |
| Dictionary key | 4,096 UTF-8 bytes |
| Tree | 4,096 values, 1,024 children per container, depth 32 |
| Binary table | 8,192 objects and 8,192 references |
| XML intermediate output | 32 MiB cumulative fragments |

## Binary fields and streams

```enoch
Ђ "std/platform/recordstream"

►() §●==0||●==1{
 fields←ΨΨ║(WireField)wireVar("id",□)wireText("label",80)
 values←ΨΨ║(WireValue)wireU(300)wireS("ready")
 packet←wireFrame(fields,values)
 △¬packet.ok{→ 1}
 batch←wireUnpackStream(fields,packet.data)
 △¬batch.ok||λbatch.rows!=1{→ 1}
 ★wireByName(fields,batch.rows[0],"label").data
}
```

The schema is explicit and ordered. Names identify fields for the application. They are not embedded in the byte stream. Supply the same schema to both peers.

| Field | Value | Encoding |
|---|---|---|
| `wireVar(name,signed)` | `wireI(x)` or `wireU(bits)` | Signed ZigZag or unsigned canonical base-128 varint |
| `wireIntField(name,width,little,signed)` | `wireI(x)` or `wireU(bits)` | 1, 2, 4 or 8 bytes, chosen endianness, checked range. Width zero with little=false denotes a varint. |
| `wireDouble(name,little)` | `wireF(x)` | Finite IEEE binary64 in the specified byte order |
| `wireBoolean(name)` | `wireB(value)` | Exactly one byte, 0 or 1 |
| `wireText(name,limit)`, `wireBlob(name,limit)` | `wireS(text)`, `wireBytes(bytes)` | UTF-8 or arbitrary bytes preceded by an unsigned varint length |
| `wireFixed(name,width)` | `wireBytes(bytes)` | Exactly the declared positive number of bytes, without padding or truncation |

The [varint reader](../std/platform/varint.en) uses the [word kernel](../std/py/textbinary.en) and the [Go encoding/binary](https://pkg.go.dev/encoding/binary) integer conventions. `varintRead(data,offset,signed)` distinguishes a successful word, an incomplete prefix with `.need=true`, and invalid or overlong data. A tenth continuation byte is an overflow. `varintFeed(pending,chunk,signed)` consumes at most one word and reports the bytes used from the current chunk. Retain the remainder for the next word. `varintsPack` and `varintsUnpack` handle up to 65,536 consecutive words.

* `wirePack` checks the schema and values, assembles the row, then decodes it and compares all typed values. `wireRead` starts at a supplied offset and reports `.used`. `wireUnpack` requires exactly one row, with no trailing bytes. `wireByName` uses a decoded row and its schema.
* `wireStructSchema(format,names)` derives compatible fixed integer, character, boolean and byte fields using [the existing struct parser](../std/py/textstruct.en). Choose an explicit `<`, `>`, `!` or `=` prefix. Native alignment, padding and Pascal strings are excluded. For those, use the original struct interface.
* `wireFrame` prefixes a row with its unsigned varint byte count. `wirePackStream` and `wireUnpackStream` handle complete batches. `wireFeed(fields,pending,chunk,final)` emits complete rows and retains the last partial frame, including its length prefix. A final partial frame and a malformed field within a complete frame are errors. A failed call releases no partial rows.

Schemas have 1–128 unique UTF-8 field names, each 1–64 bytes without ASCII controls. A raw row admits 1 MiB. A stream call admits 4 MiB, 4,096 rows and 65,536 fields in total.

## Go gob profile

[std/platform/gob](../std/platform/gob.en) implements a separate subset of the [Go gob wire format](https://pkg.go.dev/encoding/gob). Gob unsigned integers use a leading byte count for large magnitudes. Floats use reversed binary64 words. These encodings differ from the varint stream above.

`gobScalar(wireI(3))` represents a standalone signed value. `gobEncode` and `gobDecode` write and read one value. `gobWrite` and `gobRead` handle a stream, registering each declared type once. A `GobValue` has a `.typ` and a vector of `.items`. Build one with `gobValue(type,items)`. The built-in scalar codes are 1 for boolean, 2 for signed integer, 3 for unsigned integer, 4 for finite float, 5 for bytes and 6 for UTF-8 string.

* `gobStruct(id,name,fieldNames,codes)` describes a flat struct. Fields are in declaration order with distinct exported ASCII names. Omitted zero fields receive typed zero values on input.
* `gobArray(id,name,element,count)` and `gobSlice(id,name,element)` contain scalar values. `gobMap(id,name,key,element)` stores alternating keys and values. Byte slices cannot be keys. Duplicate keys fail.
* User IDs are 64…2,147,483,647. The writer emits the appropriate descriptor before first use. The decoder requires the defining message to be immediately followed by a matching value. It rejects malformed lengths, conflicting IDs, unsupported descriptors and extra payload bytes.

Nested user types, interfaces, complex values, custom encoder methods, pointers, nonfinite floats and arbitrary non-UTF-8 Go strings are outside this profile. Limits are 128 user types, 128 fields per struct, 1,024 array elements or map pairs, 1 MiB per message, 4 MiB per stream, 4,096 values and 65,536 scalar entries. The [published Point wire example](https://go.dev/src/encoding/gob/doc.go) is checked byte for byte.

## Checks

```sh
bin/enochc run tests/platform-plist.en
bin/enochc run tests/platform-recordwire.en
bin/enochc run tests/platform-gob.en
```

[Property-list tests](../tests/platform-plist.en) cover both encodings, large integers, subnormal values, dates, non-BMP text, wide object tables and malformed graphs. [Stream tests](../tests/platform-recordwire.en) cover signed endpoints, byte splits, incomplete and noncanonical varints, and mixed framed rows. [Gob tests](../tests/platform-gob.en) check every truncated prefix of the Point message, repeated struct instances and all six scalar types. The contracts cover termination, result structure, field and length bounds and selected local encoding equations. The executable fixtures complement those contracts. They do not establish conformance to every external encoder or a global proof of all wire-format round trips.
