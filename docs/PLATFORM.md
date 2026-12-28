# Platform library

Enoch programs can use three kinds of external effect. File, clock, process and network primitives have native implementations in the compiler. An application can invoke a separate executable through a process boundary. Optional OpenSSL adapters use that boundary for specific protocols. All of these run with the caller's OS permissions.

## Try it

```enoch
Ђ "std/platform/client"

►() §●==0||●==1 {
 reply←httpGet("http://127.0.0.1:8080/health")
 △¬reply.ok{★reply.error;→ 1}
 ★reply.data
}
```

Start the [web server](../examples/web.en) with `bin/enoch build examples/web.en -o build/web` and `build/web 8080 1`, then run the client from another terminal. The [integration suite](../tests/peers.sh) binds its own ephemeral ports. It needs no public Internet service.

## Native modules

Use a line such as `Ђ "std/platform/fs"`. Each module exports ordinary named functions. A byte-oriented operation normally returns an `Outcome`. On success, `ok` is true and `error` is empty. On failure, `data` is empty and `error` is nonempty. Check the flag before consuming the data.

| Import suffix | Operations and limits |
| --- | --- |
| [fsbase](../std/platform/fsbase.en) | Read, write, exclusive create, append, partial reads at explicit offsets, copy, truncate, chmod, links, readlink, stat, lstat, unlink and rename. `save` atomically replaces a file after a successful write. Exclusive creation refuses an existing name. `syncFile` requests [fsync](https://man7.org/linux/man-pages/man2/fsync.2.html) for a regular file or parent directory and refuses a final symlink. Linux [ARM64](https://github.com/torvalds/linux/blob/master/arch/arm64/include/uapi/asm/fcntl.h) and [x86-64](https://github.com/torvalds/linux/blob/master/include/uapi/asm-generic/fcntl.h) assign different bits to this flag. The single I/O result limit is 32 MiB. |
| [fs](../std/platform/fs.en) | Typed directory names, recursive creation, path normalization and link resolution, glob, walk and temporary names. Directory scanning has a 1 MiB raw buffer limit. Walks retain up to 65,536 names. Prefer the typed names API for filenames containing newlines. |
| [io](../std/platform/io.en) | Read the standard input stream, one line or up to 32 MiB, and write to stderr. The line primitive returns at LF, EOF or 65,536 bytes, preserving a consumed LF. |
| [os](../std/platform/os.en) | Program arguments, process and parent IDs, UID, GID, hostname, available CPU count, environment lookup, paths, variable expansion, executable search and bounded subprocesses. `which` is an explicit request to consider PATH. |
| [process](../std/platform/process.en) | Explicit child exit code, terminating signal, status word and captured diagnostic bytes. |
| [memory](../std/platform/memory.en) | `memoryUsage()` reports process peak RSS, active heap mappings and count, spare bytes and free tail bytes. [Memory accounting](MEMORY.md) distinguishes these quantities. |
| [random](../std/platform/random.en) | Exact bytes from the native random device, bounded rejection sampling and version-4 UUIDs. Errors propagate when the requested entropy is unavailable. |
| [clock](../std/platform/clock.en) | Unix seconds, milliseconds, microseconds and nanosecond units, elapsed time, delays, duration parsing, civil dates and numeric offsets. `unixNanos` multiplies microseconds by 1,000. On Linux elapsed time uses [CLOCK_BOOTTIME](https://man7.org/linux/man-pages/man3/clock_gettime.3.html). On Darwin it uses the difference between the current wall time and [KERN_BOOTTIME](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/sysctl.h). Applications must allow for clock adjustments. |
| [net](../std/platform/net.en) | Canonical IPv4 and IPv6, CIDR membership, endpoint splitting, classification, logical names, TCP, UDP, a bounded resolver and optional TLS. |
| [client](../std/platform/client.en) | HTTP/1.x request encoding, response framing, typed fields, status and body, GET, HEAD, POST, URL resolution and single mailbox parsing. |
| [digest](../std/platform/digest.en), [crypto](../std/platform/crypto.en) | CRC, Adler, FNV, SHA-2, HMAC, Ed25519 and AES-GCM. See [scope and security limitations](CRYPTO.md). |
| [Data and numbers](PLATFORM-DATA.md) | Unicode tables and casing, dynamic regular expressions, quoting, encoding, HTML, arbitrary precision integers and rationals, binary64 parsing, formatting and mathematical functions. |
| [Relational store](DATABASE.md) | Typed tables, prepared statements, transactions, conflict detection and atomic ENDB snapshots. |
| [XML and XML-RPC](XML.md) | Streaming namespaces, element trees, writers, method calls, response values and fault handling. |
| [Compression and archives](COMPRESSION.md) | DEFLATE, gzip, zlib, LZW, BZip2, ZIP and TAR. |

The [clock library](../std/platform/clock.en) retains millisecond timestamps and the date, space-separated and ISO/RFC 3339 layouts in [clockutc.en](../std/platform/clockutc.en). Named zones use local TZif transition data and supported POSIX footer rules. The parser rejects gaps and requires a matching offset for repeated local times. [Time zones and calendars](TIMEZONES.md) adds microsecond civil conversion, explicit fold selection, locale profiles and custom layouts.

## Application-defined bindings

```enoch
args←Ψ║(ß)"argument"
r←ћ("./program",args)
withInput←ћ("./program",args,"input bytes",2000)
outputOnly←ћ("./program",args,"input bytes",2000,□)
```

`host` and `capture` take a path and an argument vector excluding the process name. The two-, four- and five-argument forms require a normal zero exit. The two-argument form captures output with no timeout. The timed forms take binary standard input, a budget of 1 to 600,000 milliseconds and an optional flag controlling whether stderr joins stdout. The default combines both. Passing `false` directs child diagnostics to the null device. Input and captured output are each limited to 32 MiB. The runtime uses private, unlinked scratch files and reaps the direct child. A timeout does not manage a descendant process tree. The argument table and payload have an 8 MiB runtime bound, and the OS can impose a smaller limit.

No implicit shell expansion or PATH lookup takes place. An explicit executable can itself be a shell. Choose its path and arguments accordingly. The child inherits the environment. This interface handles executable providers regardless of their implementation language. There is no in-process C ABI, dynamic library loader or unverified pointer cast in the language.

The [schema library](../std/hostschema.en) describes literal fields, byte bounds, canonical signed integers and booleans. [hostCall](../std/host.en) reconstructs a plan from a trusted application signature and an untrusted request. Its contract constrains the reply shape. The caller must still check application-level meaning. The [byte counter](../examples/bindings/caller.en) verifies the reported count against its actual input.

```sh
bin/enoch build examples/bindings/provider.en -o build/binding-provider
bin/enoch run examples/bindings/caller.en build/binding-provider Enoch
```

### Retaining diagnostics from a child

Use `std/platform/process` when failure output matters. The arguments to `runReported` include the explicit executable path at index zero. The function takes input bytes, a timeout in milliseconds and a flag for merging stderr.

```enoch
Ђ "std/platform/process"

►() §●==0||●==1{
 command←ΨΨΨ║(ß)"bin/enochc""verify"გ1
 r←runReported(command,"",30000,■)
 △¬r.completed{★r.error;→ 1}
 ★r.output
 △¬r.ok{★r.error;→ 1}
 0
}
```

| State | `completed` | `ok` | Other fields |
| --- | --- | --- | --- |
| Normal exit zero | true | true | `exited` true, `code` 0, captured `output` |
| Normal nonzero exit | true | false | `exited` true, `code` 1…255, captured `output` and diagnostic `error` |
| Signal termination | true | false | `exited` false, `code` −1, positive `signal`, captured `output` |
| Deadline, setup, read or decoding failure | false | false | `code` and `status` −1, empty `output` and diagnostic `error` |

A failure to execute the child image may surface as exit code 127. The report cannot distinguish that failure from a program deliberately returning 127. The argument limits, stdin limit and direct-child timeout behavior are the same as for other timed calls.

The six-argument form `capture(path,args,input,ms,merge,report)` and the corresponding `host` form return an ordinary `Outcome`. With `report=false` they require a zero exit. With `report=true` the low-level operation reports whether it captured a terminal wait record and the associated bytes. Successful data begins with the four-byte little-endian native wait status. The output bound is therefore 33,554,428 bytes. The [typed reader](../std/platform/process.en) rejects short replies and nonterminal statuses, and distinguishes a zero exit from a diagnostic-bearing nonzero exit. See the [Linux wait interface](https://man7.org/linux/man-pages/man2/wait.2.html), [glibc wait word](https://github.com/bminor/glibc/blob/master/bits/waitstatus.h) and [Darwin wait word](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/wait.h).

[Process tests](../tests/platform-process-report.en) exercise binary input, NULs, nonzero and empty replies, merged and suppressed error output, timeout, reuse and both legacy status policies. The [guest controller](../tests/guest.en) prints a failed compiler's diagnostics before reporting failure. A captured message from an external program can never satisfy an Enoch proof obligation.

## Networking

`exchange(ip,port,data,ms)` opens an IPv4 TCP connection, writes the payload, shuts down the write half and reads through peer EOF. The extended form `exchange(address,port,data,ms,datagramLimit,ipv6)` uses a 16-byte network-order address when `ipv6` is true. A zero datagram limit selects TCP. A positive one up to 65,507 selects one connected UDP request and one reply, with an extra byte to detect truncation. TCP payloads and replies have a 1 MiB limit. A single exchange timeout ranges from 1 to 60,000 milliseconds. Zone-qualified addresses require an interface selector and are unavailable for outbound IPv6 connections. See [the kernel transport](../bootstrap/sysmesh.en) and [IPv6 addressing](https://www.rfc-editor.org/rfc/rfc3493.html).

One process can own a listener through `meshSocket` and one active TCP connection. Operations 1–4 bind TCP, accept a request through EOF, respond and close the accepted client, and release the endpoint. Operation 5 reads an HTTP header through the delimiter or an 8 KiB cap for live routes. Operations 6–8 bind IPv4 UDP, receive a packet and send to an address. A bound port is returned as one eight-byte little-endian integer. UDP receive prefixes the payload with a two-byte port and four-byte IPv4 address in network order. [Typed wrappers](../std/platform/netwire.en) decode this prefix. These operations are separate from the multiworker `serve` implementation.

[Persistent TCP](../std/platform/stream.en) uses operations 9–13. The process can dial a canonical IPv4 address, send multiple commands, read part of the next reply, retire the connection independently of its listener or accept a connection before the peer sends any bytes. `streamRead(limit,ms)` returns up to the lesser of `limit` and 65,536 bytes. A successful empty result signals EOF. `streamReadExact(n,ms)` shares one deadline across reads, leaves following bytes queued and returns an error on early EOF. A single write or exact read is limited to 32 MiB. Invalid public arguments are rejected before I/O. A stream I/O failure or timeout in the runtime closes that connection. The listener survives. A failed write may already have sent a prefix. Applications must decide whether replay is safe.

```enoch
Ђ "std/platform/stream"
►() §●==0||●==1{
 △¬streamConnect("127.0.0.1",7000,500).ok{→ 1}
 greeting←streamReadExact(5,500)
 closed←streamClose()
 greeting.ok&&closed.ok&&greeting.data=="HELLO"?0:1
}
```

[Two native peers](../tests/platform-stream.en) test a server that speaks first, multiple writes, partial messages, binary bytes, timeouts and recovery. The API exposes a single active stream in each process. The transport is unencrypted.

[Name resolution](../std/platform/resolver.en) tries numeric literals, the system hosts file, a localhost fallback and up to three numeric nameservers from the resolver configuration. It supports A, AAAA, CNAME chains and PTR, with exact question and transaction checks. A truncated reply triggers a length-prefixed TCP query. Limits include 512-byte UDP DNS messages, 256 answer records and 16 alias hops. Search domains, DNSSEC validation and platform-specific discovery are outside this profile. See [DNS message format](https://www.rfc-editor.org/rfc/rfc1035.html), [IPv6 records](https://www.rfc-editor.org/rfc/rfc3596.html) and [DNS response matching](https://www.rfc-editor.org/rfc/rfc5452.html).

Use `httpDo` to inspect non-2xx responses and ordered header fields. `httpRequest` takes alternating header names and values. The encoder supplies Host, Connection, Accept-Encoding and body length and rejects conflicting user fields. The [response reader](../std/platform/httpwire.en) rejects ambiguous lengths, unsupported transfer codings and partial messages. It handles bounded informational replies, chunked payloads, bodyless responses and close-delimited replies. The convenience HEAD result is a normalized status and header block. A request uses one connection with `Connection: close`. The caller decides whether to follow a redirect. See [HTTP/1.1 framing](https://www.rfc-editor.org/rfc/rfc9112.html).

For HTTPS or a raw verified TLS peer, set `ENOCH_OPENSSL` to an absolute OpenSSL 3 executable, or pass `TLSConfig(executable,roots)` to `tlsExchangeWith` or `httpDoWith`. An empty roots string uses provider defaults. The [adapter](../std/platform/tls.en) supplies the original hostname or IP for identity verification, requires verification errors to abort and sets a minimum of TLS 1.2. The provider and trust store are external dependencies on this path. A missing provider or a failed TLS invocation produces failure. There is no automatic plaintext retry. The adapter uses [OpenSSL s_client](https://docs.openssl.org/3.6/man1/openssl-s_client/), a diagnostic tool. It requires a peer that terminates its reply. Native transport proofs do not certify OpenSSL, the trust store or third-party services.

## OS and proof boundary

`osCall` takes a literal operation name, two byte strings and a signed integer. The checker recognizes only [listed operations](../bootstrap/osnames.en). Each name selects a fixed [runtime routine](../bootstrap/sysos.en) with a bounded result. The language does not accept arbitrary syscall numbers. The ABI references are [Darwin](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/syscalls.master), [Linux ARM64](https://github.com/torvalds/linux/blob/master/include/uapi/asm-generic/unistd.h) and [Linux x86-64](https://github.com/torvalds/linux/blob/master/arch/x86/entry/syscalls/syscall_64.tbl).

OS effects require an ordinary effectful function. A closed test can exercise a decoder on controlled input. The integration suite executes real processes and sockets. Run `make test-platform` for the native tests and `make test-provider OPENSSL=/absolute/path/to/openssl` for optional provider interoperability. No test installs a new system CA.
