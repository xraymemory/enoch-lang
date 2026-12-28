# Buffers, scanning and incremental codecs

Import [std/platform/buffer](../std/platform/buffer.en) for the complete group or the individual modules below. Operations take and return immutable state. Keep the returned state to advance, or retain the original state to retry or start another reader.

```enoch
Ђ "std/platform/buffer"

►() §●==0||●==1{
 reader←textLines("utf-16","strict",80,□)
 left←textFeed(reader,"\xff\xfeA\x00\r\x00\n",□)
 △¬left.ok{→ 1}
 right←textFeed(left.state,"\x00\xea\x96",■)
 △¬right.ok{→ 1}
 ტ line ε right.tokens{★line}
 0
}
```

The UTF-16 line ending is split between the two calls. The output is `A` followed by `雪` on the next line. Feed any tokens produced by earlier batches to the application as well.

## Seekable bytes and block writes

[bufferio](../std/platform/bufferio.en) extends the existing [text reader and builder](../std/py/textio.en). `textReader(bytes)`, `textSeek`, `textRead`, `textReadAt`, `textReadByte`, `textReadRune`, `textUnreadByte` and `textUnreadRune` provide offset-based reads. Seek origins 0, 1 and 2 mean start, current position and end.

* `bufferPeek(reader,n)` returns up to `n` bytes and leaves the cursor unchanged.
* `bufferReadExact(reader,n)` advances by exactly `n` on success. A short read returns a failure with the original cursor.
* `bufferUntil(reader,delimiter,limit,include)` searches for 1–64 delimiter bytes. A successful read consumes the delimiter. The output includes it only when requested. An absent delimiter or excessive output leaves the reader unchanged.
* `bufferWrite(reader,data)` overwrites at the cursor, preserving any remaining suffix. A nonempty write beyond EOF fills the gap with zero bytes. `bufferTruncate(reader,size)` shortens the data while retaining the cursor. A larger size leaves the data unchanged. The write limit is 32 MiB.
* `bufferBlocks(pending,chunk,capacity,flush)` emits full blocks in `.pieces` and a short `.pending` suffix for the next call. A flush emits any final short block. Capacity is 1…1,048,576 bytes. Each input chunk admits at most 1 MiB. More than 65,536 output blocks fails the call. The caller chooses where to send each block.

## Token scanners

[bufferscan](../std/platform/bufferscan.en) provides explicit state for the common [buffered scanner](https://pkg.go.dev/bufio) operations. Initialize it with `scanBegin(mode,delimiter,limit,keep)`. The result of `scanFeed(state,chunk,final)` contains `.tokens`, their absolute byte `.positions`, and `.state` for the next call. `scanFinish(state)` ends the input with an empty final chunk.

| Mode | Behavior |
|---|---|
| `lines` | Split at LF. With `keep=false`, remove LF and a preceding CR. A nonempty final fragment is emitted, including a final CR only if keeping terminators. |
| `split` | Split at a caller-supplied delimiter of 1–64 bytes. Consecutive delimiters preserve empty fields. A final separator does not create an extra token. |
| `words` | Strict UTF-8 split on Unicode white space, skipping empty runs |
| `runes` | One complete UTF-8 scalar per token |
| `bytes` | One byte per token, including zero |

Use an empty delimiter except for `split`. The keep option applies to lines and delimiters. The token length limit is 1…1,048,576 bytes. A scanner can retain up to 64 additional bytes while waiting for a complete separator or scalar. Each feed accepts up to 1 MiB and emits at most 65,536 tokens. A failure emits no partial token list for that call.

## Text conversion

The [incremental codec](../std/platform/codecstream.en) reuses [the existing Unicode codecs](../std/py/textcodec.en). It supports ASCII, Latin-1, UTF-8, UTF-8 with signature, automatic UTF-16 and UTF-32, explicit little- and big-endian UTF-16 and UTF-32, [Windows-1252](https://www.unicode.org/Public/MAPPINGS/VENDORS/MICSFT/WINDOWS/CP1252.TXT) and [ISO-8859-15](https://www.unicode.org/Public/MAPPINGS/ISO8859/8859-15.TXT). See [the Unicode data notice](../std/platform/unicode-license.txt).

`codecBegin(source,target,errors)` returns state for conversion between two encodings. `codecDecoder` selects UTF-8 output, and `codecEncoder` takes UTF-8 input. Each `codecFeed(state,chunk,final)` returns `.ok`, `.data`, `.at`, `.error` and the next `.state`. When a source sequence fails, `.at` identifies its absolute input byte offset. Either set `final=true` on the last chunk or call `codecFinish` once. The convenience `transcode(data,source,target,errors)` returns an `Outcome` for a single complete input.

Automatic UTF-16 and UTF-32 honor a leading byte-order mark and default to little endian when absent. Explicit byte orders preserve a leading U+FEFF as data. Automatic encoders emit the corresponding little-endian mark once. UTF-8 signature mode similarly handles its three-byte mark. Incomplete UTF-8 sequences, UTF-16 surrogate pairs and UTF-32 words can span calls. No more than three undecoded bytes are retained.

The [error policies](https://docs.python.org/3/library/codecs.html#error-handlers) are `strict`, `ignore`, `replace` and `backslashreplace`. Replacement uses U+FFFD for a malformed source span and a question mark for an unrepresentable output character. Backslash replacement escapes malformed bytes individually and uses Unicode escapes for complete characters the destination cannot encode. Undefined Windows-1252 bytes are decoding errors.

Each codec feed accepts 1 MiB of new bytes and emits at most 16 MiB. Larger inputs are processed in 4 KiB working slices. Stream positions are bounded by 2,147,483,647 bytes. The combined `textFeed` also observes the scanner's 1 MiB decoded-chunk limit. Choose smaller input chunks if a conversion expands substantially. Decoder offsets count input bytes, and token positions count decoded UTF-8 bytes.

## Checks

```sh
bin/enochc run tests/platform-buffer.en
```

The [fixture](../tests/platform-buffer.en) tests all split positions for the twelve codecs, all 512 legacy code-page entries, byte-at-a-time UTF-16 and UTF-32 lines, delimiter boundaries, invalid sequences, seek edits and 1 MiB block writes. Contracts cover byte and cursor bounds, progress, terminal state, lookahead and selected content relationships. The fixtures exercise the byte mappings and cross-chunk behavior for concrete data.
