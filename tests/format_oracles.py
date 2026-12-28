#!/usr/bin/env python3
"""Independent oracles for the native parsing and authoring modules."""
import configparser
import io
import difflib
import fnmatch
import random
import shlex
from xml.sax import saxutils
from xml.etree import ElementTree as ET

import text_oracles as suite
from text_oracles import agent, built, cases, check, inp


def shell():
    rng = random.Random(2049)
    atoms = ["a", "b", "Z", "1", " ", "'", '"', "\\", "&&", ";", "$", "#", "\t", "\n", "猫", ""]
    with agent("shlex") as call:
        for _ in cases(1000):
            x = "".join(rng.choices(atoms, k=rng.randrange(30)))
            check(("quote", x), call("shlexQuote", x), shlex.quote(x))
            for comments in [False, True]:
                try:
                    want = shlex.split(x, comments=comments)
                except ValueError:
                    want = None
                got = call("shlexSplit", x, comments)
                check(("split", x, comments), got["words"] if got["ok"] else None, want)
            words = rng.choices(atoms, k=rng.randrange(12))
            quoted = built(call("shlexJoin", words)).decode()
            check(("join", words), quoted, shlex.join(words))
            check(("round trip", words), call("shlexSplit", quoted, False)["words"], words)


def globs():
    rng = random.Random(27)
    names = [".", "foo.py", "foo/cat.py", "α猫", "a", "b", "-", "]", "x/y", "*/", ""]
    atoms = ["a", "b", "-", "*", "?", ".", "/", "[a-z]", "[!a-z]", "[a-c-]", "[]]", "[!]]",
             "[", "\\", "[z-a]", "[!-]", "[*]", "[?]", "[α-ω]", "猫"]
    with agent("fnmatch") as call:
        for _ in cases(1500):
            pattern = "".join(rng.choices(atoms, k=rng.randrange(8)))
            x = rng.choice(names + ["".join(rng.choices("ab.-/*[α猫", k=rng.randrange(7)))])
            check((x, pattern), call("fnmatchCase", x, pattern), fnmatch.fnmatchcase(x, pattern))
            actual = call("fnmatchBytes", inp(x.encode()), inp(pattern.encode()))
            check(("byte glob", x, pattern), actual, fnmatch.fnmatchcase(x.encode(), pattern.encode()))
        for _ in cases(100):
            pattern = "".join(rng.choices(atoms, k=rng.randrange(4)))
            check(("filter", pattern), call("fnmatchFilter", names, pattern), fnmatch.filter(names, pattern))
            check(("negative", pattern), call("fnmatchFilterFalse", names, pattern),
                  [x for x in names if not fnmatch.fnmatchcase(x, pattern)])


def markup():
    rng = random.Random(151)
    with agent("markup") as call:
        for _ in cases(500):
            x = "".join(rng.choices(["<&>", "&lt;", "&amp;", "α", "猫", '"', "'", "\t", "\n", " "],
                                    k=rng.randrange(18)))
            escaped = call("markupEscape", x)
            check(("escape", x), escaped, saxutils.escape(x))
            check(("unescape", x), built(call("markupUnescape", x)).decode(), saxutils.unescape(x))
            check(("attribute", x), call("markupQuoteAttr", x), saxutils.quoteattr(x))
            element = built(call("markupElement", "note", [{"name": "item", "value": x}], x))
            node = ET.fromstring(element)
            check(("element", x), (node.tag, node.get("item"), node.text or ""), ("note", x, x))


def differences():
    rng = random.Random(841)
    pairs = []
    for _ in cases(180):
        a = rng.choices(["A\n", "B\n", "C\n", "D\n", "猫\n"], k=rng.randrange(14))
        b = rng.choices(["A\n", "B\n", "C\n", "D\n", "猫\n"], k=rng.randrange(14))
        pairs.append((a, b))
    with agent("difflibbase") as call:
        for a, b in pairs:
            matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
            match = call("diffLongestMatch", a, b)
            check(("longest", a, b), (match["a"], match["b"], match["size"]), matcher.find_longest_match())
            blocks = call("diffMatchingBlocks", a, b)
            check(("blocks", a, b), [(r["a"], r["b"], r["size"]) for r in blocks],
                  matcher.get_matching_blocks())
            ops = call("diffOpcodes", a, b)
            check(("ops", a, b), [(r["tag"], r["i1"], r["i2"], r["j1"], r["j2"]) for r in ops],
                  matcher.get_opcodes())
            ratio = call("diffRatio", a, b)
            check(("ratio", a, b), ratio["numerator"] / ratio["denominator"], matcher.ratio())
    with agent("difflib") as call:
        for a, b in pairs:
            context = rng.randrange(5)
            actual = built(call("diffUnified", a, b, "before", "after", context)).decode()
            expected = "".join(difflib.unified_diff(a, b, "before", "after", n=context))
            check(("unified", a, b, context), actual, expected)
    with agent("difflibdistance") as call:
        for _ in cases(300):
            a = "".join(rng.choices("ab猫💡cd", k=rng.randrange(19)))
            b = "".join(rng.choices("ac猫💡ef", k=rng.randrange(19)))
            matrix = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
            for i in range(len(a) + 1):
                for j in range(len(b) + 1):
                    if i == 0 or j == 0:
                        matrix[i][j] = i + j
                    elif a[i-1] == b[j-1]:
                        matrix[i][j] = matrix[i-1][j-1]
                    else:
                        matrix[i][j] = 1 + min(matrix[i-1][j], matrix[i][j-1], matrix[i-1][j-1])
            check(("edit distance", a, b), call("diffDistance", a, b), matrix[-1][-1])


def configuration():
    rng = random.Random(377)
    with agent("configbase") as parse, agent("config") as query:
        for _ in cases(120):
            number = rng.randrange(-200000, 200000)
            switch = rng.choice(["on", "OFF", "1", "True", "yes", "no", "0"])
            section = rng.choice(["Project", "development", "Testing", "server 2"])
            eol = rng.choice(["\n", "\r\n"])
            root = rng.choice(["/data", "/srv/tools", "/tmp/work", "C:/Program Files/"])
            src = eol.join(["; sample", "[DEFAULT]", "Home = " + root,
                            "Target: %(home)s/scripts", "", f"[{section}]",
                            f"count={number}", "enabled=" + switch, "Rate = 75%%",
                            "Notes: hello there", "  and another", "", "  another line", "",
                            "[empty section]", ""])
            expected = configparser.ConfigParser()
            expected.read_string(src)
            got = parse("configParse", src)
            check(("valid", src), got["ok"], True)
            check(("sections", src), got["sections"], expected.sections())
            for key in ("Home", "target", "Enabled", "Rate", "notes"):
                val = built(query("configGet", got, section, key)).decode()
                check(("interpolated", src, key), val, expected.get(section, key))
                raw_value = built(parse("configRaw", got, section, key)).decode()
                check(("raw", src, key), raw_value, expected.get(section, key, raw=True))
            actual_bool = query("configGetBool", got, section, "enabled")
            actual_int = query("configGetInt", got, section, "count")
            check(("bool", switch), actual_bool, {"ok": True, "value": expected.getboolean(section, "enabled")})
            check(("int", number), actual_int, {"ok": True, "value": expected.getint(section, "count")})
            stream = io.StringIO()
            expected.write(stream)
            check(("write", src), built(query("configWrite", got)).decode(), stream.getvalue())
        for malformed in ["a=1", "[a]\n[a]", "[a]\nx=y\nX=z", "[a]\nundef"]:
            check(("malformed", malformed), parse("configParse", malformed)["ok"], False)
        for refs in ["loop=%(loop)s", "loop=%(missing)s", "loop=100%", "loop=%(x)d"]:
            doc = parse("configParse", "[s]\n" + refs)
            check(("bad interpolation", refs), query("configGet", doc, "s", "loop")["ok"], False)


if __name__ == "__main__":
    for group in [shell, globs, markup, differences, configuration]:
        if suite.args.only and group.__name__ not in suite.args.only:
            continue
        before = suite.comparisons
        group()
        print(f"ok {group.__name__} ({suite.comparisons-before:,} comparisons)", flush=True)
    print(f"ok {suite.comparisons:,} authoring comparisons")

