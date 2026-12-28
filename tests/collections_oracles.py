#!/usr/bin/env python3
"""Exercise verified Enoch agents against Python's standard collection types."""
import bisect
import collections
import graphlib
import heapq
import itertools
import random

from numeric_oracles import counts, module

RNG = random.Random(746)
N = 24


def seq():
    return [RNG.randint(-4, 4) for _ in range(RNG.randrange(13))]


def as_map(mapping):
    return {"keys": list(mapping), "values": list(mapping.values())}


def compare(a, b):
    return (a > b) - (a < b)


def slice_tests():
    inputs = [([], []), ([0], [0]), ([3, 2, 1], [3, 2, 1, 0])]
    inputs += [(seq(), seq()) for _ in range(N)]
    with module("slicesbase") as call:
        for a, b in inputs:
            x = RNG.randint(-4, 4)
            assert call("sliceEqual", a, b) == (a == b)
            assert call("sliceContains", a, x) == (x in a)
            assert call("sliceIndex", a, x) == (a.index(x) if x in a else -1)
            expected = len(a)-1-a[::-1].index(x) if x in a else -1
            assert call("sliceLastIndex", a, x) == expected
            assert call("sliceCompare", a, b) == compare(a, b)
            if a:
                assert call("sliceMin", a) == min(a)
                assert call("sliceMax", a) == max(a)
            assert call("sliceClone", a) == a
            assert call("sliceReverse", a) == a[::-1]
            assert call("sliceConcat", a, b) == a + b
            lo, hi = sorted(RNG.randrange(len(a)+1) for _ in range(2))
            assert call("sliceInsert", a, lo, x) == a[:lo] + [x] + a[lo:]
            assert call("sliceDelete", a, lo, hi) == a[:lo] + a[hi:]
            assert call("sliceReplace", a, lo, hi, b) == a[:lo] + b + a[hi:]
            pairs = [{"index": i, "value": v} for i, v in enumerate(a)]
            assert call("sliceAll", a) == pairs
            assert call("sliceBackward", a) == pairs[::-1]
    with module("bisect") as call:
        for a, _ in inputs:
            a = sorted(a)
            x = RNG.randint(-4, 4)
            lo, hi = sorted(RNG.randrange(len(a)+1) for _ in range(2))
            assert call("bisectLeft", a, x, lo, hi) == bisect.bisect_left(a, x, lo, hi)
            assert call("bisectRight", a, x, lo, hi) == bisect.bisect_right(a, x, lo, hi)
            for right in (False, True):
                fn = bisect.bisect_right if right else bisect.bisect_left
                edit = call("bisectInsort", a, x, right)
                assert edit["index"] == fn(a, x)
                assert edit["values"] == sorted(a + [x])
    with module("slices") as call:
        for a, _ in inputs:
            assert call("sliceIsSorted", a) == (a == sorted(a))
            assert call("sliceSort", a) == sorted(a)
            x = RNG.randint(-4, 4)
            p = call("sliceBinarySearch", sorted(a), x)
            assert p == {"index": bisect.bisect_left(sorted(a), x), "found": x in a}
            assert call("sliceCompact", a) == [x for x, _ in itertools.groupby(a)]
            n = RNG.randrange(1, 6)
            assert call("sliceRepeat", a, n) == a*n
            assert [r["values"] for r in call("sliceChunk", a, n)] == [
                a[i:i+n] for i in range(0, len(a), n)]


def set_map_tests():
    inputs = [([], []), ([3, 2, 3, 2, 1], [3, 4, 3])]
    inputs += [(seq(), seq()) for _ in range(N)]
    with module("sets") as call:
        for a, b in inputs:
            left, right = set(a), set(b)
            ix = call("setIndex", a)
            assert ix["items"] == list(dict.fromkeys(a))
            assert ix["first"] == [a.index(k) for k in ix["items"]]
            assert [ix["items"][k] for k in ix["positions"]] == a
            assert call("setIsSubset", a, b) == (left <= right)
            assert call("setIsSuperset", a, b) == (left >= right)
            assert call("setIsDisjoint", a, b) == left.isdisjoint(right)
            assert call("setEqual", a, b) == (left == right)
            for name, wanted in [("Union", left | right), ("Intersection", left & right),
                                 ("Difference", left - right), ("SymmetricDifference", left ^ right)]:
                got = call("set"+name, a, b)
                assert set(got) == wanted and len(got) == len(wanted)
            assert set(call("setDiscard", a, 1)) == left - {1}
            assert set(call("setAdd", ix["items"], 1)) == left | {1}
    with module("maps") as call:
        for a, b in inputs:
            x = dict(zip(a, b))
            y = dict(zip(b, a))
            m, n = as_map(x), as_map(y)
            key = RNG.randint(-3, 3)
            pairs = [{"key": k, "value": v} for k, v in zip(a, b)]
            assert call("dictFromPairs", pairs) == m
            lookup = call("dictLookup", m, key, -8)
            assert lookup["found"] == (key in x) and lookup["value"] == x.get(key, -8)
            assert call("dictSet", m, key, 9) == as_map(x | {key: 9})
            assert call("dictSetDefault", m, key, 9) == as_map(x | {key: x.get(key, 9)})
            assert call("dictEqual", m, n) == (x == y)
            assert call("dictUpdate", m, n) == as_map(x | y)
            assert call("dictItems", m) == [{"key": k, "value": v} for k, v in x.items()]
            p = call("dictPop", m, key, -8)
            assert p["value"] == x.pop(key, -8) and p["rest"] == as_map(x)
            assert call("dictDelete", m, key) == as_map(x)
    with module("mapsstring") as call:
        for _ in range(N):
            rows = [(RNG.choice(["", "x", "y", "猫", "\x00"]), str(RNG.randint(0, 20)))
                    for _ in range(RNG.randrange(10))]
            pairs = [{"key": k, "value": v} for k, v in rows]
            expected = dict(rows)
            m = call("dictTextFromPairs", pairs)
            assert m == as_map(expected)
            for key in ["x", "猫", "unknown"]:
                assert call("dictTextGet", m, key, "-") == expected.get(key, "-")
                assert call("dictTextSet", m, key, "!") == as_map(expected | {key: "!"})
                assert call("dictTextDelete", m, key) == as_map(
                    {k: v for k, v in expected.items() if k != key})
            assert call("dictTextItems", m) == [{"key": k, "value": v} for k, v in expected.items()]

def collection_tests():
    inputs = [([], []), ([1, 1, 1, 0], [2, 0])] + [(seq(), seq()) for _ in range(N)]
    with module("collectionsdeque") as call:
        for a, b in inputs:
            for cap in (-1, 0, 1, 4):
                d = collections.deque(a, maxlen=cap if cap >= 0 else None)
                src = {"values": list(d), "maxlen": cap}
                assert call("collDeque", a, cap) == src
                for name, method, x in [
                    ("Append", "append", 7), ("AppendLeft", "appendleft", 7),
                    ("Extend", "extend", b), ("ExtendLeft", "extendleft", b),
                    ("Rotate", "rotate", RNG.randint(-30, 30)),
                ]:
                    expected = d.copy()
                    getattr(expected, method)(x)
                    assert call("coll"+name, src, x) == {"values": list(expected), "maxlen": cap}
                assert call("collReverse", src)["values"] == list(reversed(d))
                if cap == -1 or len(d) < cap:
                    assert call("collInsert", src, 0, 9)["values"] == [9] + list(d)
                if d:
                    assert call("collPop", src)["value"] == d[-1]
                    assert call("collPopLeft", src)["rest"]["values"] == list(d)[1:]
                    ref = d.copy()
                    ref.remove(d[-1])
                    assert call("collRemove", src, d[-1])["values"] == list(ref)
    with module("collectionscounter") as call:
        for a, b in inputs:
            p, q = collections.Counter(a), collections.Counter(b)
            left, right = as_map(p), as_map(q)
            assert call("collCounter", a) == left
            assert call("collCount", left, 1) == p[1]
            assert call("collTotal", left) == sum(p.values())
            assert call("collElements", left) == list(p.elements())
            got = call("collMostCommon", left, 3)
            assert [(v["key"], v["value"]) for v in got] == p.most_common(3)
            for op, want in [("+", p+q), ("-", p-q), ("&", p&q), ("|", p|q)]:
                assert call("collCombine", left, right, op, False) == as_map(want)
            p.subtract(q)
            assert call("collCombine", left, right, "-", True) == as_map(p)
    with module("collectionsordered") as call:
        for a, b in inputs:
            p, q = collections.OrderedDict(zip(a, b)), dict(zip(b, a))
            src = as_map(p)
            for last in (True, False):
                if p:
                    key = RNG.choice(list(p))
                    expected = p.copy()
                    expected.move_to_end(key, last=last)
                    assert call("collMoveToEnd", src, key, last) == as_map(expected)
                    expected = p.copy()
                    k, v = expected.popitem(last=last)
                    assert call("collPopItem", src, last) == {"key": k, "value": v, "rest": as_map(expected)}
            layers = call("collNewChild", [src], as_map(q))
            assert layers == [as_map(q), src]
            assert call("collChainGet", layers, 1, 9) == collections.ChainMap(q, p).get(1, 9)
    with module("collections") as call:
        for a, b in inputs:
            a = a or [0]
            n = RNG.randrange(30)
            i = n % len(a)
            assert call("collRingAt", a, n) == a[i]
            assert call("collRingMove", a, n) == a[i:] + a[:i]
            assert call("collRingLink", a, b) == a[:1] + b + a[1:]
            assert call("collRingUnlink", a, n) == {
                "ring": a[:1] + a[i+1:], "detached": a[1:i+1]}


def heap_tests():
    samples = [[], [5], [2, 2], [0, 0, 1, -1], list(range(9, -1, -1))]
    samples.extend(seq() for _ in range(N))
    with module("heapq") as call:
        for a in samples:
            for maximum in (False, True):
                def valid(values):
                    return all((values[(k-1)//2] >= values[k] if maximum else
                                values[(k-1)//2] <= values[k]) for k in range(1, len(values)))
                data = call("heapify", a, maximum)
                assert valid(data) and sorted(data) == sorted(a)
                x = RNG.randrange(-5, 6)
                proof = call("heapInsertProof", data, x, maximum)
                assert sorted(proof["source"]) == list(range(len(data)+1))
                assert proof["items"] == [(data + [x])[k] for k in proof["source"]]
                assert valid(proof["items"])
                candidate = call("heapPushPop", data, x, maximum)
                ordered = sorted(a + [x], reverse=maximum)
                assert candidate["value"] == ordered[0] and valid(candidate["items"])
                assert sorted(candidate["items"], reverse=maximum) == ordered[1:]
                if data:
                    proof = call("heapRemoveProof", data, maximum)
                    assert sorted(proof["source"]) == list(range(1, len(data)))
                    assert proof["items"] == [data[k] for k in proof["source"]]
                    assert valid(proof["items"])
                    edit = call("heapReplace", data, x, maximum)
                    assert edit["value"] == data[0] and valid(edit["items"])
                    assert sorted(edit["items"]) == sorted(data[1:] + [x])
                out = []
                while data:
                    edit = call("heapPop", data, maximum)
                    out.append(edit["value"])
                    data = edit["items"]
                assert out == sorted(a, reverse=maximum)
                b = sorted(seq(), reverse=maximum)
                assert call("heapMerge", out, b, maximum) == list(heapq.merge(out, b, reverse=maximum))
            n = RNG.randrange(15)
            assert call("heapNsmallest", a, n) == heapq.nsmallest(n, a)
            assert call("heapNlargest", a, n) == heapq.nlargest(n, a)


def graph_tests():
    # All 512 directed graphs on three labelled vertices, including self-edges.
    with module("graphlib") as call:
        for mask in range(512):
            edges = [(i//3, i%3) for i in range(9) if mask & (1 << i)]
            records = [{"from": a, "to": b} for a, b in edges]
            depends = {v: {a for a, b in edges if b == v} for v in range(3)}
            try:
                tuple(graphlib.TopologicalSorter(depends).static_order())
                dag = True
            except graphlib.CycleError:
                dag = False
            expected = []
            while True:
                ready = [v for v in range(3) if v not in expected and depends[v].issubset(expected)]
                if not ready:
                    break
                expected.append(ready[0])
            ranks = [expected.index(v) if v in expected else -1 for v in range(3)]
            assert call("graphTopo", 3, records) == {"acyclic": dag, "order": expected, "rank": ranks}
            if mask % 11 == 0:
                ranks = call("graphInit", 3)
                frontier = call("graphFrontier", records, ranks)
                assert frontier == [v for v in range(3) if not depends[v]]
                step = call("graphDone", records, [], ranks, 0)
                assert step["order"] == ([0] if 0 in frontier else [])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so Python checks every comparison.")
    for suite in [slice_tests, set_map_tests, collection_tests, heap_tests, graph_tests]:
        suite()
        print("ok", suite.__name__, flush=True)
    print(f"{sum(counts.values())} calls across {len(counts)} Enoch functions")
