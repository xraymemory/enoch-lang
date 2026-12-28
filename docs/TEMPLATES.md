# Bounded templates

`Ђ "std/platform/template"` provides three parsers and a shared, data-only renderer. The syntax follows parts of [Go text/template](https://pkg.go.dev/text/template), [Go html/template](https://pkg.go.dev/html/template) and [Python's format-string syntax](https://docs.python.org/3/library/string.html#format-string-syntax). All parsing, lookup, iteration, formatting and escaping run in Enoch. A template has no function registry, filesystem access, process invocation, arbitrary evaluation or include path.

## Start with structured data

```enoch
Ђ "std/platform/template"

►() §●==0||●==1{
 data←templateJSON("{\"team\":\"reader\",\"rows\":[{\"name\":\"雪\",\"n\":3},{\"name\":\"Mia\",\"n\":12}]}")
 source←"{{$.team | upper}}: {{range .rows}}{{if not @first}}, {{end}}{{.name}}={{printf \"%03d\" .n}}{{else}}empty{{end}}"
 plan←templateCompile(source)
 rendered←templateExecute(plan,data)
 △¬rendered.ok{★rendered.error;→ 1}
 ★rendered.data
}
```

This prints `READER: 雪=003, Mia=012`. Compile once and call `templateExecute` repeatedly with different input trees. The result is an `Outcome`. On error its data is empty, including after a late rendering failure.

| Mode | Compile | Render directly | Render directly from JSON |
|---|---|---|---|
| Text | `templateCompile` | `templateText(source,data)` | `templateTextJSON(source,raw)` |
| Restricted HTML | `templateCompileHTML` | `templateHTML(source,data)` | `templateHTMLJSON(source,raw)` |
| Python-style fields | `templateCompileFormat` | `templateFormat(source,data)` | `templateFormatJSON(source,raw)` |

Native builders include `templateNull()`, `templateBool(b)`, `templateInt(i)`, `templateReal(x)`, `templateString(text)`, `templateArray(items)` and `templateObject(keys,items)`. Keys and values are parallel vectors. Objects preserve input order. Duplicate keys, non-finite numbers and invalid UTF-8 fail validation. The JSON adapter accepts signed 64-bit integer tokens and finite decimal reals. The native constructors support larger datasets than the JSON adapter.

## Text actions

| Action | Behavior |
|---|---|
| `{{.}}`, `{{.name}}`, `{{user.address.city}}` | Read the current value or an object field. Interpolation requires a scalar. |
| `{{.rows[0].name}}`, `{{.[table.field]}}` | Select a zero-based array index or a single key containing a dot. |
| `{{$.title}}`, `{{@parent.name}}` | Access the root or previous data scope. |
| `{{if .ready}}yes{{else}}no{{end}}` | Test a value without changing the current scope. |
| `{{if eq .state "open"}}...{{end}}` | Compare two paths or literals. Operations are `eq`, `ne`, `lt`, `le`, `gt` and `ge`. |
| `{{if not .ready}}...{{end}}` | Negate a truth test. |
| `{{with .user}}{{.name}}{{else}}anonymous{{end}}` | Use the selected data node as the current scope when truthy. |
| `{{range .rows}}{{@index}}={{.}}{{else}}empty{{end}}` | Iterate an array or object, with a fallback for empty input. |
| `{{.name \| trim \| upper}}` | Apply a left-to-right pipeline. |
| `{{printf "%04d" .id}}` | Apply one literal conversion to one value. A terminal pipeline `printf` is also accepted. |
| `{{- /* note */ -}}` | Omit a comment and trim adjacent ASCII whitespace. The trim dash must border whitespace on the action's interior. |

A single `else` is optional. Range indices start at zero. `@key` is the object key or array index. `@first` and `@last` are booleans. Dot changes only inside the selected body of `range` or `with`. False, numeric zero, null, empty strings, empty collections and missing fields are false in truth tests. A missing range input uses its empty branch. A missing interpolation, comparison with a missing operand or range over a non-null scalar returns an error.

Paths can contain letters, digits, underscores, hyphens and UTF-8 field bytes. Dot and brackets have the traversal meanings shown above. Bracketed keys can contain dots. There is no method dispatch. Double-quoted JSON strings, booleans, null and JSON numbers are literals in actions. Equality is type-sensitive. Ordering operates on two integers, two real numbers or two strings of the same kind, using byte order for strings.

The fixed filters are `len`, `lower`, `upper`, `title`, `trim`, `quote` and `urlquery`. `len` counts Unicode scalar values in strings and entries in collections. The case operations use [Unicode simple mappings](PLATFORM-DATA.md). `trim` removes outer ASCII whitespace. `quote` produces a quoted string literal. `urlquery` encodes one query component. Filters also accept the prefix form `{{len .rows}}`. A string containing `{{...}}` is emitted as data and never parsed again.

## Python-style fields

```enoch
Ђ "std/platform/template"

►() §●==0||●==1{
 args←Ψ║(TemplateValue)templateInt(255)
 names←Ψ║(ß)"label"
 values←Ψ║(TemplateValue)templateString("猫")
 out←templateFormatArgs("{label!s:*^5s} {0:#06x} {{done}}",args,names,values)
 △¬out.ok{★out.error;→ 1}
 ★out.data
}
```

This prints `**猫** 0x00ff {done}`. `templateArguments` constructs the combined positional and keyword scope separately. A root array supplies positional values for `{}` or `{0}`. A root object supplies named fields. Doubling braces escapes them. Mixing automatic and explicit numeric indices fails. `!s` converts a scalar before string formatting. Python-style booleans and null spell `True`, `False` and `None`.

The shared integer and string formatter handles sign, fill, alignment, zero padding, radix prefixes, integer grouping and Unicode-aware string precision. Real numbers accept fixed `f`, percentage `%` and shortest `g` without an explicit precision for `g`. Fixed and percentage conversions default to six decimal places. Dynamic widths, nested fields, arbitrary converters, locale-sensitive formatting and exponent-format directives are unsupported. The double-brace parser's `printf` accepts a single `%v`, `%s`, `%c`, `%d`, `%b`, `%o`, `%x`, `%X` or `%f` conversion with compatible formatting options.

## HTML boundaries

```enoch
Ђ "std/platform/template"

►() §●==0||●==1{
 src←"<a href='/docs' title='{{.title}}'>{{.title}}</a>"
 page←templateHTMLJSON(src,"{\"title\":\"<Help> & tea\"}")
 △¬page.ok{★page.error;→ 1}
 ★page.data
}
```

This emits `<a href='/docs' title='&lt;Help&gt; &amp; tea'>&lt;Help&gt; &amp; tea</a>`. Use this mode when the template itself is trusted and its data may come from elsewhere. Escaping is context-dependent, as explained in the [OWASP output-encoding guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html). This implementation accepts a deliberately restricted fragment grammar.

1. A static skeleton replaces each interpolation and control boundary with distinguishable markers. The [native XML reader](XML.md) checks balanced UTF-8 markup and quoted attribute values, including inactive branches.
2. A lowercase allowlist permits ordinary text and layout elements and selected text attributes such as `class`, `title`, `alt`, `data-*` and `aria-*`. Data interpolation is allowed in character data and quoted text attributes. Controls must be outside markup. The [complete policy](../std/platform/templatehtml.en) is executable Enoch.
3. Every data interpolation escapes ampersand, angle brackets and both quotes after formatting. There is no raw-HTML conversion. The final rendered fragment must pass the markup checks again.

Static `a[href]` and `img[src]` accept explicit HTTP(S) URLs, single-slash root-relative paths and fragment references. Dynamic URLs are rejected, including when a value passes through `urlquery`. Tag names, attribute names, comments, JavaScript, CSS, inline event handlers, foreign namespaces and raw-text contexts never accept interpolation. Script, style, SVG, forms and unsupported elements are rejected even when static. Use XML-style empty syntax for `br`, `hr`, `img`, `col` and `wbr`. Other accepted tags require closing elements. Use XML's predefined or numeric references in literal markup.

This mode does not implement browser HTML recovery, JavaScript/CSS encoding, URL authorization or HTML sanitization for arbitrary third-party templates. Treat any later use of attribute data by application scripts as a separate context. Text and Python-style output receive no implicit HTML escaping.

## Resource limits

`templateExecuteBounded(plan,data,steps,bytes)` can impose lower step and output limits. The default caps are 65,536 work units and 1 MiB of output. Dispatch, repeated bodies and large scalar reads consume a common budget. A nested loop with an empty body still consumes steps.

| Quantity | Maximum |
|---|---:|
| Template source | 65,536 UTF-8 bytes |
| Compiled instructions / nested blocks | 2,048 / 32 |
| Action size / words / filters | 1,024 bytes / 32 / 8 |
| Lookup path / segments | 512 bytes / 32 |
| Format string / field width / precision | 64 bytes / 4,096 / 256 |
| JSON adapter input | 8,192 bytes |
| Native data nodes / nesting / collection length | 4,096 / 32 / 1,024 |
| String / key / total data strings and keys | 1 MiB / 256 bytes / 4 MiB |
| HTML fragment events | 65,536, plus the [XML profile's bounds](XML.md) |

Programs and data are ordinary records. The renderer validates control addresses and data-tree edges before use. Structural bounds and descending measures are checked by the verifier. These limits bound accepted input, execution and output. They are not an operating-system sandbox or an exact process memory limit.

## Database integration and tests

`Ђ "std/platform/templatedb"` adds `templateRows(reply,base64)` for a [typed database](DATABASE.md) query. The adapter preserves row order, column names, scalar types and nulls. Pass `true` to represent blobs as Base64 or `false` to reject them. A qualified join field such as `item.label` is available as `{{.[item.label]}}`.

```sh
bin/enochc verify std/platform/template.en
bin/enochc build tests/platform-template.en --keep-all -o build/template-test
build/template-test
bin/enochc build tests/platform-template-db.en --keep-all -o build/template-db-test
build/template-db-test
```

The core module closure verified 596 functions, 6,378 obligations, 452 consistency checks and 43 closed tests. The [native renderer test](../tests/platform-template.en) covers reusable plans, data scopes, output escaping, typed formatting, 23 rejection cases and resource exhaustion without partial output. The [database integration](../tests/platform-template-db.en) renders an ordered query and a join, including potentially active markup stored in a text field.
