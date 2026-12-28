# Native compression and archives

`Ђ "std/platform/compress"` imports byte-string codecs. `Ђ "std/platform/archive"` imports the archive readers and writers, including the gzip and DEFLATE code they use. Each library is pure Enoch. An application supplies bytes and chooses how to handle the result. No codec starts a process, loads a system library or opens a file.

`Outcome{ok b,data s,error s}` carries a byte string on success. Check `ok` before using `data` since a successful stream may be empty. Failures contain an empty payload and an error description. Outputs are limited to 33,554,432 bytes. A smaller `limit` between zero and that ceiling, inclusive, bounds the total decoded size. Codec scratch space, headers and input storage are separate from the output limit. These are whole-buffer interfaces.

```en
use "std/platform/compress"

test transfer{
 original="hello\x00hello"
 member=gzipPack(original)
 assert member.ok
 decoded=gzipUnpackLimit(member.data,len(original))
 assert decoded.ok&&decoded.data==original
 assert !gzipUnpackLimit(member.data,len(original)-1).ok
}
```

## Codec interfaces

The `compressPack(format,data)`, `compressUnpack(format,data)` and `compressUnpackLimit(format,data,limit)` entry points accept the exact strings below. Each decoder in the table also has an `UnpackLimit(data,limit)` form. Unknown formats return errors.

| Format | Encoder | Decoder | Profile |
| --- | --- | --- | --- |
| `deflate` | `deflatePack(data)` | `deflateUnpack(data)` | [RFC 1951](https://www.rfc-editor.org/rfc/rfc1951.html) raw streams. Deterministic LZ77 with fixed Huffman codes and stored-block fallback. Reads stored, fixed and dynamic blocks. |
| `gzip` | `gzipPack(data)` | `gzipUnpack(data)` | [RFC 1952](https://www.rfc-editor.org/rfc/rfc1952.html) with zero time on output. Reads optional extra fields, name, comment and header CRC. Verifies each member's data CRC and size. |
| `zlib` | `zlibPack(data)` | `zlibUnpack(data)` | [RFC 1950](https://www.rfc-editor.org/rfc/rfc1950.html) with header and Adler-32 checks. `zlibUnpackDict(data,dictionary)` also accepts a preset dictionary after checking its identifier. |
| `lzw` | `lzwPack(data)` | `lzwUnpack(data)` | [GIF-style LZW](https://www.w3.org/Graphics/GIF/spec-gif89a.txt) with 8-bit literals, 9–12 bit codes and least significant bit first. Raw codes only. GIF image metadata and sub-block framing belong to the caller. |
| `bzip2` | `bzip2Pack(data)` | `bzip2Unpack(data)` | [BZip2](https://sourceware.org/bzip2/manual/manual.html) BZh1 through BZh9 with block and combined CRC checks. The decoder rejects obsolete randomized blocks. |

Gzip and BZip2 accept concatenated members with a shared output limit. Raw DEFLATE, LZW and zlib each take a single stream and reject trailing bytes. The DEFLATE decoder checks the dynamic alphabets and repeat lengths, maintains up to 32 KiB of history across blocks and supports overlapping copies. Its encoder works in 8 KiB blocks and uses a small deterministic match table. Compression ratio and compressed bytes can differ from other encoders. CRC-32 and Adler-32 come from `std/platform/digest32`.

For a GIF palette with a smaller literal alphabet, use `lzwPackWidth(data,width)` and `lzwUnpackWidthLimit(data,width,limit)` with the file's LZW minimum code size, from 2 through 8. `lzwUnpackWidth(data,width)` uses the standard output ceiling. The encoder rejects palette indices outside the chosen alphabet. Decoders require an end code and reject extra complete bytes after that code. The native tests exercise every literal width on a 16,385-byte input spanning several independent dictionary resets.

### BZip2 writing

`bzip2Pack(data)` emits a single BZh1 member with an 8 KiB source block by default. `bzip2PackBlocks(data,blockBytes)` accepts 1,024 through 32,768 bytes. A run of four equal bytes can grow by one byte, so the largest transformed block still fits the format's level-one limit. The [block-size measurements](../bench/compression/README.md) show the tradeoff between file size and memory.

[The encoder](../std/platform/compressbzpack.en) run-encodes the source, sorts cyclic prefixes with [stable rank refinement](../std/platform/compressbwt.en), applies move-to-front and zero-run coding, then emits a complete [canonical Huffman tree](../std/platform/compressbzcodes.en). Both selector slots use the same adaptive tree. A two-level complete tree is used if a code would be longer than 20 bits. Non-byte-aligned block boundaries preserve the pending bits. The [reference writer](https://github.com/libarchive/bzip2/blob/master/compress.c) and [Go reader](https://go.dev/src/compress/bzip2/bzip2.go) describe the wire structures.

Before reporting success the encoder reads the member back with the separate block decoder, checks each CRC, and compares each decoded slice against the original bytes. It also checks the final combined CRC, padding and exact stream extent. Only one decoded block is needed for this comparison. A failure returns no partial archive.

```sh
bin/enoch run tests/bzip2.en
make test-bzip2-interop
```

The optional second command uses an installed `bzip2` utility to check both directions. The [test driver](../tests/bzip2.en) covers every byte, runs of 255 and 256 bytes, periodic inputs, multiple blocks, truncated tails, corrupted checksums and restrictive decode limits. The production codec is entirely in Enoch.

## Archive interfaces

The ZIP and TAR operations below return byte data in memory. They preserve input order and duplicate names. A single-member lookup returns the first matching entry. Names may include relative components or absolute paths. They are data throughout the library. A caller writing files must choose and validate destinations independently.

```en
use "std/platform/archive"

test package{
 names=push(push(vec(s),"readme"),"data.bin")
 bodies=push(push(vec(s),"hello"),"\x00\xff")
 zip=zipPack(names,bodies)
 assert zip.ok
 namesRead=zipList(zip.data)
 assert namesRead.ok&&len(namesRead.names)==2
 item=zipRead(zip.data,"data.bin")
 assert item.ok&&item.data==bodies[1]
}
```

| Operation | ZIP | TAR | Result |
| --- | --- | --- | --- |
| Pack parallel vectors | `zipPack(names,contents)` | `tarPack(names,contents)` | `Outcome` |
| Pack `[]ArchiveEntry` | `zipPackEntries(entries)` | `tarPackEntries(entries)` | `Outcome` |
| List original byte names | `zipList(data)` | `tarList(data)` | `ArchiveList{ok b,names []s,error s}` |
| List compact JSON | `zipNames(data)` | `tarNames(data)` | `Outcome` |
| Read first named member | `zipRead(data,name)` | `tarRead(data,name)` | `Outcome` |
| Read all members | `zipUnpack(data)` | `tarUnpack(data)` | `ArchiveEntries{ok b,entries []ArchiveEntry,error s}` |
| Bound combined payload size | `zipUnpackLimit(data,limit)` | `tarUnpackLimit(data,limit)` | `ArchiveEntries` |

`ArchiveEntry{name s,data s}` carries content only. Timestamps, owner, modes, comments and link metadata are not preserved. `tarGzipPack(names,contents)` and `tarGzipUnpack(data)` apply gzip to an entire TAR. Both the intermediate TAR and compressed result must fit the byte ceiling.

The maximum is 65,534 members, each with a nonempty name of up to 65,535 bytes and no NUL. A name ending in `/` denotes a directory to the writers and requires an empty payload. Prefer the typed list interface when names may contain invalid UTF-8. The JSON interface replaces invalid sequences for display.

* The [ZIP format](https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT) profile supports a single disk, stored and DEFLATE files, directory comments, UTF-8 flags and data descriptors with or without signature. `zipIndex` checks the central directory against local headers and member extents. Listing does not decompress files. Reading checks decompressed size and CRC. The writer selects DEFLATE only when it shrinks the input. ZIP64, encryption and other compression methods are outside this profile.
* The [TAR format](https://man7.org/linux/man-pages/man1/pax.1p.html) writer uses USTAR headers and emits local PAX path records for longer names. The reader checks header checksums and octal sizes, accepts ordinary legacy headers, GNU long names and local PAX paths, and requires two zero records followed only by zero padding. It returns directory and link entries as empty data and never follows links. Sparse files, devices, global path or size changes and conflicting sizes are rejected. TAR itself provides no checksum for file contents.

## Verification and reproducible checks

The Enoch verifier checks the stated contracts, including cursor and index bounds, loop progress, output limits, exact match bytes in `dzMatch`, packing laws in `dzPairEncode` and member order in `archiveEntries`. Closed tests include independent dynamic-Huffman and BZip2 samples, a zlib backreference into a preset dictionary, malformed inputs, optional gzip fields, CRC errors, signed and unsigned ZIP descriptors, and PAX names. These checks do not establish a universal round-trip theorem or prove conformance to every external reader.

From the repository root, use an existing build of `bin/enochc`. The two no-argument programs run larger native checks after verification. They exercise LZW width and reset transitions, DEFLATE block sizes, 65,537 empty blocks followed by 8,193 one-byte blocks and a cross-block match, output caps and TAR-in-gzip integrity.

```sh
set -e
d=$(mktemp -d)
bin/enochc verify std/platform/compress.en
bin/enochc verify std/platform/archive.en
bin/enochc build tests/compression.en -o "$d/compression"
bin/enochc build tests/archives.en -o "$d/archives"
"$d/compression"
"$d/archives"
```

Optional interoperability checks use installed command-line tools as independent readers and writers. The drivers write only the supplied output path. The final `list` argument can be any placeholder.

```sh
cat bootstrap/*.en > "$d/payload"
for fmt in deflate gzip zlib lzw
do
  "$d/compression" pack "$fmt" "$d/payload" "$d/our.$fmt"
  "$d/compression" unpack "$fmt" "$d/our.$fmt" "$d/check"
  cmp "$d/payload" "$d/check"
done
gzip -dc "$d/our.gzip" > "$d/check"
cmp "$d/payload" "$d/check"
gzip -n -9 -c "$d/payload" > "$d/input.gz"
"$d/compression" unpack gzip "$d/input.gz" "$d/check"
cmp "$d/payload" "$d/check"
for level in 1 9
do
  bzip2 -"$level" -c "$d/payload" > "$d/input.bz2"
  "$d/compression" unpack bzip2 "$d/input.bz2" "$d/check"
  cmp "$d/payload" "$d/check"
done

"$d/archives" pack zip "$d/payload" "$d/our.zip" payload
unzip -p "$d/our.zip" payload > "$d/check"
cmp "$d/payload" "$d/check"
"$d/archives" pack tar "$d/payload" "$d/our.tar" payload
tar -xOf "$d/our.tar" payload > "$d/check"
cmp "$d/payload" "$d/check"
(cd "$d" && zip -q input.zip payload && COPYFILE_DISABLE=1 tar -czf input.tgz payload)
for fmt in zip tgz
do
  "$d/archives" read "$fmt" "$d/input.$fmt" "$d/check" payload
  cmp "$d/payload" "$d/check"
  "$d/archives" list "$fmt" "$d/input.$fmt" "$d/list" unused
  cat "$d/list"
done
```
