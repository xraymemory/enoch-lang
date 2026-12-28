# Enoch for Apple Silicon

Keep `bin` and `libexec` together. Run these commands inside the extracted directory. The portable archive includes the Z3 proof solver and its license. The Homebrew version uses its Z3 dependency.

~~~sh
shasum -a 256 -c SHA256SUMS
export PATH="$PWD/bin:$PATH"
enoch run examples/hello.en
enochscript -i '§●==0;♪55;★※☴²↑6'
enoch-doc jsonLoads --verified
~~~

The first program prints `Hello, world!`. The script composes map, square and sum to print 55.

## Build a program

Save this as `total.en` in any directory.

~~~enoch
○ total(x,y) §●==x+y{x+y}

►() §●==0 ♪ 42{
 ★total(19,23)
}

Ж example{✔ total(19,23)==42}
~~~

~~~sh
enoch test total.en
enoch build total.en -o total
./total
~~~

The resulting executable needs neither the compiler nor Z3. Programs that explicitly ask for solver, compiler or external process services still need those tools.

## Further reading

* [Source verification](docs/VERIFICATION.md)
* [The language](docs/SPEC.md)
* [Live programs](docs/LIVE.md)
* [Token measurements](docs/SPELLS.md)
* [Native libraries](docs/LIBRARIES.md)

These binaries use local ad hoc signatures. Check the archive checksum against a trusted copy before running the tools. A code signature or a passing proof cannot authenticate an untrusted package.
