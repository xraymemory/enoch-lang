# Spells and token counts

Enoch has one written form. Every keyword, type and built-in function is a glyph:

```enoch
§●==0;♪55
★※☴²↑6
```

`§` states a contract, `●` is the result and `♪` declares an output. Read the second line from right to left.

| Expression | Meaning |
| --- | --- |
| `↑6` | The integers 0 through 5 |
| `²` | The square function, passed as a value |
| `☴²↑6` | Square each integer |
| `※☴²↑6` | Add the squares |
| `★※☴²↑6` | Print the sum |

A prefix glyph takes a fixed number of arguments, so it needs no parentheses. `★(x+1)` prints a sum, because an explicit list wins. Before an array argument, leave a space: `Ωadd 0 [1,2]`.

Each glyph has a name, such as `post` for `§`. The names appear in documentation, error messages and `enoch spells`. They are not a way to write programs. A source that uses one is rejected:

```text
hello.en: write § instead of post at byte 7
```

A name with arguments, such as `find`, can still be used for your own field or variable, because no call follows it.

Glyphs also have a second form in the [alchemical alphabet](https://en.wikipedia.org/wiki/Alchemical_Symbols_(Unicode_block)). `enoch alchemy FILE` and `enoch spell FILE` convert between the two. `enoch spells --json` prints the whole table.

## Token counts

Every compact glyph is one token in `o200k_base`. In the older `cl100k_base`, 60 of them take more than one. The [rank table](spell-ranks.tsv) lists each, with -1 where it is not a single token. `★※☴²↑6` is 6 tokens in both. The alchemical form costs two to three times as much.

[The token tool](../tools/tokens.en) counts tokens and packs a file. It is an Enoch program and needs no tokenizer package.

```sh
bin/enoch-tokens count o200k_base examples/web.en
bin/enoch-tokens compare o200k_base examples/compose.en
bin/enoch-tokens pack o200k_base program.en -o packed.en
bin/enoch-tokens ids o200k_base examples/hello.en
bin/enoch-tokens check o200k_base
```

Packing removes comments, spare white space and unneeded parentheses, one call at a time. It keeps an edit only if the count drops, or if it stays the same and gives a line break. Then it checks that the program has the same tokens as before. The [integration test](../tests/token-cost.en) also checks that packed programs compile to identical executables.

| File | Readable o200k | Packed o200k | Readable cl100k | Packed cl100k |
| --- | ---: | ---: | ---: | ---: |
| Hello | 21 | 20 | 22 | 21 |
| Composition | 188 | 170 | 200 | 185 |
| Web server | 464 | 462 | 477 | 478 |
| Parallel work | 253 | 226 | 284 | 249 |
| Actor router | 531 | 476 | 545 | 483 |
| Website | 1061 | 983 | 1098 | 1013 |
| Game of Life | 690 | 585 | 729 | 611 |

These files were packed for `o200k_base`. Across 90 programs in `examples/`, packing took the total from 31,563 to 28,391 tokens, or 10% less. Part of that is comments, which now live in the [example index](../examples/README.md). Counts leave out chat wrappers and tool schemas, and other tokenizers will differ.

Run `make pack` after editing an example. `make check-pack` fails if one is out of date.

## Rank files

A model name selects the usual `TIKTOKEN_CACHE_DIR`, `DATA_GYM_CACHE_DIR` or `$TMPDIR/data-gym-cache` location. You can instead give the path of a local [o200k_base.tiktoken](https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken) or [cl100k_base.tiktoken](https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken) file. For Make, set `O200K` and `CL100K`. The tool checks the file's SHA-256 and makes no network requests.

`count` accepts 1 MiB, `pack` and `compare` 16,384 bytes, and `ids` 8,192 bytes. The [scanner](../tools/tokenpieces.en) follows [the published patterns](https://github.com/openai/tiktoken/blob/main/tiktoken_ext/openai_public.py) with Unicode 17 categories, and the [merger](../tools/tokenmerge.en) applies the ranks.
