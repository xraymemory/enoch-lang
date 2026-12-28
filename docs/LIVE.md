# Live Enoch

The scripting and live tools share the source verifier, the closed-test evaluator and the native compiler. Run from the repository root. Native execution and live controllers need a writable `build/` directory. `make` installs the tools and CLI aliases.

## A live worksheet

`bin/enochscript` without arguments starts the session. `bin/enoch repl` is equivalent. For a pipe or an automated caller, use `bin/enochscript repl --batch`. A batch suppresses the banner and exits unsuccessfully if any line was rejected. In either mode a rejection prints a line beginning with `!` and the next line can still read the prior revision.

```enoch
n←6
total←※☴²↑n
✔ n<10
n←7
total
n←10
total
:undo
total
:quit
```

The three standalone queries return 91, 91 and 55. The candidate `n=10` fails the persistent assertion. The last successful edit changed 6 to 7, so undo restores 6.

Each nonempty line accepts one assignment to a name, assertion, pure function, transparent specification, record, test or query. An assignment to an existing name replaces its definition in place. Dependent values are recomputed. Value bindings are evaluated in source order. Definitions are collected before evaluation. The session constructs a pure wrapper, verifies the entire candidate and executes its statements on the checked tree. It rejects effects even in unused branches. Only a successful edit updates the stored text. Array and record results have bounded previews. An indexed query can inspect a particular component.

`:list` shows saved source. `:undo` exchanges the current and previous revisions. `:reset` clears the session and can be undone. `:help` shows commands. A session has a 128-cell limit, 8,192 bytes per line, 65,536 bytes of stored source, one undo revision and a million-line loop bound. The normal reduction budget applies to each evaluation. This mode admits no file imports or project extensions. Use a checked program file for those.

See [the parser](../bootstrap/replparse.en), [evaluator](../bootstrap/repl.en) and [rollback tests](../tests/repl.en).

## Evaluate one closed expression

```sh
bin/enoch eval 'sum(map(square,indices(6)))'
bin/enoch eval '※☴²↑6'
bin/enochscript examples/live/eval.ens 'all(i,0,4,i<4)'
```

The first two commands return `55`. The third returns `true`. `eval` admits one closed, pure expression returning `i`, `b`, `s` or `f64`. It rejects imports, macro expansion, effects hidden in branches, free identifiers and extra statements. The first type check infers the result sort without executing the expression. The compiler constructs a pure function returning the expression, gives its postcondition a separate copy of that syntax and proves equality. Binary64 uses `sameReal`. A bounded tree evaluator runs the whole function and rechecks its postcondition. A resource limit or proof failure is a rejection.

The [live library](../std/live.en) accepts source or [quoted syntax](../std/livesyntax.en).

```enoch
Ђ "std/live"

►() § ●==0||●==1 {
 value←evalSyntax(«((2+4)×7))
 △ ¬value.ok{→ 1}
 ★(value.data)
}
```

`evalWith(cc,source)` and `evalSyntaxWith(cc,tree)` take an explicit compiler path. Their `Outcome.data` preserves the resulting bytes and removes exactly the protocol's final LF. An empty result and a string containing NUL are supported. The text form has a 65,536-byte input limit.

## Execute a script

### Direct interpretation

```sh
bin/enochscript -i '§●==0;♪55;★※☴²↑6'
bin/enochscript -i '§●==0;★(№(გ(1),0)×2)' 21
bin/enochscript interpret examples/closed/arithmetic.en
bin/enochscript interpret --exact examples/hello.en
```

`interpret FILE [args...]` loads a project with its normal imports, macros and plugins. `-i SOURCE [args...]` reads one inline module without imports. Optional `--exact` precedes the file or source. The standard source verification and closed tests must pass first. The [interpreter](../bootstrap/script.en) evaluates the checked syntax directly, with no bytecode, executable image or writable project build directory. The solver still needs its normal temporary storage.

The entry point can read its arguments, inspect the target and print. Scalar async tasks reduce inline. The evaluator supports ordinary calls, pure collections, loops and generators subject to the same reduction rules as tests. Native system effects such as filesystem writes, a network listener and launching a process are refused if reached. The interpreter never falls back to a native run on failure.

A successful computation returns the low eight bits of `main`'s result and one LF per print event. All output is withheld until reduction, assertions and declared output checks succeed. The event limit is one million, the final output limit is 32 MiB and entry evaluation has 50 million fuel units. A proof error, unsupported operation or exhausted budget produces a diagnostic and exit status 1. An explicitly returned 1 is also a nonzero process status.

The [script API](../std/script.en) provides `interpretScript(source,args)` and `interpretFile(path,args)`. The `With` variants take an explicit compiler path first and a timeout in milliseconds last. The default deadline is one minute. Results use [the process report](PLATFORM.md#retaining-diagnostics-from-a-child), retaining the bytes and numerical exit status of completed requests. [Native integration tests](../tests/interpreter.en) cover arguments, nonzero exits, checked syntax transformations, task joins, generators, NUL and LF output, and rejection without early prints.

### Native execution

```sh
bin/enochscript -e '§●==0;★(№(გ(1),0)×2)' 21
```

Use `evalScriptWith(cc,source,args)` when trusted code should run a whole script. The child receives literal arguments. The compiler parses one self-contained program, checks contracts and tests, emits a native image, validates it and executes it. Successful captured output includes its trailing newline. This API permits effects. Do not pass network requests or other untrusted text to it. Use `eval` for the smaller pure expression language.

## Replace a running counter

```sh
cp examples/live/counter.en build/counter.en
bin/enoch-live build/counter.en --initial 40 --ms 250
```

While the controller runs, atomically replace the file from another terminal.

```sh
cp examples/live/stride.en build/new.en
mv build/new.en build/counter.en
```

[Version one](../examples/live/counter.en) counts units. [Version two](../examples/live/stride.en) counts tenths. Migration multiplies an old value by ten once. The next step adds five. Use `--steps 10` for a finite run. `--cc` selects a trusted compiler and `--work` selects an existing private work directory. A finite run reports failure if it rejected an edit even when the previous version kept stepping.

The [controller](../tools/live.en) owns `LiveState{version,value}`. A module begins with `Ђ "std/liveabi"`, then defines pure `migrate` and `step` operations. The [adapter](../std/livestep.en) snapshots the source, supplies a fixed ABI, and asks `enochc snapshot` for a fresh build. Snapshot mode rejects imports and plugin directives before resolution. The controller pins the executable bytes, checks the migrated state, then tests the candidate's first step. Only a successful result commits the new program and state. The old program keeps running after a failed parse, proof, test, migration or initial step. Activation is a change between calls. An in-flight machine instruction is never patched.

## Reload a web route

```sh
cp examples/live/home.en build/home.en
bin/enoch-live-web build/home.en 8080
```

Use a second terminal. Allow a polling interval after saving.

```sh
curl -s http://127.0.0.1:8080/first
cp examples/live/home2.en build/new.en
mv build/new.en build/home.en
curl -s http://127.0.0.1:8080/second
```

The first GET advances the counter to one. With no intervening GET, the new version migrates one to ten and serves fifteen. HEAD does not advance state. A trial request to `/` must succeed before the program is installed. The controller discards the trial's proposed state. Only a completed response commits a real request's new value. The same loopback listener stays open throughout.

The [live server](../tools/live-web.en) uses one connection per request and an isolated native call per response. It is designed for development. Use [the standalone server](../examples/web.en) for keep-alive and pipelining. The live route has an 8 KiB response bound and a 4,096-byte path bound. The only persistent state in this interface is the version and a signed 64-bit value.

## Trust and cleanup

Use a trusted local source directory, work directory and compiler. An ordinary byte comparison detects changed images between ticks. It cannot protect a hostile filesystem racing the subsequent executable launch. State is process-local and disappears on restart. Staging leaves private source and program files in the work directory for diagnosis. Delete that private directory after the controller exits if the files are no longer needed.

Run `make test-live` for rollback, migration, typed evaluation, output framing, stale image and tampering cases.
