# Finding an Enoch library

Start with a task or an exact name. The native `enoch-doc` tool reads the Enoch sources in this checkout. No Python interpreter, Go installation, web service or language server is needed. Run it from the project root.

```sh
bin/enoch-doc json --limit 8
bin/enoch-doc --module std/collections
bin/enoch-doc mapGet --exact
bin/enoch-doc '²'
bin/enoch-doc jsonLoads --verified
bin/enoch-doc jsonLoads --verified --json
make library-index
```

The compact text form has four tab-separated columns for import, declaration kind, name and signature. A module row lists the import and its direct source dependencies. A primitive row gives the name, short spell, alchemical glyph and prefix arity. The default limit is 24 hits. `--all` selects up to 16,384 hits. `--json` includes the total before truncation, the lexical byte position and a verification flag. `make library-index` writes both formats under `build/library/`.

Search uses the [same lexer](../bootstrap/frontlex.en) as the compiler. It can show generic definitions before specialization and enumerate modules made entirely of imports. It omits tests, comments, local variables and function bodies. It ranks exact names and spell matches first, then case-insensitive prefixes and substrings, then import-path matches. The text `--exact` matches spelling including case. A missing result returns a nonzero status.

**A search hit is a location hint.** With `--verified`, specify an exact declaration name. The tool invokes [the inspector](INSPECT.md) and checks that the result includes that declaration. A successful reply includes the expanded English source and the proof counts for its complete dependency closure. Use `--module std/py/json` to disambiguate names. The default compiler is `bin/enochc`. `--compiler` accepts an explicit trusted path. A generic template, callback-dependent module or declarations-only file may need a concrete application. Use `bin/enoch inspect PATH --ast` on the importing program in that case.

## By task

This guide uses the [Python library directory](https://docs.python.org/3/library/index.html) and [Go package directory](https://pkg.go.dev/std) to organize common tasks. The correspondence is functional. The modules expose Enoch names, value semantics, limits and contracts. The `std/py/` prefix is historical. Those modules contain Enoch source. A whole family may have several entry points, and a single Enoch module may address tasks from both directories.

| Task | Start with these imports | Coverage and boundaries |
| --- | --- | --- |
| Containers, ordered iteration, heaps, maps, sets, short pipelines | `std/collections`, `std/option`, `std/results` | [Generic collections](COLLECTIONS.md), checked equality and order, typed alternatives, stable sorting, iterators and queue operations |
| Counting, bisection, dependencies and sequence comparison | `std/py/collections`, `std/py/bisect`, `std/py/graphlib`, `std/py/difflib` | [Specialized containers and topological ordering](stdlib-collections.md), [edit distance and differences](stdlib-formats.md) |
| Bytes, text, struct packing, buffers and word wrapping | `std/py/bytes`, `std/py/string`, `std/py/textstruct`, `std/py/textio`, `std/py/textwrap` | [Byte and string operations](stdlib-text.md) with explicit encoding and length choices |
| Unicode, quoting, matching and filename patterns | `std/platform/unicode`, `std/platform/quote`, `std/platform/regex`, `std/py/fnmatch` | [Unicode tables and runtime regex](PLATFORM-DATA.md) plus [literal patterns](../bootstrap/regex.md). The two pattern dialects have different bounds |
| Numbers, statistics, complex values and vectors | `std/platform/math`, `std/py/statistics`, `std/py/complex`, `std/py/vector3` | [Binary64 operations](PLATFORM-DATA.md#binary64) and [bounded numeric routines](stdlib-math.md) |
| Large integers, rationals and money | `std/platform/big`, `std/platform/decimal` | Exact arithmetic and [decimal contexts](DECIMAL.md) with explicit size, precision and rounding bounds |
| Time, UTC offsets, dates, durations and calendars | `std/platform/clock`, `std/py/calendar`, `std/py/datetime` | [Gregorian dates, localized formats and zone conversion](TIMEZONES.md). Named zones depend on the available zone data |
| CLI options, shell quoting, configuration and logs | `std/py/cli`, `std/py/flag`, `std/py/shlex`, `std/platform/config`, `std/py/logjson` | [Argument and logging tools](stdlib-tools.md), [INI](stdlib-formats.md#ini-configuration), [typed TOML and configuration](TOML.md) |
| JSON, CSV, XML and templates | `std/py/json`, `std/py/csv`, `std/platform/xml`, `std/platform/template` | [JSON parsing and selection](stdlib-data.md#json), [XML namespaces](XML.md), [context-sensitive HTML](TEMPLATES.md) |
| Encoding, compression and archives | `std/platform/encoding`, `std/platform/compress`, `std/platform/archive` | [Codecs](PLATFORM-DATA.md), [DEFLATE, gzip, zlib, LZW, BZip2, TAR and ZIP](COMPRESSION.md) |
| Images and audio files | `std/platform/image`, `std/py/imageppm`, `std/py/wave` | [Raster transformations and codec profiles](IMAGES.md), WAVE data handling |
| Property lists and record streams | `std/platform/plist`, `std/platform/recordstream`, `std/platform/gob` | [XML and binary property lists, canonical varints, records and a bounded gob profile](INTERCHANGE.md) |
| Database persistence and typed queries | `std/platform/db`, `std/platform/templatedb` | [ENDB snapshots, joins, prepared statements, transactions and conflict detection](DATABASE.md). The storage format and SQL subset are Enoch-specific |
| Paths, directory walking, files and standard streams | `std/platform/fs`, `std/platform/io`, `std/py/path` | [Native filesystem operations](PLATFORM.md#native-modules), local file metadata, links, glob, binary IO, temporary paths and atomic replacement |
| Subprocesses, environment and process memory | `std/platform/os`, `std/platform/process`, `std/host`, `std/platform/memory` | [Explicit executable calls and status reporting](PLATFORM.md#application-defined-bindings), [heap counters and trimming](MEMORY.md). Arbitrary providers operate through bounded process IO |
| Addresses, DNS, UDP and TCP | `std/platform/net`, `std/platform/stream`, `std/platform/resolver` | [Loopback-tested client and server primitives](PLATFORM.md#networking). Address parsing and transport support differ by family |
| HTTP applications | `std/web`, `std/platform/client`, `std/platform/httpapp` | [Event-driven HTTP service](../examples/web.en), [request framing, routes, forms, cookies and multipart bodies](HTTP-APPS.md). HTTPS uses an explicitly configured external provider |
| RPC and messaging | `std/platform/jsonrpc`, `std/platform/rpchttp`, `std/platform/xmlrpc` | [Request IDs, notifications, batches and replies](JSONRPC.md), [XML-RPC](XML.md) |
| Mail and MIME | `std/platform/mime`, `std/platform/smtp`, `std/platform/pop3`, `std/platform/imap` | [Addressing, mail data, transfer encodings and protocol profiles](MAIL.md). The tests use local peers |
| Checksums, authenticated data and OS randomness | `std/platform/digest`, `std/platform/crypto`, `std/platform/random` | [Supported primitives, vectors and assurance limits](CRYPTO.md). Interoperability tests do not establish cryptographic security |
| Post-quantum encryption and SHA-3 | `std/platform/pq`, `std/platform/mlkem`, `std/platform/sha3` | [ML-KEM-768 with AES-256-GCM](CRYPTO.md#post-quantum-encryption) |
| Tasks, coroutines and distributed work | `std/actors`, `std/distributed`, `std/supervision` | [Native asynchronous scalar jobs](TASKS.md), generators, [supervision and message delivery](DISTRIBUTED.md). Tasks must join and mutable values are isolated |
| Live coding and language tooling | `std/live`, `std/script`, `std/syntax`, `std/platform/inspect` | [Checked eval and hot reload](LIVE.md), [syntax transformations](MACROS.md), [tokens, annotations and declarations](INSPECT.md) |
| Testing and proof artifacts | `std/proof`, `std/proofcpu` | [Contracts, tests and concurrency assumptions](VERIFICATION.md), [proof terms](PROOFS.md), [machine evidence](EVIDENCE.md), [integer leaf proofs](LEAF-PROOFS.md) and [coverage](COVERAGE.md) |

## Scope and verification

The implementation is still a subset of the combined functionality. Examples of outstanding areas include full database-driver interoperability, an in-process TLS stack and certificate-store policy, additional compression formats, general foreign ABI calls, mature platform-specific desktop and terminal APIs, and shared-mutable-memory synchronization. Python object serialization, interpreter hooks, Go runtime internals, debugger integrations and source-compatible packaging require separate designs. This map makes no claim that every function from a listed family is available.

Run `make ports` for source closure checks and `make ports-native NATIVE_ARCH=linux-amd64` for machine validation of retained bodies. The [driver](../tools/ports.en) reports consumer programs explicitly when an entry point depends on application callbacks. The native check can run on a different host architecture. It validates translated code and does not execute the target application. Use `make test-platform` for representative native behavior and `make test-provider` for the local external-provider checks.

Module counts describe files or closures, never a percentage of Python or Go functionality. Importing another file reuses its declarations within one closure. Do not add the proof counts for different closures to estimate the number of independent facts.
