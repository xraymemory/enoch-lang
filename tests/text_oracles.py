#!/usr/bin/env python3
"""Deterministic differential tests. CPython is a test oracle only."""
from contextlib import contextmanager
from pathlib import Path
import argparse
import base64
import email.header
import io
import quopri
import tarfile
import html
import html.entities
import json
import random
import select
import string
import struct
import subprocess
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("compiler", nargs="?", type=Path, default=ROOT / "bin/enoch")
parser.add_argument("--quick", action="store_true", help="reduce each sample to 20 cases")
parser.add_argument("--only", nargs="+", help="select named groups")
args = parser.parse_args()
compiler = args.compiler.resolve()
comparisons = 0


@contextmanager
def agent(module):
    """One process per module, each reusing the same checked tree."""
    proc = subprocess.Popen(
        [compiler, "agent", f"std/py/{module}.en"], cwd=ROOT,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
    )

    def call(name, *values):
        row = {"op": "call", "name": name, "args": values}
        proc.stdin.write(json.dumps(row) + "\n")
        proc.stdin.flush()
        if not select.select([proc.stdout], [], [], 90)[0]:
            raise TimeoutError((module, name))
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError((module, proc.wait()))
        reply = json.loads(line)
        if not reply["ok"]:
            raise AssertionError((module, name, values, reply))
        return reply["value"]

    try:
        yield call
    finally:
        proc.stdin.close()
        try:
            code = proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            raise
        if code and sys.exc_info()[0] is None:
            raise RuntimeError((module, code))


def cases(n):
    return range(min(n, 20) if args.quick else n)


def check(label, actual, expected):
    global comparisons
    comparisons += 1
    if actual != expected:
        raise AssertionError((label, actual, expected))


def raw(data):
    return bytes.fromhex(data["$hex"]) if isinstance(data, dict) else data.encode()


def inp(data):
    return {"$hex": data.hex()}


def built(box):
    if not box["ok"]:
        raise AssertionError(box)
    return raw(box["value"])


def byte_methods():
    rng = random.Random(2301)

    def sample(n=25):
        return bytes(rng.choices(b"abcecDE\x00AAa012--\t. \r\n\xfe\xff", k=rng.randrange(n)))

    with agent("stringcase") as call:
        for x in [bytes(range(256))] + [sample() for _ in cases(200)]:
            for name in ("Upper", "Swapcase", "Capitalize", "Title"):
                got = raw(call("text" + name, inp(x)))
                check((name, x), got, getattr(x, name.lower())())
            check(("reverse", x), raw(call("textReverse", inp(x))), x[::-1])

    with agent("bytessearch") as call:
        for _ in cases(400):
            x, y = sample(), sample(4)
            lo, hi = rng.randint(-28, 28), rng.randint(-28, 28)
            for name in ("Find", "RFind", "Count"):
                got = call("text" + name + "Range", inp(x), inp(y), lo, hi)
                check((name, x, y, lo, hi), got, getattr(x, name.lower())(y, lo, hi))
            if y:
                for name in ("Partition", "RPartition"):
                    got = call("text" + name, inp(x), inp(y))
                    parts = tuple(raw(got[k]) for k in ("head", "sep", "tail"))
                    check((name, x, y), parts, getattr(x, name.lower())(y))

    with agent("bytestrim") as call:
        for _ in cases(200):
            x, y = sample(), sample(8)
            for name in ("LStrip", "RStrip", "Strip"):
                method = getattr(x, name.lower())
                check((name, x), raw(call("text" + name, inp(x))), method())
                check((name, x, y), raw(call("text" + name + "Set", inp(x), inp(y))), method(y))
            check(("compare", x, y), call("textCompare", inp(x), inp(y)), (x > y) - (x < y))

    with agent("bytesparts") as call:
        for _ in cases(300):
            x, y, limit = sample(), sample(4) or b"a", rng.randint(-2, 6)
            for name, method in (("Split", x.split), ("RSplit", x.rsplit),
                                 ("Words", x.split), ("RWords", x.rsplit)):
                sep = None if "Words" in name else y
                params = [inp(x)] + ([] if sep is None else [inp(y)]) + [limit]
                got = list(map(raw, call("text" + name, *params)))
                check((name, x, sep, limit), got, method(sep, limit))
            for keep in (True, False):
                got = list(map(raw, call("textSplitLines", inp(x), keep)))
                check(("splitlines", x, keep), got, x.splitlines(keep))

    with agent("bytespad") as call:
        for _ in cases(200):
            x, y, width = sample(), sample(2) or b" ", rng.randint(-4, 32)
            for name in ("LJust", "RJust", "Center"):
                got = raw(call("text" + name, inp(x), width, inp(y)))
                check((name, x, y, width), got, getattr(x, name.lower())(width, y))
            check(("zfill", x, width), raw(call("textZfill", inp(x), width)), x.zfill(width))

    with agent("bytesedit") as call:
        for _ in cases(120):
            x, y, z, limit = sample(), sample(3), sample(5), rng.randint(-3, 12)
            got = built(call("textReplace", inp(x), inp(y), inp(z), limit))
            check(("replace", x, y, z, limit), got, x.replace(y, z, limit))
            check(("tabs", x, limit), built(call("textExpandTabs", inp(x), limit)), x.expandtabs(limit))
            a, b = sample(5), sample(3)
            n = min(len(a), len(b))
            a, b = a[:n], b[:n]
            table = raw(call("textMakeTrans", inp(a), inp(b)))
            check(("maketrans", a, b), table, bytes.maketrans(a, b))
            got = raw(call("textTranslate", inp(x), inp(table), inp(z)))
            check(("translate", x, table, z), got, x.translate(table, z))

    with agent("byteshex") as call:
        for _ in cases(200):
            x, w = sample(), rng.randint(-5, 5)
            check(("hex", x), call("textHex", inp(x)), x.hex())
            check(("groups", x, w), built(call("textHexGroups", inp(x), ":", w)).decode(), x.hex(":", w))
            check(("unhex", x), built(call("textUnhex", x.hex())), x)
            check(("fromhex", x), built(call("textFromHex", x.hex(" ", 2))), x)


def wrapping():
    rng = random.Random(2301)
    with agent("textwrap") as call:
        for _ in cases(1200):
            x = "".join(rng.choices("abZc .-$23/--  \t\n\v\f\r", k=rng.randrange(35)))
            width = rng.randrange(1, 18)
            check(("wrap", x, width), call("textWrap", x, width)["lines"], textwrap.wrap(x, width))
            got = call("textWrapMode", x, width, False)["lines"]
            check(("no hyphens", x, width), got, textwrap.wrap(x, width, break_on_hyphens=False))
            check(("indent", x), built(call("textIndent", x, "> ", False)).decode(), textwrap.indent(x, "> "))
            # Python 3.14 extended dedent whitespace normalization.
            if sys.version_info >= (3, 14):
                check(("dedent", x), built(call("textDedent", x)).decode(), textwrap.dedent(x))
            width = max(3, width)
            got = built(call("textShorten", x, width, "...")).decode()
            check(("shorten", x, width), got, textwrap.shorten(x, width, placeholder="..."))


def formatting():
    rng = random.Random(2301)

    def compare(value, spec, got):
        try:
            expected = format(value, spec)
        except ValueError:
            expected = None
        check(("format", value, spec), got["value"] if got["ok"] else None, expected)

    with agent("textformat") as call:
        for _ in cases(1800):
            x = rng.choice([rng.randrange(-2**63, 2**63), 0, -1, -2**63, 2**63-1, 255, 10001])
            align = rng.choice(["", "<", ">", "^", "=", "0=", "*>", "0>", " <", "*^"])
            sign = rng.choice(["", "+", "-", " "])
            alt = rng.choice(["", "#"])
            width = rng.choice(["", "1", "10", "012", "08", "4", "064"])
            group = rng.choice(["", "_", "", ","])
            kind = rng.choice(["", "d", "x", "b", "X", "o"])
            fmt = align + sign + alt + width + group + kind
            compare(x, fmt, call("textFormatInt", x, fmt))
        for _ in cases(650):
            x = rng.choice(["cat", "猫犬", "🍱abc", "𝄞", "", "日本語"])
            align = rng.choice(["", "<", ">", "*^", "0>", "^", "-<", " >"])
            width = rng.choice(["", "1", "10", "05", "4"])
            fmt = align + width + rng.choice(["", ".1", ".0", ".3", ".12"]) + rng.choice(["s", ""])
            compare(x, fmt, call("textFormatString", x, fmt))

    with agent("stringtemplate") as call:
        values = {"foo": "One", "bar": "Two", "_": "_", "a": "A", "x": "X", "$": "$"}
        for _ in cases(500):
            src = "".join(rng.choices(["foo", "bar", "x", "A", "1", "$", "_", "{", "}", " ", "-"],
                                      k=rng.randrange(22)))
            t = string.Template(src)
            if sys.version_info >= (3, 11):
                check(("valid", src), call("textTemplateValid", src), t.is_valid())
                check(("ids", src), call("textTemplateIdentifiers", src), t.get_identifiers())
            for safe in (True, False):
                try:
                    expected = (t.safe_substitute if safe else t.substitute)(values)
                except (KeyError, ValueError):
                    expected = None
                got = call("textSubstitute", src, list(values), list(values.values()), safe)
                check(("substitute", src, safe), got["value"] if got["ok"] else None, expected)


def binary():
    rng = random.Random(420)

    def uvarint(n):
        result = bytearray()
        while n >= 128:
            result.append(128 + n % 128)
            n //= 128
        return bytes(result) + bytes([n])

    with agent("textbinary") as call:
        for _ in cases(300):
            n = rng.randrange(-2**63, 2**63)
            width, little = rng.choice([1, 2, 4, 8]), rng.choice([True, False])
            raw_value = n % (256 ** width)
            order = "little" if little else "big"
            got = raw(call("textPutWord", n, width, little))
            check(("word", n, width, little), got, raw_value.to_bytes(width, order))
            signed = int.from_bytes(got, order, signed=True)
            check(("read", got), call("textUnpackInteger", inp(got), 0, width, little, True), signed)
            for put, get, unsigned in (
                ("textUvarint", "textReadUvarint", n % 2**64),
                ("textVarint", "textReadVarint", n*2 if n >= 0 else -n*2-1),
            ):
                wire = raw(call(put, n))
                check((put, n), wire, uvarint(unsigned))
                check((get, n), call(get, inp(wire), 0), {"value": n, "width": len(wire)})

    with agent("textstruct") as call:
        for _ in cases(250):
            order = rng.choice("<>!")
            fmt, args_in, args_out = order, [], []
            for _ in range(rng.randrange(1, 10)):
                code = rng.choice("x?cspbBhHiIlLqQ")
                repeat = rng.randrange(1, 5)
                fmt += str(repeat) + code
                if code == "x":
                    continue
                for _ in range(1 if code in "sp" else repeat):
                    if code in "spc":
                        value = rng.randbytes(1 if code == "c" else rng.randrange(7))
                        arg = {"data": inp(value), "number": 0}
                    else:
                        bits = 8 * struct.calcsize(order + code)
                        signed = code.islower()
                        lo = -2**(bits-1) if signed else 0
                        hi = 2**min(63, bits - int(signed))
                        value = rng.randrange(lo, hi)
                        arg = {"data": "", "number": value}
                    args_in.append(value)
                    args_out.append(arg)
            want = struct.pack(fmt, *args_in)
            check(("size", fmt), call("textStructSize", fmt), len(want))
            got = built(call("textStructPack", fmt, args_out))
            check(("pack", fmt, args_out), got, want)
            expected = struct.unpack(fmt, want)
            result = call("textStructUnpack", fmt, inp(want))
            check(("len", fmt), len(result["items"]), len(expected))
            for entry, value in zip(result["items"], expected):
                check(("field", fmt, entry), raw(entry["data"]) if isinstance(value, bytes) else entry["number"], value)


def html_references():
    rng = random.Random(2026)
    with agent("texthtml") as call:
        for name, expected in html.entities.html5.items():
            check(("entity", name), call("textHtmlEntity", name), expected)
        controls = list(range(256)) + [55296, 57343, 64976, 65007, 65534, 65535, 1114112]
        for n in controls + [rng.randrange(1300000) for _ in cases(250)]:
            src = f"&#{n};&#x{n:X};"
            check(("numeric", n), built(call("textHtmlUnescape", src)).decode(), html.unescape(src))
        for _ in cases(250):
            src = "".join(rng.choices(["&", "<", ">", "猫", "a", chr(34), chr(39), "&unknown;",
                                      "&amp", "=", "&amp;", "&#31;", "&notit;", "&copy!"], k=rng.randrange(28)))
            check(("unescape", src), built(call("textHtmlUnescape", src)).decode(), html.unescape(src))
            for quote in (True, False):
                check(("escape", src, quote), call("textHtmlEscape", src, quote), html.escape(src, quote))


def character_codecs():
    rng = random.Random(215)
    names = ["ascii", "latin-1", "utf-8", "utf-8-sig", "utf-16", "utf-16-be", "utf-16-le",
             "utf-32", "utf-32-le", "utf-32-be"]
    with agent("textcodec") as call:
        for codec in names:
            for _ in cases(50):
                x = "".join(rng.choices("ABCéÿΩ—猫犬🐈🪶\x00\uffff\U0010ffff", k=rng.randrange(12)))
                raw_data = rng.randbytes(rng.randrange(15))
                for policy in ("strict", "ignore", "replace"):
                    try:
                        expected = x.encode(codec, errors=policy)
                    except UnicodeError:
                        expected = None
                    got = call("textEncodeWith", x, codec, policy)
                    check(("encode", x, codec, policy), raw(got["value"]) if got["ok"] else None, expected)
                    try:
                        expected = raw_data.decode(codec, errors=policy)
                    except UnicodeError:
                        expected = None
                    got = call("textDecodeWith", inp(raw_data), codec, policy)
                    check(("decode", raw_data, codec, policy), got["value"] if got["ok"] else None, expected)


def mime():
    rng = random.Random(2301)
    with agent("textqp") as call:
        for _ in cases(1000):
            x = rng.choice([rng.randbytes(rng.randrange(120)),
                            bytes(rng.choices(b"=-_\n\r\t\xba\xfc\x00aZ0123 <>./", k=rng.randrange(120)))])
            quote, header = rng.choice([True, False]), rng.choice([True, False])
            expected = quopri.encodestring(x, quotetabs=quote, header=header)
            got = built(call("textQuotedPrintableEncode", inp(x), quote, header))
            check(("qp encode", x, quote, header), got, expected)
            got = built(call("textQuotedPrintableDecode", inp(x), header))
            check(("qp decode", x, header), got, quopri.decodestring(x, header=header))

    with agent("textmime") as call:
        for _ in cases(80):
            x = "".join(rng.choices("ABCéÿΩ—猫犬🐈🪶_=? !", k=rng.randrange(1, 95)))
            value = x.encode()
            check(("MIME Base64", x), built(call("textMimeBase64", inp(value), False)), base64.encodebytes(value))
            for b64 in (False, True):
                encoded = built(call("textMimeEncodeHeader", x, b64)).decode("ascii")
                words = encoded.split("\r\n ")
                if any(len(part) > 75 for part in words):
                    raise AssertionError(("overlong MIME word", words))
                reference = "".join(part.decode(charset) if isinstance(part, bytes) else part
                                    for part, charset in email.header.decode_header(encoded))
                check(("MIME header", x, b64), reference, x)
                check(("MIME header decode", x, b64), built(call("textMimeDecodeHeader", encoded)), value)
            native = email.header.Header(x, "utf-8", maxlinelen=70).encode()
            check(("CPython encoded word", x), built(call("textMimeDecodeHeader", native)), value)


def archives():
    rng = random.Random(2026)
    with agent("texttar") as call:
        for _ in cases(24):
            payload = rng.randbytes(rng.randrange(1, 1300))
            entries = [
                dict(name="folder/", kind=5, link="", data=inp(b""), mode=0o755, uid=1, gid=1, mtime=0),
                dict(name="folder/file.bin", kind=0, link="", data=inp(payload), mode=0o640, uid=1, gid=2, mtime=7),
                dict(name="link", kind=2, link="folder/file.bin", data=inp(b""), mode=0o777, uid=3, gid=4, mtime=1),
                dict(name="p" * 120 + "/猫.txt", kind=0, link="", data=inp(b"xyz"), mode=0o644, uid=1, gid=2, mtime=3),
            ]
            generated = built(call("textTarPack", entries))
            with tarfile.open(fileobj=io.BytesIO(generated), mode="r:") as reader:
                members = reader.getmembers()
                check("members", len(members), len(entries))
                for actual, expected in zip(members, entries):
                    check("name", actual.name, expected["name"].rstrip("/"))
                    for attr in ("uid", "gid", "mode", "mtime"):
                        check(("tar metadata", attr), getattr(actual, attr), expected[attr])
                    check("link", actual.linkname, expected["link"])
                    if actual.isfile():
                        check("member data", reader.extractfile(actual).read(), raw(expected["data"]))

            stream = io.BytesIO()
            with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as writer:
                for entry in entries:
                    member = tarfile.TarInfo(entry["name"])
                    member.type = str(entry["kind"]).encode()
                    member.mode = entry["mode"]
                    member.uid, member.gid = entry["uid"], entry["gid"]
                    member.mtime, member.linkname = entry["mtime"], entry["link"]
                    data = raw(entry["data"])
                    member.size = len(data)
                    writer.addfile(member, io.BytesIO(data))
            parsed = call("textTarUnpack", inp(stream.getvalue()))
            check("tar status", parsed["ok"], True)
            check("tar item count", len(parsed["entries"]), len(entries))
            for got, expected in zip(parsed["entries"], entries):
                got["data"] = inp(raw(got["data"]))
                check("tar member", got, expected)
            check("checksum", call("textTarUnpack", inp(b"!" + generated[1:]))["ok"], False)
            check("missing trailer", call("textTarUnpack", inp(generated[:-512]))["ok"], False)


if __name__ == "__main__":
    for group in [byte_methods, wrapping, formatting, binary, html_references, character_codecs, mime, archives]:
        if args.only and group.__name__ not in args.only:
            continue
        before = comparisons
        group()
        print(f"ok {group.__name__} ({comparisons-before:,} comparisons)", flush=True)
    print(f"ok {comparisons:,} comparisons with Python {sys.version.split()[0]}")

