# Project checks

A project can enforce its own rules on the fully expanded program. A checker sees the source tree, inferred types and resolved bindings. It can return a diagnostic. It has no operation for changing the tree, suppressing a proof obligation or adding a trusted fact.

The design draws on [FTLC's compiler extensions](https://github.com/rysana-os/ftlc). Enoch separates code generation in [macros](MACROS.md) from inspection in plugins. Both are ordinary Enoch source programs subject to proof and effect checking. Plugins run through the bounded evaluator. There is no shared-library ABI.

## A small rule

Save a file named `integer-output.en` in the same directory as this program, or use the [complete example](../examples/plugins/main.en).

```enoch
ҩ "integer-output.en"
►() § ●==0 ♪ 42{★(6×7)}
```

Here is a checker that accepts only integer arguments to `print`. The [tested version](../examples/plugins/integer-output.en) also checks the binding map and has closed tests for malformed annotations.

```enoch
Ђ "std/syntax"

○ inspect(tree Syntax,types []ß,bindings []ი)ß
 §●==""||●=="invalid annotations"||●=="only integer output is permitted"
{
 n←λtree.nodes
 △¬tree.ok||λtypes!=n||λbindings!=n{→ "invalid annotations"}
 ტ j,node ε tree.nodes{
  △ node.kind=="call"&&node.text=="print"{
   △ bindings[j]!= -1||λnode.args!=1{→ "invalid annotations"}
   item←node.args[0]
   △ item<0||item>=j{→ "invalid annotations"}
   △ types[item]!="i"{→ "only integer output is permitted"}
  }
 }
 ""
}

Ж rejectedText{
 leaf←Node("s","hello",0,║(ი))
 nodes←ΨΨ║(Node)leaf Node("call","print",0,Ψ║(ი)0)
 tree←Syntax(■,"",nodes,1)
 ✔ inspect(tree,ΨΨ║(ß)"s""i",ΨΨ║(ი)-1-1)=="only integer output is permitted"
}
```

```sh
bin/enoch run examples/plugins/main.en
bin/enoch expand examples/plugins/composed.en
bin/enoch verify examples/plugins/composed.en -o build/plugins.smt2
bin/enoch-replay build/plugins.smt2
bin/enoch run tests/plugins.en ./bin/enochc
```

## Rules

1. Use up to 32 distinct, relative `.en` paths in the root file. A duplicate, self-reference, standard module path or directive in a dependency fails. Inline programs, live snapshots and REPL cells cannot add plugins.
2. Resolve and check the application, including all generated declarations. Keep the directives out of the tree presented to the checker. `expand` preserves the directives when printing the checked program.
3. Verify each plugin and its tests independently. The entry point must be a `pure` ordinary function with no preconditions and the exact signature above. It cannot invoke the OS or run another macro expansion.
4. Run the checkers in source order. The three vectors use original node IDs. An empty string accepts this rule. A nonempty string rejects the entire program. NUL, replies over 4,000 bytes, invalid syntax, excessive evaluation and failed tests are errors. The application has a 262,144-node limit in this mode and the evaluator has 200 million fuel units per check.
5. Continue with the full [source and machine gates](VERIFICATION.md). Every source proof export includes the macro and plugin contexts preceding the application. A replay covers the solver requests. To exercise the transformations and concrete tests, invoke the compiler on the original files.

The [implementation](../bootstrap/plugin.en) is the authority on the entry point and budgets. The [no-host example](../examples/plugins/no-host.en) rejects all calls named `host` or `capture`. A project that also wants to forbid file or network access must cover those distinct effects.
