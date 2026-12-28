# Enoch for Visual Studio Code

[Enoch](https://github.com/xraymemory/enoch-lang) is a programming language written in spells and checked by proof.

- **Type a name, get a glyph.** `post` completes to `§` and `for` to `ტ`.
- **See failed proofs where they happen**, with inputs that break them when the solver finds some.
- **Hover** for a glyph's meaning or a function's contract, and jump to definitions.
- **Run** the open file with the play button.

Install Enoch first, with `brew install xraymemory/enoch/enoch` or from the [releases](https://github.com/xraymemory/homebrew-enoch/releases/latest). If the tools are in an unusual place, set `enoch.toolsDirectory`.

Proofs run when you open or save a file. Checking a program runs its compile-time tests, so the extension only works in workspaces you trust.
