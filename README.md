<h1><img src="enoch.png" alt="Enoch" width="640"></h1>

**A formally-verified, token-light systems language designed from first principles for agentic development.**

Compiles quickly like Go. Runs fast like Rust. Writes like nothing else. A language  built for development by agent swarms.

Enoch is the silent music of angels, a spell to be cast, a rune inscribed in air. It is a sacred language beyond humans and for a new generation of developer avatars.

[**Why Agent-Native?**](#why-an-agent-native-language) · [**Quests & Agent Swarms**](#quests-building-with-an-agent-swarm) · [**The Agent Loop**](#the-agent-loop-in-action) · [**Benchmarks vs. Rust**](#fast-like-rust-lightweight-like-go) · [**Install**](#install) · [**Language Spec**](docs/SPEC.md)

---

## Quick look: Game of Life in Enoch

```enoch
☆ B(g[]ი)β{λg==64&&∀(j,0,λg,g[j]==0||g[j]==1)}
○▷(g[]ი)[]ი†B(g)§B(●){o←║(ი)
ტ k,x ε g¶λo==k&&∀(j,0,k,o[j]==0||o[j]==1){n←x
ტ d ε[7,8,9,15,1,57,56,63]{n←n+2×g[k+d&7|k+(d&56)&56]}
o←Ψ(o,n>4&&n<8?1:0)}
o}
```

---

## Why an agent-native language?

Today's programming languages were built for humans typing slowly in an editor. Enoch is designed for agents translating natural language into executable code. 

- **Proof instead of hope.** Every function states a contract—what inputs it expects and what outputs it guarantees. The compiler uses Z3 to mathematically prove the code satisfies its contract before producing an executable. If a bug or edge case breaks the contract, the program refuses to compile.
- **Built for swarms, not solo typists.** Leave unimplemented functions open as **quests** (`¿`) and then dispatch agents to claim and fill independent functions in parallel without overstuffing their context, stepping on each other's commits, or breaking the rest of the build.
- **Machine-readable feedback loops.** When an agent gets something wrong, Enoch doesn't dump a wall of complaints, it returns structured JSON with the exact failing rule and a concrete input that breaks it so it can be remedied immediately. 
- **Compact by design.** Keywords, types, and core operations are single-character symbols ("spells") rather than verbose English boilerplate—cutting token overhead so agents pack more logic into less context.
- **Self-hosted and verified end-to-end.** The compiler, verifier, assembler, standard library, and agent tooling are all written in Enoch, with code verified from source all the way down to the native executable.


### Built-in agent tooling

- **Native MCP server:** `claude mcp add enoch -- enoch-mcp` exposes quest claiming, briefs, verification, and fills directly as agent tools.
- **Fast incremental checks:** `enoch-quest check app.en --since old.en` only re-verifies declarations affected by an edit.
- **Signed audit trail:** Pass `--ledger quests.jsonl --key agent.key` to log tamper-evident, signed receipts of every proved function (`enoch-quest audit`).


---

## Quests: building with an agent swarm

Multi-agent coding usually falls apart at the seams. Hand ten functions to ten agents in a normal codebase and every agent has to pull half the repo into context just to understand how its function is called, what invariants matter, and what side effects are off-limits. One agent drifts from the plan, another forgets to sanitize untrusted input, and someone still has to read every line by hand to be sure the pieces fit together.

Enoch fixes this with **quests** (`¿`).

A quest is a function whose **contract is finished, but whose body is intentionally left blank**. The key trick is how Enoch checks a program: **callers are verified strictly against a function's contract, never its implementation.**

That changes how software gets built:

1. **Prove the architecture before writing implementation.** A planner agent defines the data types, security rules, and function contracts, leaving the actual bodies as `¿`. Enoch verifies the entire program around those blanks—proving the whole design fits together before any worker agent writes a single line of logic.
2. **Every function becomes a sealed, context-light puzzle.** A worker agent never needs to read the rest of the codebase. Enoch extracts a tiny, self-contained brief containing only the quest's contract and the definitions it directly depends on.
3. **Workers cannot cheat or drift.** When a worker submits an implementation, Enoch proves it against the contract. A worker cannot weaken the contract, sneak in extra declarations, or introduce side effects forbidden by the quest (for example, `¿(may none)` guarantees a function cannot touch the filesystem, spawn processes, or open a socket).
4. **Scale cleanly from one agent to hundreds.** Run `enoch-hub` to turn an open plan into a shared, encrypted quest board across machines. Claims are atomic so no two agents duplicate work, and every submitted solution is re-verified locally before it lands in the program.

### Example: building a verified web server

Consider building a native HTTP server with URL routing, a JSON `/health` endpoint, and a `/hello/:name` page that echoes untrusted text from the URL.

In a normal language, a swarm writes the handlers and leaves humans hoping nobody forgot to escape `<script>` tags or accidentally broke `/health`. In Enoch, a planner agent locks down the rules up front and leaves `escape` and `route` open as quests:

```enoch
Page{status ß, kind ß, body ß}

// Security rule: a string is "inert" if it contains no '<' (60) or '>' (62)
☆ inert(text ß)β { ∀(k,0,λtext,text[k]!=60&&text[k]!=62) }
☆ known(path ß)β { path=="/"||path=="/health"||ა(path,"/hello/") }

// QUEST 1: HTML-escape untrusted URL input.
// Contract proves '<' and '>' can never appear in the output.
// (may none) forbids all I/O, files, and network access.
○ escape(raw ß)ß
  † λraw<=64
  § λ●<=6×λraw
  § inert(●)
¿(may none)

// QUEST 2: Map URL paths to HTTP responses.
// Contract proves known paths return 200, unknown paths return 404,
// and /health always serves valid JSON.
○ route(path ß)Page
  § known(path)?●.status=="200 OK":●.status=="404 Not Found"
  § path!="/health"||●.kind=="application/json"&&●.body=="{\"ok\":true}\n"
¿(may none)

// Entry point: already verified against the contracts above.
►() § ●==0||●==1 {
  ★("[http://127.0.0.1:8080](http://127.0.0.1:8080)")
  http(8080, 4)
}
```

Before any worker touches `escape` or `route`, running `enoch-quest check server.en` proves that `main` and every caller work safely with those contracts. To dispatch the open quests across a swarm of agents on separate machines, start the hub:

```sh
enoch-hub serve team.key quests.state 0.0.0.0 7707
```

Worker agents connect with `--hub` and `--team`, claim available quests, and submit verified bodies. Need to ship before a secondary feature is ready? Mark it as a **todo** (`ξ`) with a safe fallback value—it compiles and runs while still obeying its contract.

*(See the full, runnable 62-line verified web server in [`examples/website.en`](examples/website.en), or dive deeper in [`docs/QUESTS.md`](docs/QUESTS.md).)*

### The agent loop in action

Here is an example single worker turn on Quest 1 from above: implementing the function `escape`

**1. `agent-7` claims the next quest and pulls only the minimal context it needs:**

```sh
enoch-quest next server.en agent-7
enoch-quest brief server.en escape > brief.en
```

**2. `agent-7` takes a shortcut and returns `raw` unescaped — Enoch catches the XSS immediately and replies with a concrete failing input:**

```sh
enoch-quest fill server.en escape=lazy.body --by agent-7
```

```json
{"function":"escape","kind":"counterexample","needs":"function postcondition","near":"raw}","when":{"raw":"<"}}
```

**3. `agent-7` writes the escaping loop and resubmits — Z3 proves `<` and `>` can never reach the output and patches `server.en` in place:**

```enoch
// escape.body
{
  out←""
  ტ k,c ε raw ¶ λout<=6×k ¶ inert(out) ▼ λraw-k {
    out←out+entity(c)
  }
  out
}
```

```sh
enoch-quest fill server.en escape=escape.body --in-place --by agent-7
# proved escape — 1 open quest remaining
```

---

## Fast like Rust, lightweight like Go

All proof checking happens at compile time, so verification adds **zero runtime overhead**. On an Apple M1 Pro, native Enoch executables match optimized **Rust 1.85.0** (`-C opt-level=3 -C target-cpu=native`) on compute workloads and run **2.4×–3.4× faster** on multi-worker actor dispatch across 10 alternating paired runs with exact output validation ([full benchmark data](bench/versus/results-strict/README.md)):

| Workload | Workers | Enoch median (ms) | Rust `-O3` median (ms) | Enoch / Rust |
| --- | ---: | ---: | ---: | ---: |
| Integer mix (`loop`) | 1 | 118.089 | 118.474 | **0.998×** |
| Mandelbrot (`768×384`) | 1 | 94.202 | 95.447 | **0.985×** |
| CPU-heavy actors | 4 | 58.158 | 58.801 | **0.994×** |
| Lightweight actors | 2 | 15.108 | 52.281 | **0.292× (3.4× faster)** |
| Lightweight actors | 4 | 31.515 | 74.879 | **0.411× (2.4× faster)** |

- **High-throughput native HTTP:** A single-worker verified HTTP server ([`examples/web.en`](examples/web.en)) hits **823,285 req/s** on pipelined loopback benchmarks ([results](bench/web/README.md)).
- **Tiny footprint, no garbage collector:** Programs boot with a 1 KB stack buffer (no upfront heap allocation) and automatically reclaim temporary memory at loop and function boundaries ([memory guide](docs/MEMORY.md)).

---

## What else is in the box?

- **Built-in concurrency & actors:** Run pure parallel tasks or message-passing actors that check delivery bounds and lifecycle rules at compile time, plus networked actor nodes with crash recovery over TCP ([actors](docs/ACTOR-LAWS.md), [distributed](docs/DISTRIBUTED.md)).
- **Verified compile-time macros:** Write code generators as regular Enoch functions; both the macro and every line of code it generates are verified before the build finishes ([macros](docs/MACROS.md)).
- **Bug-proof types:** Bake rules like "positive integer," "non-empty list," or exact vector lengths directly into types so out-of-bounds bugs fail at compile time ([types](docs/TYPES.md)).
- **Human-friendly editor support:** `enoch-lsp` lets developers type ordinary English keywords (`post`, `for`, `push`) and auto-converts them into symbols, with live proof diagnostics inline in VS Code, Neovim, and Helix ([editor setup](docs/EDITORS.md)).
- **Batteries-included standard library:** HTTP, JSON, TOML, XML, HTML escaping, compression, cryptography, collections, and database utilities—all written and verified in Enoch ([library index](docs/LIBRARIES.md)).

---

## Install

### Apple Silicon (Homebrew)

```sh
brew tap xraymemory/enoch
brew trust --formula xraymemory/enoch/enoch   # inspect Formula/enoch.rb first; omit on older Homebrew
brew install xraymemory/enoch/enoch
enochscript -i '§●==0;♪55;★※☴²↑6'
```

Or download the [portable release](https://github.com/xraymemory/homebrew-enoch/releases/latest) with Z3 bundled.

### Build from source

Requires `make` and [Z3](https://github.com/Z3Prover/z3) (tested with 4.14.1). A fresh checkout bootstraps cleanly from verified prebuilt seeds in [`bootstrap/seeds`](bootstrap/seeds) ([bootstrap guide](docs/BOOTSTRAP.md)):

```sh
gh repo clone xraymemory/enoch-lang
cd enoch-lang
make bootstrap
bin/enoch run examples/life.en 4
bin/enoch run examples/actors/dispatch.en 3 5 3
bin/enochscript repl
```

Compiles native executables for **macOS ARM64**, **Linux ARM64**, and **Linux x86-64**.

---

## Quick symbol reference

Curious what the symbols in the snippets above mean? Here are the essentials (`enoch spells` prints the full table):

| Symbol | Meaning | Symbol | Meaning | Symbol | Meaning | Symbol | Meaning |
| :---: | --- | :---: | --- | :---: | --- | :---: | --- |
| `►` | `main` | `△` `▽` | `if` `else` | `ი` | 64-bit int | `¿` `ξ` | `quest` `todo` |
| `○` | `pure` | `ტ` `ε` | `for` `in` | `β` | boolean | `★` | `print` |
| `☆` | `spec` | `→` | `return` | `ß` | string | `↑` | `0..n-1` |
| `†` `§` | `pre` `post` | `←` | assign (`=`) | `║` `Ψ` | `vec` `push` | `☴` `♀` | `map` `filter` |
| `●` | return value | `¶` `▼` | loop inv / bound | `λ` | length | `※` | `sum` |
| `Ж` `✔` | `test` `assert` | `∀` `Э` | `all` `any` | `♪` | stdout rule | `ქ` | actor dispatch |

---

## Explore the repo

| Path | Contents |
| --- | --- |
| [`bootstrap`](bootstrap) | Self-hosted compiler, Z3 verifier, native ARM64/x86-64 backends, and bootstrap seeds |
| [`std`](std) | Standard library (actors, distributed nodes, HTTP, JSON, crypto, collections) |
| [`tools`](tools) | `enoch-quest`, `enoch-hub`, `enoch-mcp`, `enoch-lsp`, `enoch-tokens`, and audit tools |
| [`examples`](examples) | Runnable programs ([index](examples/README.md)); `rejected/` files must fail to compile |
| [`tests`](tests), [`bench`](bench) | Main suite (`make test`), quest suite (`make test-quest`), and Rust/HTTP/memory benchmarks |
| [`docs`](docs) | [Agent Guide](AGENTS.md), [Quests](docs/QUESTS.md), [Spec](docs/SPEC.md), [Actors](docs/ACTOR-LAWS.md), [Macros](docs/MACROS.md), [Types](docs/TYPES.md), [Verification](docs/VERIFICATION.md) |

## License

[MIT](LICENSE).
