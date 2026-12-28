# Inspecting a verified source tree

```sh
bin/enoch inspect examples/hello.en
bin/enoch inspect examples/macros/demo.en --symbol double --ast
bin/enoch inspect examples/plugins/main.en --tokens
bin/enoch inspect std/py/json.en --symbol jsonGet --exact
```

`inspect FILE [--symbol NAME] [--tokens] [--ast] [--exact]` emits one JSON document on standard output. A successful invocation exits with status zero. The compiler verifies the full program, checks plugins and expanded declarations, and runs every closed test before it reports any symbols. Selecting a single symbol still checks everything. The command neither executes the entry point nor emits a machine image. Checking a macro or plugin runs its constrained evaluator.

An editor can start with the default signature list. Use `--symbol` for one expanded definition and its source. Add `--ast` for the chosen subtree or `--tokens` to work with the original language tokens across the project's source files. The lexer knows about both spell alphabets. The token list is unrelated to the model-specific BPE counts in [the token guide](SPELLS.md).

## Response format

| Field | Meaning |
| --- | --- |
| `format` | `"enoch-inspect-1"` |
| `ok` | `true` on a successful source check |
| `root` | ID of the expanded program or selected declaration |
| `files` | Ordinary source inputs in dependency order, using the same lexical paths as the module loader |
| `plugins` | Project plugin entry files, checked independently |
| `verification` | Counts of functions, obligations, consistency checks and closed tests in the expanded program, plus the value of `exact` |
| `declarations` | Records, functions, generators, tests and transparent definitions in declaration order. Entries have `id`, `kind`, `name`, `at`, `returns`, `contracts` and either `fields` or `params`. A symbol selection adds `source` |
| `nodes` | Present with `--ast`. Each node has `id`, `kind`, `text` or `hex`, `at`, `args`, `type`, `binding` and `slots` |
| `tokens` | Present with `--tokens`. Each entry gives a zero-based `file` index, a half-open byte interval `[at,end)`, normalized `kind`, `text` or `hex` and prefix `arity` |

Node IDs are local to this compilation. They can have gaps. Use a map keyed by `id` to follow `args`. Edges point to lower IDs. Bindings follow the compiler's annotations. Call targets may refer to declarations outside a selected subtree. Parameter and local bindings are slot numbers. A binding of `-2` denotes the result placeholder and `-1` occurs for builtins and unbound syntax. Only typed nodes have nonempty type names. Derived syntax may have synthetic byte offsets. `at` on expanded syntax is local to the originating module when known. Only tokens carry an explicit file index. Comments and whitespace are omitted.

Decoded string literals can contain arbitrary bytes. If a literal has invalid UTF-8, its value appears as lowercase hexadecimal in `hex`. Valid UTF-8, including NUL, round-trips through JSON strings. A formatting failure or an oversized text field produces JSON `null` in that field. A single quoted field accepts up to 8 MiB of raw input. Traversal allows up to 1,048,576 node visits and depth 512. A token report includes imported files even with `--symbol`. Separate macro and plugin verification contexts have their own source inputs and counts.

A rejection exits with status one. For example, an absent symbol returns

```json
{"format":"enoch-inspect-1","ok":false,"phase":"select","error":"unknown declaration"}
```

Other phases include `arguments`, `load`, `plugins`, `expand`, `check`, `verify` and `ast`. A crash or I/O interruption can leave output incomplete. Consumers should require a zero status and a complete document.

## From Enoch

```enoch
Ђ "std/platform/inspect"

►() §●==0||●==1{
 q←InspectionQuery("examples/macros/demo.en","double",■,□,□)
 report←inspectWith("bin/enochc",q)
 △¬report.ok{→ 1}
 decl←inspectDeclaration(report,"double")
 △¬decl.ok{→ 1}
 ★decl.raw
}
```

[The library](../std/platform/inspect.en) checks the response envelope and retains array slices. `inspectSource(file)` requests the default projection with `bin/enochc`. `inspectWith` uses an explicit executable path and accepts JSON documents up to 16 MiB. For bigger reports, request a symbol or use the streaming CLI output. A failed subprocess yields a failed inspection. Invoke the CLI directly for structured nonzero-exit diagnostics.

Only run a compiler you trust. A report is ordinary data and can be forged. For executable validation see [independent evidence](EVIDENCE.md). [The integration tests](../tests/inspect.en) exercise macros, plugins, invalid proofs, failing tests, exact mode, spell tokens and binary literals.
