# Embedded files and typed literals

Use `schema("config.json")` to read a sibling data file once during compilation. The resulting Enoch value is a byte string. A program can prove facts about it, use it as a [macro](MACROS.md) argument or print it. The built executable has no dependency on the file.

~~~enoch
►() §●==0 {
 text←ҧ("welcome.txt")
 ✔λtext>0
 ★text
}
~~~

A missing or empty `welcome.txt` fails this build. An existing string that contains quotation marks, punctuation, NUL or invalid UTF-8 still produces exactly one string literal. No part of the file is reinterpreted as program source.

## Generating a typed record

The [example](../plugins/data/native.en) defines one record layout in [shapes.en](../plugins/data/shapes.en). Both the declaration and the readers come from that layout.

~~~enoch
Ђ "std/platform/dataliteral"

☆ configShape()Syntax{«Config(name(ß),workers(ი),enabled(β))}
○ makeConfig()Syntax § syntaxBuilt(●){dataRecord(configShape())}
○ webJSON(text Syntax)Syntax § syntaxBuilt(●){dataJSON(configShape(),text)}
~~~

The root module invokes the declaration generator and the reader separately.

~~~enoch
მ "shapes.en"
Д makeConfig¬()

►() §●==0 ♪ "Enoch"{
 cfg←webJSON¬(ҧ("config.json"))
 ✔ cfg.enabled&&cfg.workers==4
 ★cfg.name
}
~~~

For `{"name":"Enoch","workers":4,"enabled":true}` the macro generates `Config("Enoch",4,true)`. Its field order comes from the shape. A changed worker count fails this application contract. The [full fixture](../tests/plugin-data/native.en) derives an item type from a SQL table declaration, reads nested JSON and TOML values, and compares CSV and TSV files with different header orders.

~~~sh
bin/enoch expand plugins/data/native.en
bin/enoch run plugins/data/native.en
bin/enochscript interpret tests/plugin-data/native.en
bin/enoch run tests/data-readers.en
~~~

## Tags and spells

A name immediately followed by a backtick-delimited string invokes an expression macro with one raw string argument. Backslash escapes stay literal in this form. An ordinary invocation accepts a decoded Enoch string. For example, the [tag library](../plugins/demo/transforms.en) turns either of these expressions into the integer 1200.

~~~enoch
cents`12`
cents¬("12")
~~~

The special tag `re` keeps its regular-expression meaning. The reserved word `schema` accepts either a quoted filename in parentheses or a filename tag. The ordinary, compact and alchemical source lines below select identical bytes.

~~~enoch
a←ҧ("config.json")
β←ҧ`config.json`
c←ҧ`config.json`
✔ a==β&&β==c
~~~

## Accepted data

| Form | Meaning |
| --- | --- |
| `i`, `b`, `s`, `f64` | Signed 64-bit integer, boolean, byte string, binary64 |
| `Point(x(i),y(f64))` | A constructor with exactly those names in that order |
| `many(Point(x(i),y(f64)))` | A vector, including an empty vector |
| `fixed(3,i)` | Exactly three integers |
| `dataRecord(layout)` | A record declaration suitable for `derive` |
| `dataJSON`, `dataTOML` | Parse nested values and construct the supplied shape |
| `dataCSV`, `dataTSV` | Read strict delimited rows into one record, a fixed array or a vector |
| `dataSQLLayout`, `dataSQLRecord` | Import a table shape or record via `Ђ "std/platform/dataddl"` |

All typed readers require an exact field set. JSON rejects duplicate decoded keys, unpaired surrogate escapes and null values. Integers use canonical base-10 text after parsing. TOML accepts its own integer bases and separators. A JSON decimal point or exponent requires a real-valued field. Floating-point literals go through Enoch's normal binary64 validation. Delimited input must have a unique header matching every scalar column. A UTF-8 BOM may precede that header.

The SQL importer reads a single `CREATE TABLE` statement. It handles the type families in [dataSQLType](../std/platform/dataddl.en), comments, double-quoted Enoch-compatible names, positive widths, `TEMP`, `IF NOT EXISTS` and a limited set of inline constraints. It opens no database. Constraints such as uniqueness, nullability and references supply no facts to the proof engine. State such requirements in Enoch.

## Bounds and trust

* Only a file module's root can request sibling data. A macro or plugin library has its own root. Ordinary imports cannot request sibling data. Inline scripts, live snapshots and generated nodes have no provision for file embedding.
* Each filename has 1–240 bytes, starts with an ASCII letter, digit or underscore, and continues with those characters, hyphens or periods. Its suffix must be one of `.json`, `.toml`, `.csv`, `.tsv`, `.sql`, `.xml`, `.txt`, `.html`, `.bin` or `.md`.
* A root may use up to 64 distinct regular files. Each file and all expanded occurrences together must fit in 1 MiB. Duplicate names share the same immutable bytes in that root. The [loader](../bootstrap/assets.en) rejects symbolic links, size mismatches and observable metadata changes.
* The typed syntax readers accept at most 8 KiB of input each. Layout recursion has a 32-level budget. Each record can have 128 fields, each vector 128 items and each fixed input array 256 items. The SQL reader limits token count to 512. Macro evaluation, output-node and depth budgets also apply. Large or complex input can therefore fail earlier. The ordinary runtime data readers have their own limits.
* Use trusted project directories. Compilation can embed local data into a distributable executable and into diagnostic or proof output. An attacker controlling the filesystem between metadata checks can invalidate assumptions about file identity. Review referenced files before distributing any output. Proving the resulting literals obey a contract cannot authenticate the original data source.
