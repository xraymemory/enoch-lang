# BZip2 block-size experiment

[blocks.tsv](blocks.tsv) records one run per input and block size on Apple Silicon. [The Enoch driver](blocks.en) times compression including validation with the Enoch block decoder. File reading and optional saving are outside the interval. Peak resident bytes include the original file in memory. Each combination ran in a new process. An independent system BZip2 utility decoded all 18 streams to exactly the original bytes.

The smaller blocks use less temporary space and give the transform less context. For the 2,229,248-byte compiler image, 4 KiB blocks used 7,159,808 resident bytes and produced 705,577 compressed bytes. The default 8 KiB blocks used 9,207,808 resident bytes and produced 624,388 compressed bytes. The largest supported size, 32 KiB, used 23,314,432 resident bytes and produced 532,032 bytes.

```sh
mkdir -p build/compression
bin/enoch build bench/compression/blocks.en -o build/compression/blocks
for n in 1024 2048 4096 8192 16384 32768
do
  build/compression/blocks bin/enochc "$n" "build/compression/test-$n.bz2"
  bzip2 -dc "build/compression/test-$n.bz2" > build/compression/roundtrip
  cmp bin/enochc build/compression/roundtrip
done
```

Omit the final file argument to benchmark without writing any output. The external decoder and `cmp` are cross-checks. The Enoch library includes its own encoder and decoder.

The measurements are tied to these source and executable SHA-256 values. They will change with the checkout, available CPU and memory pressure.

| Input | SHA-256 |
| --- | --- |
| `bootstrap/syscode.en` | `9b6f92f4b5155d91a2375ebdf8dc36ea55e4ab40d56ef3180195271ca47ff5ec` |
| `bootstrap/certabitable.en` | `8f912111d00c3191930ebb03cf512582ba924a2d729dfd84e00ef93a99c4a3a4` |
| `bin/enochc` | `6cdddb7856bb5f2c05cfba8378dda222200b3cd1b919a9a54d386bd97ef421d2` |
