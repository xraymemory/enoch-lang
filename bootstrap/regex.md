# Bootstrap byte regular expressions

`Ђ "regex.en"` provides two pure functions. `bootRegex(pattern s)Outcome` compiles the **contents** of a literal, without delimiters. On success `data` is the DFA and `error` is empty. On failure `data` is empty and `error` is a diagnostic. `bootMatch(table s,text s)b` consumes the DFA, not the pattern. Matching is over the whole input, including embedded zero bytes. It does not search for substrings, decode UTF-8, or report captures.

## Supported source

This is a bounded byte-oriented subset of Perl-style patterns, not a general Unicode regular-expression implementation.

- ASCII literals, concatenation, `|`, grouping `(...)` or `(?:...)`, empty groups and empty alternatives. A dot matches any byte except LF.
- Inclusive byte classes and ranges, including `[^...]`, a literal leading `]` and a literal trailing `-`. Range endpoints must each be a single byte.
- Escaped ASCII punctuation, `\a \f \n \r \t \v`, `\xHH`, and up to three octal digits (at least two unless the first is `0`). Escaped values must fit in one byte. Use `\xff`, not a raw non-ASCII character, to specify byte 255.
- `\d \w \s` and `\D \W \S`, including in classes. Word characters are ASCII letters, digits and underscore. Whitespace means space, tab, LF, FF and CR; it does not include vertical tab.
- One postfix `?`, `*`, `+`, `{n}`, `{m,}` or `{m,n}` per atom. Decimal counts have no leading zeros except zero itself.

Unsupported constructs produce errors, including bare `^` or `$`, word-boundary and other assertions, flags, lazy suffixes, named groups, POSIX classes, Unicode properties, raw non-ASCII pattern bytes, `\Q...\E`, `\x{...}`, backreferences and unescaped literal braces. Escape metacharacters to match them literally. Inputs to the matcher, unlike patterns, may contain any bytes.

## Construction and limits

`regexatom.en` reads predicates as lists of inclusive ranges. `regexparse.en` emits Thompson fragments with relative jumps. `regex.en` computes epsilon closure with a visited set to handle nullable cycles. The byte positions in a sorted closure identify a DFA state; an extra instruction position marks acceptance. Predicates are constant between neighboring range boundaries, so the compiler only computes one destination per interval.

The compiler rejects sources over 8192 bytes, more than 128 recursive group/alternation levels, classes exceeding 256 range pairs after escape expansion, counts or nested count products over 1000, expanded programs over 255 instructions, and DFAs over 1024 states. There is also a work budget of 2,000,000: each computed interval costs one plus the program length, predicate byte count and current DFA state count. These limits are intentionally stricter than the seed's. No partial table is returned.

The initial state is 0, and state 1 is an explicit nonaccepting sink. Row `k` starts at byte `513*k`. Byte 0 of the row is 0 or 1 for acceptance; input byte `c` uses the little-endian unsigned 16-bit destination at row offset `1+2*c`. The matcher rejects malformed table lengths and out-of-range destinations along the path. The table is an internal compiler representation, not an authenticated input format.

Run `bin/enochc verify bootstrap/regex.en` for safety, termination, the stated contracts (including table size and range membership) and the closed regression tests. These are not a formal equivalence proof against the seed's regular-expression dialect.
