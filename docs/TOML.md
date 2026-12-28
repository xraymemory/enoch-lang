# TOML and typed configuration

[The TOML reader and writer](../std/platform/toml.en) implement a bounded profile of [TOML 1.0](https://toml.io/en/v1.0.0) in Enoch. [The configuration library](../std/platform/config.en) layers typed defaults, a TOML document, explicit environment entries and command-line arguments. Neither library reads files or process state. The caller chooses the bytes and arguments to supply.

```enoch
Ђ "std/platform/config"

►() §●==0||●==1{
 fields←Ψ║(ConfigField)configInteger("server.port","port","WEB_PORT",8080,1,65535)
 fields←Ψfields configRequired("server.name","name","WEB_NAME","string")
 source←"[server]\nname='api'\nport=80\n"
 env←Ψ║(ß)"WEB_PORT=443"
 args←ΨΨ║(ß)"--port=8443""serve"
 options←configParse(fields,source,env,args)
 △¬options.ok{★options.error;→ 1}
 ★configText(options,"server.name","")
 ★configInt(options,"server.port",0)
 ★configGet(options,"server.port").source
}
```

The example prints `api`, `8443` and `flag`. The positional argument `serve` remains in `options.args`.

## TOML documents

Call `tomlParse(source)` to obtain a `TomlDocument`. Success sets `.ok` and stores a parent-first vector `.nodes` with root table at index zero. On failure, `.at` is a zero-based byte offset, `.error` is a message, and the vector is empty. `tomlDiagnostic(source,doc)` adds a one-based line and byte column. It returns an empty string for a successful document.

* [The scanner](../std/platform/tomllex.en) handles UTF-8, LF and CRLF, comments, bare and quoted keys, dotted paths, basic strings, literal strings and both multiline forms. It decodes standard escapes and four- or eight-digit Unicode escapes. Invalid UTF-8, surrogate escapes, disallowed control bytes and bare carriage returns are rejected.
* [The scalar reader](../std/platform/tomlscalar.en) supports lowercase booleans, checked signed 64-bit integers, unsigned base-prefixed spellings within the signed range, digit separators, decimal floats, signed `inf` and `nan`, and local dates, local times, local date-times and offset date-times. Fractional seconds and offsets retain their input text. Years are four digits. Leap seconds are outside this profile.
* [The tree builder](../std/platform/tomltree.en) tracks table declarations, parents implied by headers, objects introduced by dotted keys, sealed inline tables, ordinary arrays and arrays of tables. A later subtable of an array of tables belongs to the latest element. Conflicting declarations, duplicate decoded keys and attempts to extend inline tables are rejected. Arrays can mix types and include a trailing comma. Inline tables cannot have a trailing comma.

For example, `tomlLookup(doc,"hosts[1].'tls.port'")` finds the literal key `tls.port` on the second host. Bracketed zero-based indices are an extension of the lookup language. The file grammar retains TOML's normal syntax.

| Accessor | Result |
|---|---|
| `tomlField(doc,parent,key)`, `tomlAt(doc,array,index)`, `tomlLookup(doc,path)` | Node index or −1 on absence, a type mismatch or a bad path |
| `tomlChildren(doc,parent)` | Child indices in declaration order |
| `tomlKind(doc,id)` | `table`, `array`, `string`, `boolean`, `integer`, `float`, `date`, `time`, `datetime`, `offset`, or an empty string |
| `tomlGet(doc,path)` | Scalar with `.kind`, `.text` and `.word`. An empty kind marks absence or a container. |
| `tomlString(doc,path,fallback)`, `tomlInt`, `tomlBool` | Typed value or caller-supplied fallback |
| `tomlReal(doc,path,fallback)` | Optional binary64 projection from [std/platform/tomlreal](../std/platform/tomlreal.en). A non-float field or unsuccessful numeric conversion returns the fallback. |

String text is decoded. Integer text is base ten and the numeric value occupies `.word`. Boolean words are 0 or 1. Floating text retains its spelling except for digit separators. This allows the [decimal library](DECIMAL.md) to consume a finite decimal spelling directly. The binary64 projection handles infinities and NaNs. Numeric conversion has the [integer library's working limits](PLATFORM-DATA.md).

### Writing

`tomlQuote(text)` encodes a single string, including control escapes. `tomlDumps(doc)` returns an `Outcome` and validates a caller-constructed tree before writing. The [writer](../std/platform/tomlwrite.en) emits quoted keys in declaration order, inline tables, and arrays. It reparses the output and checks tree equality before reporting success. `tomlEqual(a,b)` compares tables by decoded key, arrays by index and scalar values by type, word and text. Different textual float representations can compare unequal. Comments, layout and the choice between inline and sectional table syntax are discarded.

| Resource | Limit |
|---|---|
| Input and output | 262,144 bytes each |
| Tree | 2,048 nodes including root |
| Keys | 64 components per dotted declaration, 256 decoded bytes per component |
| Nested inline collections | 32 levels |
| Scalar tokens other than strings | 256 bytes |
| String escapes | 4,096 per basic string |
| Lookup paths | 4,096 bytes, at most four digits per bracketed index |
| Writer | 4 MiB cumulative rendered fragments and 32 tree edges for the round-trip comparison |

The compact inline representation can reach a nesting, escaping or size limit on an otherwise readable tree. The writer returns a failed outcome in that case. Tree lookup scans nodes. Repeated lookups and large-table validation can cost quadratic time. The public `tomlDocumentOK` predicate checks result structure and parent links. `tomlWritable` additionally checks sibling uniqueness, scalar spellings and UTF-8. These checks and the finite fixtures do not constitute a proof of conformance for the entire TOML specification.

## Configuration rules

A `ConfigField` has fields `path`, `flag`, `env`, `kind`, `required`, `fallback`, `min` and `max`. Paths are dotted bare keys. An empty flag or environment name disables that input for the field. Duplicate paths, overlapping parent and child paths, and repeated nonempty flag or environment names are errors.

* `configField(path,flag,env,kind,fallback)` uses the supplied default text.
* `configRequired(path,flag,env,kind)` requires a value from one of the input layers.
* `configInteger(path,flag,env,fallback,min,max)` takes integer bounds and a numeric default. `configBoolean(path,flag,env,fallback)` takes a boolean default.
* For explicit duration bounds, construct `ConfigField("server.timeout","timeout","TIMEOUT","duration",false,"2s",1,60000000000)`. Duration bounds and `configDuration` use nanoseconds. The [duration parser](../std/platform/clockduration.en) handles compound units and signed values.

`configParse(fields,source,env,args)` parses TOML and enforces the scalar schema. `configLoad(fields,doc,env,args,strict)` accepts an existing document. Strict mode rejects undeclared keys and tables, arrays and names outside the bare-path grammar. With `strict=false`, additional document content is allowed. Known fields still require the declared type. The order of increasing priority is default, TOML, environment, flag. An invalid value is rejected even if a later layer would override it.

Supported kinds are the scalar types listed above plus `duration`, which is supplied as a TOML string. String defaults, environment values and flag arguments are raw UTF-8. Booleans in those layers accept 1, 0, single letters t or f in either case, and true or false in lowercase, uppercase or initial capital form. Environment entries have the form `NAME=value`. The first equals sign separates the name from its value. Unrelated names are ignored and duplicate known names fail.

The command-line forms follow the [Go flag conventions](https://pkg.go.dev/flag). Supply arguments after the program name. Both `-port` and `--port` accept an equals sign or a separate value. A boolean flag by itself selects true. Use `--verbose=false` to set it explicitly. The last repeated flag wins. A standalone `--` ends option processing and is consumed. The first positional argument or lone dash stops processing and remains in the returned tail. Unknown options fail.

On success `Config.values` follows declaration order. On failure the library clears both values and positional arguments. `configGet(config,path)` returns the typed cell, including its `.source` of `default`, `toml`, `env` or `flag`. Use `configText`, `configInt`, `configBool` or `configDuration` for a fallback value. Import [std/platform/configreal](../std/platform/configreal.en) to project floating fields through `configReal`.

Limits are 128 fields, 256 bytes per path, 128 bytes per flag or environment name, 8,192 bytes per selected value, and 1,024 entries each for environment and arguments. Values are never expanded as shell syntax. The caller remains responsible for choosing trusted input sources and applying any application-specific policy.

## Checks

```sh
bin/enochc run tests/platform-toml.en
bin/enochc run tests/platform-config.en
```

The [document suite](../tests/platform-toml.en) exercises typed values, nested table arrays, deterministic reserialization, malformed input and both sides of the node limit. The [configuration suite](../tests/platform-config.en) checks layer precedence, ranges, type errors, argument tails and policy for unknown names.
