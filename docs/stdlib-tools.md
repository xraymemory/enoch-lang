# Native command-line and diagnostic tools

All of these modules parse explicit values and return immutable records. They never launch a subprocess, fetch a timestamp or open a file. Read `argv()` or pass caller-supplied vectors at the outer application boundary.

| Module | Interface |
|---|---|
| [`std/py/cli`](../std/py/cli.en) | `cliGetopt(args,shorts,longs,intermixed)` handles [getopt](https://docs.python.org/3.14/library/getopt.html)-style clusters, abbreviated long names, required and optional values and the `--` terminator. Use `:` or `::` after a short letter and `=` or `=?` after a long name. `cliCount`, `cliLast`, `cliValue` and `cliValues` consume the ordered events. |
| [`std/py/flag`](../std/py/flag.en) | `flagParse(args,definitions,goStyle)` validates `Flag(name,short,kind,fallback,required,help)` declarations. Kinds are `string`, `int`, `bool` and `count`. The default parser supports aliases and mixed positionals. [Go mode](https://pkg.go.dev/flag) recognizes single- and double-dash names, attached boolean values and base-zero integers and stops at the first positional. `flagValue` applies defaults and exposes the count. `flagUsage` renders help. |
| [`std/py/clitest`](../std/py/clitest.en) | `expectInt`, `expectBool`, `expectText` and `expectItems` build structured checks. `expectReport` counts failures and retains their evidence. `expectTap` emits a bounded TAP plan. `expectClose` uses absolute floating tolerance. |
| [`std/py/log`](../std/py/log.en) | [Logging](https://docs.python.org/3.14/library/logging.html) severity names, threshold filtering, basic format and percent-format fields on explicit `LogRecord` values. Metadata includes caller-supplied time, path, line and function. Width counts bytes. |
| [`std/py/logjson`](../std/py/logjson.en) | `logJson(record)` returns a JSON object with stable keys and escaped text. Each free text field is limited to 8192 input bytes. |

```enoch
Ђ "std/py/flag"
►() §●==0||●==2 {
 jobs←Flag("jobs","j","int","4",□,"worker count")
 parsed←flagParse(ჟ(),Ψ║(Flag)jobs,□)
 △¬parsed.ok{→ 2}
 ★flagValue(parsed,jobs).number
}
```

CLI parse results contain a zero-based index, ordered options and remaining arguments. Errors return no partial result. These parsers implement the common typed and getopt conventions. They do not provide subparser object graphs, user callbacks or process termination. Logging is a pure rendering layer with no global state or handlers. Runtime checks complement the mandatory proof of application contracts.

