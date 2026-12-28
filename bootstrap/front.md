# Native Enoch syntax tree

`Ђ "front.en"` loads the bootstrap front end. Its entry is `bootParse(source s)Syntax`. A failed parse sets `ok` false and returns a nonempty diagnostic. Consume `root` only on success.

```enoch
Node{kind ß,text ß,at,args []ი}
Syntax{ok β,error ß,nodes []Node,root}
```

`at` is a zero-based byte offset into the input. Each child is a zero-based index into `nodes`. Children are emitted before their parents. `args` always preserves source order unless a table says otherwise. Missing lists use an empty vector. For nodes without a text payload, `text` is empty.

## Scripts and spellings

At declaration level, `post` starts an implicit `main()i`. Each `post` or `emits` clause must end with a semicolon or a newline that inserts one. The remaining statements form the body through end of file. A leading shebang and earlier declarations are allowed. The parser synthesizes no contracts. The function position is the byte offset of the first `post`.

`bootLex` rejects keywords and built-in names written in letters. It recognizes both short and alchemical glyphs, including those adjacent to names or other spells. It translates them into the regular tokens before parsing; comments, quoted strings and tagged data are never rewritten. `§●==0;★※☴²↑6` and `🜍🜐🝋0;🜂🜟🜘🜣🜢6` both mean `§●==0;★※☴²↑6`.

A prefix glyph consumes its fixed number of atoms, with names in callback and binder positions. An explicit argument list wins. Parentheses group expressions, and an adjacent bracket indexes the preceding operand; a space before an array instead starts a new operand, as in `Ωadd 0 [1,2]`. Prefix expansion is limited to 256 levels. Each source token expands to at most eight tokens: the six-argument actor primitive `ქ` (`🝥`) needs two parentheses and five commas. Its last operand is a handler name. The normalized tokens retain original byte offsets; inserted punctuation is anchored to the spelling that caused its insertion. The vocabulary in `frontspell.en` is self-contained. `bin/enochc spells --json` exposes it. `notation.en` checks that translating a source preserves its canonical tokens.

## Declarations

| kind | text | args |
|---|---|---|
| `module` | | declarations |
| `use` | decoded import path | |
| `macro` | decoded relative path to the root's transformer library | |
| `record` | type name | field nodes |
| `field` | variable or field name | type |
| `type` | canonical spelling; fixed-array lengths are decimal even for hex or zero-padded input | |
| `fn`, `spec`, `gen`, `test` | function name | params, output type, contracts, block |
| `params` | | field nodes |
| `contracts` | | clauses |
| `pre`, `post`, `inv`, `dec`, `emits` | | expression |

Omitted types are represented by explicit `type` nodes with text `i`. Tests have empty params, output type `i` and no contracts. An explicitly pure ordinary function is still `fn` with `pure` in the contracts list. The checker assigns effects. Imports remain separate declarations. The driver resolves them.

## Statements

| kind | text | args |
|---|---|---|
| `block` | | statement nodes |
| `assign` | | target, value |
| `expr` | | expression |
| `return` | | optional expression |
| `yield`, `assert` | | expression |
| `if` | | condition, then block, else block |
| `for` | | condition, contracts, block |
| `each` | element binder name | collection or generator call, contracts, block, optional index id |

Else is always a block. A missing else becomes an empty block. Else-if nests the conditional inside that block. The checker interprets a top-level final expression statement as a return in functions that permit implicit returns. A statement with an explicit return uses `return`.

## Expressions

| kind | text | args |
|---|---|---|
| `i`, `f64` | original numeric spelling including any `0x` prefix, except redundant leading zeros on the signed-minimum magnitude | |
| `b` | `true` or `false` | |
| `s` | decoded bytes | |
| `id` | identifier, including `result` | |
| `call` | callee name, including constructors and builtins | arguments |
| `expand` | macro name without the `!` | argument expressions in source order |
| `tag` | non-regex tag | raw `s` literal |
| `get` | field name | base |
| `index` | | base, index |
| `slice` | | base, low, high |
| `array` | | elements |
| `repeat` | | value, count |
| `unary` | operator, including `async` and `await` | operand |
| `binary` | operator | left, right |
| `?:` | | condition, yes, no |

`all` and `any` bind an `id`. The argument to `vec` is an `id` for a named type, or a `type` for an array or vector element. Prefix minus is `unary` with its own operand. The extra magnitude 2⁶³ must directly follow a minus token; the checker permits it only under unary minus. Parentheses do not create a node.

The scanner validates the UTF-8 source before decoding escapes. The bytes resulting from `\xHH` and octal escapes need not be UTF-8. Quotes and source positions use the original byte offsets even when strings contain escaped data. The special tag ``re`pattern`(subject)`` is a `call` named `matches` with a raw `s` pattern and the subject expression. The call is located at `re`, the literal at the opening backtick. Regex compilation happens in a later pass.

## Declaration passes, quotation and extensions

[load.en](load.en) discovers the cleaned import graph and associates a boundary with each file. [front.en](front.en) elaborates the complete token closure through its type and proof passes. After parsing, the loader checks the resulting import edges against the original graph. See [types](../docs/TYPES.md) and [proofs](../docs/PROOFS.md) for the generated declarations.

The parser preserves `macro`, `plugin`, `expand`, `inject` and `derive` nodes for the corresponding root-level drivers. `quote(expr)`, `quote { ... }` and `splice(expr)` are contextual syntax. Direct closed templates use ordinary data constructors. Composite splices build checked [syntax values](../std/syntax.en). [Verified macros](../docs/MACROS.md) can generate new expressions, statements and declarations. [Plugins](../docs/PLUGINS.md) inspect the expanded, checked application.

[replparse.en](replparse.en) uses the same expression and declaration parsers with a smaller entry surface for a single session line. Inline and session input cannot request new imports.

