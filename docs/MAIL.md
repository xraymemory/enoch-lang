# Mail messages, MIME and protocol framing

`std/platform/mail` builds and inspects message bytes. `std/platform/mime` handles MIME entities and nested parts. `std/platform/mailsession` parses and advances metadata-only protocol sessions in memory. The optional `std/platform/mailtransport` probe can contact a controlled IPv4 loopback peer. No module in this suite submits messages, logs in, uploads attachments or accesses a mailbox.

## Build an offline message

```enoch
Ђ "std/platform/mail"

►() §●==0||●==1{
 stamp←mailParseDate("Mon, 01 Jan 2024 12:30:00 +0000")
 plain←mimeText("Summary for 東京",□)
 file←mimeAttachment("結果.bin","application/octet-stream","\x00\xff")
 parts←ΨΨ║(MailMessage)plain file
 body←mimeMultipart("mixed","enoch-boundary-1",parts)
 msg←mailBuild("Writer <writer@example.test>","reader@example.test","Report ☕",stamp,body)
 wire←mailRender(msg)
 △¬wire.ok{★wire.error;→ 1}
 decoded←mimeRead(wire.data)
 △¬decoded.ok||λdecoded.nodes!=3{→ 1}
 ★mimeDecodedText(decoded.nodes[1]).data
 ★mimeFilename(decoded.nodes[2])
}
```

This prints `Summary for 東京` and `結果.bin`. No network or filesystem operation is needed. The shorter `mailCompose(from,to,subject,stamp,text)` creates a single plain-text message. `mailBuild` accepts only content headers on the supplied entity, then adds Date, From, To, Subject and MIME-Version in a fixed order. The caller supplies the timestamp and any multipart boundary.

### Message API

| Operation | Behavior |
|---|---|
| `mailParse(raw)` | Parse an explicit header/body separator, preserve ordered duplicate extension fields and expose the remaining body as opaque bytes. |
| `mailHeader(msg,key,fallback)`, `mailHeaders(msg,key)` | Case-insensitive first-value or all-values lookup. |
| `mailMake(fields,body)`, `mailRender(msg)` | Validate an ordered `[]TextHeader` and serialize with CRLF line endings and header folding. |
| `mailParseAddress(text)`, `mailAddressList(text)` | Parse a mailbox or comma-separated list. Quoted display names and quoted local parts may contain commas. |
| `mailFormatAddress(name,address)` | Validate the address and quote or encode its display name. |
| `mailParseDate(text)`, `mailFormatDate(date)` | Parse or emit a modern Internet message date. Numeric offsets are minutes east of UTC. `-0000` preserves an unknown local timezone. |
| `mailReadEnvelope(raw)` | Require one From mailbox, a nonempty To list and a valid Date. Expose the decoded Subject and the underlying message. |

The [RFC 5322](https://www.rfc-editor.org/rfc/rfc5322) profile accepts CRLF or LF headers with a consistent convention. A continuation unfolds to one space. Empty bodies are valid. Names, controls, invalid UTF-8 and duplicate singleton fields such as Subject, Date or Content-Type are checked before use. Ordinary fields preserve their original name spelling. The writer aims for 78 columns and rejects unbreakable physical lines longer than 998 content bytes.

The mailbox profile covers dot-atoms, quoted local parts, ASCII domains, numeric domain literals, quoted phrases and encoded display names. Address groups, comments and obsolete routing syntax are unsupported. Dates use a four-digit year from 1900 through 9999, an English month, optional weekday, hours and minutes with optional seconds, and a numeric zone or UT, UTC or GMT. A supplied weekday must agree with the date. These checks describe syntax and data shape. They do not establish sender identity or reachability.

## MIME

The implementation reuses the Enoch [mail header](../std/py/textmail.en), [encoded-word](../std/py/textmime.en), [quoted-printable](../std/py/textqp.en), [charset](../std/py/textcodec.en) and [Base64](../std/py/base64.en) modules.

- `mimeEncodeHeader(value,useBase64)` creates unfolded UTF-8 B or Q encoded words. Each word is at most 75 ASCII bytes and splits occur between complete code points. `mimeDecodeHeader` suppresses whitespace between valid adjacent words and rejects decoded header control characters. Unrecognized encoded words are retained literally. See [RFC 2047](https://www.rfc-editor.org/rfc/rfc2047).
- `mimeParseMediaType` handles Content-Type and Content-Disposition token syntax, quoted parameters, percent-encoded extended parameters and numbered [RFC 2231](https://www.rfc-editor.org/rfc/rfc2231) continuations. Segment order in the input can vary. Numbering starts at zero and must be contiguous and unambiguous. An extended value takes priority over a plain fallback. Character-set conversion occurs after joining segment bytes. `mimeFormatMediaType` splits long UTF-8 values between complete percent escapes.
- `mimeEncodeBody` and `mimeDecodeBody` handle [RFC 2045](https://www.rfc-editor.org/rfc/rfc2045) transfer forms `7bit`, `8bit`, `binary`, `base64` and `quoted-printable`. Text line endings are normalized to CRLF. Bare carriage returns in text, malformed quoted-printable escapes and invalid Base64 padding fail. Base64 decoding accepts intervening ASCII whitespace. Use binary or Base64 for exact arbitrary bytes.
- `mimePart` builds a typed leaf. `mimeText(text,html)` builds a UTF-8 quoted-printable text/plain or text/html leaf. It does not sanitize HTML. `mimeAttachment(filename,media,bytes)` produces a Base64 attachment. A decoded filename is untrusted metadata, never a filesystem destination.
- `mimeMultipart(subtype,boundary,parts)` rejects invalid delimiters and delimiter collisions. `mimeSplit` recognizes complete delimiter lines, preserves the preamble and epilogue, and removes the framing line end from each body. See [RFC 2046](https://www.rfc-editor.org/rfc/rfc2046).

`mimeRead(raw)` and `mimeReadMessage(msg)` construct an ordered breadth-first arena of `MimeNode` values. The root is index zero. Every child has an earlier parent ID. Use `mimeChildren(doc,id)` for child indices, `mimeFilename(node)` for the disposition filename or media name, and `mimeDecodedText(node)` for charset-aware text. Leaf content is transfer-decoded. Nested multipart and encapsulated `message/rfc822` bodies become children. The default content type is text/plain with US-ASCII, except in multipart/digest where an unspecified child defaults to message/rfc822.

Supported charsets include ASCII, Latin-1 and UTF-8, UTF-16 and UTF-32 variants understood by the native charset module. Unsupported character sets fail typed decoding. There is no automatic decryption, signature validation, attachment execution or file extraction.

## Protocol parsers

Low-level parsers consume a prefix and return `MailReply`. A valid partial prefix has `ok=true` and `done=false`. Negative server statuses can be syntactically complete with `positive=false`. A malformed reply carries an error and exposes no successful prefix. `used` counts consumed bytes. The state machine additionally rejects trailing unsolicited data when one command is outstanding.

| Operation | Scope |
|---|---|
| `smtpReply(raw,ehlo)` | [SMTP](https://www.rfc-editor.org/rfc/rfc5321) three-digit replies. A multiline reply must preserve the code through its final line. In EHLO mode the lines after the peer identification become capabilities. |
| `popReply(raw,multiline)` | [POP3](https://www.rfc-editor.org/rfc/rfc1939) positive or negative status. A positive multiline block ends at a single dot and removes one dot from doubled-dot data lines. |
| `popCapabilities(raw)` | Interpret a multiline [CAPA](https://www.rfc-editor.org/rfc/rfc2449) response as capability tags and parameters. |
| `imapFrame(raw,at)` | Parse tagged, untagged, or continuation framing. Supported data-bearing responses retain counted literal bytes separately from their physical line segments. |
| `imapReply(raw,tag,logout)` | [IMAP](https://www.rfc-editor.org/rfc/rfc9051) greeting mode uses an empty expected tag. Otherwise require the matching tagged completion. Read capability responses and response codes, and require BYE before a successful LOGOUT completion. |

The IMAP parser recognizes literal counts on FETCH, LIST, LSUB, STATUS, NAMESPACE, ID and METADATA responses. It skips exactly the declared bytes, even if a literal contains CRLF, NUL or text resembling the expected tag. It does not implement a complete IMAP command language or mailbox representation.

```enoch
Ђ "std/platform/mailsession"

►() §●==0||●==1{
 ready←mailFeed(mailSession("smtp"),"220 peer.test ready\r\n",□)
 req←mailRequest(ready,"caps")
 △¬req.ok{→ 1}
 partial←mailFeed(req.session,"250-peer.test\r\n250-SIZE 4096\r",□)
 answered←mailFeed(partial,"\n250 PIPELINING\r\n",□)
 △¬answered.ok||¬answered.last.positive{→ 1}
 ★mailCapability(answered.features,"size").data
}
```

This prints `4096`. Start with `mailSession("smtp")`, `mailSession("pop3")` or `mailSession("imap")` and supply a greeting before issuing commands. `mailFeed` accepts fragments and an EOF flag. `mailRequest` returns a new waiting session and a fixed wire string. Only one request can be pending. A framing error, premature EOF or mismatched completion fails the session. A complete negative status leaves the caller able to inspect the result and, when appropriate, issue another allowed command.

The allowed actions are `caps` and `quit` on all three protocols, `noop` on SMTP and IMAP, and `hello` or `reset` on SMTP. SMTP uses the fixed reserved name `enoch.test`. IMAP tags are generated from a local counter. Input data, addresses and peer-supplied strings never become wire commands. No authentication, STARTTLS upgrade, delivery, retrieval or message mutation command is available. An advertised extension only describes the peer's response.

## Bounds and tests

| Quantity | Maximum |
|---|---:|
| Rendered message / message body | 8 MiB |
| Header block / fields / physical lines | 64 KiB / 256 / 1,024 |
| Header field name / line content | 128 / 998 bytes |
| Address list / individual mailbox string | 128 entries / 4,096 bytes |
| Unencoded subject or encoded-word input | 8,192 bytes |
| MIME parameters / continuation segments per name | 64 / 32 |
| MIME boundary / immediate multipart members | 70 bytes / 256 |
| Total MIME parts / levels / repeated body processing | 512 / 16 / 32 MiB |
| Total decoded MIME leaf bytes | 8 MiB |
| Quoted-printable encoder input | 1 MiB after newline normalization |
| Protocol reply / line count / capability count | 1 MiB / 256 / 256 |
| SMTP and POP3 physical lines / IMAP physical lines | 512 / 8,192 bytes including CRLF |
| IMAP literals per frame / per reply | 16 / 64 |
| Commands per session / fragments per socket reply | 4,096 / 512 |

`mailLoopbackProbe(protocol,port,timeoutMs)` is the only connection-opening mail helper. It uses the process's single outbound [TCP stream](../std/platform/stream.en) on `127.0.0.1`, a shared 1–60,000 ms deadline, fixed capability checks and shutdown. Use a controlled peer on a known test port, with no other active stream in that process. This is plaintext protocol evidence. It provides no remote trust, confidentiality or delivery service.

```sh
bin/enochc verify std/platform/mail.en
bin/enochc verify std/platform/mailtransport.en
sh tests/platform-mail.sh ./bin/enochc ./build
```

The [launcher](../tests/platform-mail.sh) runs strict closed protocol coverage, builds both native programs with `--keep-all` and creates a private fixture directory. Only the Enoch [loopback peer](../tests/platform-mail-peer.en) and client exchange bytes on a kernel-assigned loopback port. The [offline fixture](../tests/platform-mail.en) checks nested alternatives, all 256 octets, UTF-8 names, continued parameters, malformed messages and every prefix of an IMAP response containing two literals. The [protocol coverage suite](../tests/platform-mail-protocols.en) reached 42 of 42 functions and 556 of 556 branches, including failure shapes and exhausted limits. For prebuilt cross-target binaries use `sh tests/platform-mail.sh --prebuilt DIRECTORY RUNNER`.

The contracts bound parser progress, output sizes, command selection and session transitions. Closed coverage concerns the pure protocol state, and the native tests exercise actual stream behavior. Neither is a proof that an arbitrary network peer will follow the protocol.
