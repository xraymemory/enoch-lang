# Enoch bootstrap seeds

These are native **Enoch-built compiler executables**, not foreign-language compilers or scripts. A fresh checkout selects one by host architecture, verifies the matching SHA-256 file, then uses it to build the Enoch controller and the first compiler generation. Once installed, `bin/enochc` is the default seed. `make rebootstrap SEED=/absolute/path/to/enochc` accepts a separately trusted compatible compiler.

Recreate any seed from the repository root, for example:

```sh
mkdir -p build
bin/enochc build bootstrap/main.en --target linux-amd64 -o build/new-seed
cmp build/new-seed bootstrap/seeds/enochc-linux-amd64
```

The hashes detect damage, not malicious replacement of the seed and manifest together. The seed, solver, compiler implementation and OS remain trust assumptions. After a source change, expect a different image. Require matching successive builds, rerun the native tests and check the result on its target **before** publishing new seeds. A normal build never rewrites these files. See [the bootstrap procedure](../../docs/BOOTSTRAP.md).
