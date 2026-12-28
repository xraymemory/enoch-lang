# Working in Enoch: a guide for agents

Enoch code is written in spells, and only in spells. Each glyph has a name, such as `post` for `§`, but the compiler rejects a program that writes the name. The error tells you which glyph to use. In a source checkout, run the tools as `bin/enoch` and `bin/enoch-quest`.

## Glyphs you need first

| Spell | Name | Spell | Name | Spell | Name |
| :---: | --- | :---: | --- | :---: | --- |
| `►` | `main` | `△` `▽` | `if` `else` | `ი` | `i`, a 64-bit integer |
| `○` | `pure` | `ტ` `ε` | `for` `in` | `β` | `b`, a boolean |
| `☆` | `spec` | `→` | `return` | `ß` | `s`, a byte string |
| `†` | `pre` | `←` | `=` (assign) | `║` | `vec` |
| `§` | `post` | `¶` | `inv` | `Ψ` | `push` |
| `●` | `result` | `▼` | `dec` | `λ` | `len` |
| `Ж` | `test` | `✔` | `assert` | `∀` `Э` | `all` `any` |
| `¿` | `quest` | `ξ` | `todo` | `★` | `print` |

`enoch spells` prints the full table. Untyped parameters and results are integers.

## Rules that trip people up

- Every function needs a postcondition about its result. A `spec` is the exception: its body is its meaning.
- Integers wrap at 64 bits. If a claim fails near the limits, bound the inputs with `†`.
- A loop knows only its invariants. State with `¶` everything the code after the loop relies on. A loop over a condition also needs a measure with `▼`.
- In `ტ k,x ε v`, only the index `k` can be used in the invariant.
- Prove an index is in range before using it, including inside an invariant.
- Prefix spells need no parentheses for simple arguments: `★x`, `λv`. Write `★(x+1)` for an expression.
- Contracts can call only specs and pure builtins.
- Mutual recursion is not supported.

## The loop

```sh
enoch check FILE                 # prove the file and run its tests
enoch-quest check FILE           # the same, but report every failure as JSON
enoch-quest check FILE --since OLD  # prove only what changed
enoch-quest wraps FILE           # find arithmetic that can overflow
enoch inspect FILE --symbol NAME # signature, contract and source as JSON
enoch run FILE
enoch-doc NAME                   # find a library function
```

Prefer `enoch-quest check` while working. Each failure has a `kind`. For a `counterexample`, read `when` and either fix the code or strengthen a precondition or invariant. Do not weaken a contract to make a proof pass unless whoever wrote it agrees.

## Filling a quest

```sh
enoch-quest next PLAN AGENT                      # claim one
enoch-quest brief PLAN QUEST > brief.en          # read only this
enoch-quest fill PLAN QUEST=answer.body --in-place --by AGENT
```

On a team with a hub, add `--hub ADDRESS --team KEY_FILE` to `next`, and use `offer` in place of `fill`. If your client supports MCP, `enoch-mcp` gives you these commands as tools.

Reply with one `{ ... }` block and nothing else. Stay within any terms after `¿`, such as `¿(size 60, may none)`. You cannot change the contract. If it is wrong, or you need a helper function, release the claim and tell the planner.

## Planning for other agents

1. Write the contracts and `main`, with `¿` for each body. Use `ξ` for features that can wait.
2. Run `enoch-quest check`. It proves that the parts will fit together.
3. Run `enoch-quest trick PLAN QUEST` on each one. If `{0}` passes, the contract probably says too little.
4. After edits, run `enoch-quest pact OLD NEW` to see whether you changed anything that others rely on.

## Changing this repository

- Keep comments in English and everything else in spells.
- Run `make pack` after editing a file in `examples/`. It removes comments, so put notes in [examples/README.md](examples/README.md).
- Run `make test-quest` for the quest tool and `make test` for the main suite. A change to `bootstrap/` needs `make rebootstrap`, which takes several minutes.
- [QUESTS.md](docs/QUESTS.md), [SPEC.md](docs/SPEC.md) and [VERIFICATION.md](docs/VERIFICATION.md) have the details.
