#!/usr/bin/env python3
"""Seeded differential tests. Python is an independent oracle, never a runtime."""
from collections import Counter
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
import bisect
import itertools
import json
import math
import random
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EXE = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "bin/enoch").resolve()
RNG = random.Random(20261227)
N = 32
MIN, MAX = -(1 << 63), (1 << 63) - 1
MASK = (1 << 64) - 1
counts = Counter()


def signed(v):
    return (v - MIN) % (1 << 64) + MIN


def ratio(v):
    return Fraction(v["numerator"], v["denominator"])


@contextmanager
def module(name):
    """Verify once, then ask the pure-function protocol for each result."""
    src = ROOT / f"std/py/{name}.en"
    proc = subprocess.Popen([EXE, "agent", src], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True)
    def call(func, *args):
        req = {"op": "call", "name": func, "args": args}
        print(json.dumps(req), file=proc.stdin, flush=True)
        response = proc.stdout.readline()
        assert response, (name, req, proc.poll())
        reply = json.loads(response)
        assert reply["ok"], (name, req, reply)
        counts[func] += 1
        return reply["value"]

    try:
        yield call
    finally:
        proc.stdin.close()
        proc.stdout.close()
        assert proc.wait(timeout=10) == 0, name


def integer_tests():
    corners = [MIN, MIN + 1, -7, -1, 0, 1, 7, MAX - 1, MAX]
    pairs = list(itertools.product(corners, repeat=2))
    pairs.extend((RNG.randint(MIN, MAX), RNG.randint(MIN, MAX)) for _ in range(N))
    with module("numbers") as call:
        for limit, exponent in [(3037000499, 2), (2097151, 3), (1000, 6),
                                (100, 9), (10, 18), (2, 62)]:
            for x in (-limit, 0, limit):
                assert call("numPow", x, exponent) == pow(x, exponent)
        for a, b in pairs:
            for op, expected in [("numAdd", a + b), ("numSub", a - b), ("numMul", a * b)]:
                if MIN <= expected <= MAX:
                    assert call(op, a, b) == expected
            if b:
                assert call("numMod", a, b) == a % b
                if not (a == MIN and b == -1):
                    d = call("numDivmod", a, b)
                    assert (d["quotient"], d["remainder"]) == divmod(a, b)
            for op, expected in [("numAnd", a & b), ("numOr", a | b), ("numXor", a ^ b)]:
                assert call(op, a, b) == expected

    with module("numbersbits") as call:
        for a, b in pairs:
            x, y = a & MASK, b & MASK
            assert call("numBitLength", a) == a.bit_length()
            assert call("numBitCount", a) == a.bit_count()
            assert call("numOnesCount64", a) == x.bit_count()
            assert call("numLen64", a) == x.bit_length()
            assert call("numLeadingZeros64", a) == 64 - x.bit_length()
            trailing = (x & -x).bit_length() - 1 if x else 64
            assert call("numTrailingZeros64", a) == trailing
            assert call("numReverse64", a) == signed(int(f"{x:064b}"[::-1], 2))
            swapped = int.from_bytes(x.to_bytes(8, "big"), "little")
            assert call("numReverseBytes64", a) == signed(swapped)
            n = b % 64
            assert call("numRotateLeft64", a, b) == signed((x << n) | (x >> (64-n)))
            carry = RNG.randrange(2)
            add = call("numAdd64", a, b, carry)
            assert add == {"word": signed(x + y + carry), "carry": (x + y + carry) >> 64}
            sub = call("numSub64", a, b, carry)
            assert sub == {"word": signed(x - y - carry), "carry": int(x < y + carry)}
            p = call("numMul64", a, b)
            assert p == {"high": signed((x*y) >> 64), "low": signed(x*y)}
            d = RNG.randrange(1, 1 << 64)
            assert call("numRem64", a, b, signed(d)) == signed(((x << 64) + y) % d)
            hi = x % d
            q, r = divmod((hi << 64) + y, d)
            assert call("numDiv64", signed(hi), b, signed(d)) == {
                "quotient": signed(q), "remainder": signed(r)}


def math_tests():
    with module("math") as call:
        for n in range(21):
            assert call("mathFactorial", n) == math.factorial(n)
            for k in range(n + 2):
                assert call("mathComb", n, k) == math.comb(n, k)
                assert call("mathPerm", n, k) == math.perm(n, k)
        for k in range(N):
            n = RNG.randint(0, MAX)
            assert call("mathIsqrt", n) == math.isqrt(n)
            x, y = RNG.randint(-10**9, 10**9), RNG.randint(-10**9, 10**9) or 1
            assert call("mathFloor", x, y) == x // y
            assert call("mathCeil", x, y) == -(-x // y)
            assert call("mathTrunc", x, y) == int(Fraction(x, y))
            assert call("mathRemainder", x, y) == math.remainder(x, y)
            assert call("mathFmod", x, y) == math.fmod(x, y)
    with module("mathgcd") as call:
        for x, y in [(0, 0), (0, -3), (-5, 0)] + [
                (RNG.randint(-2147483647, 2147483647), RNG.randint(-2147483647, 2147483647))
                for _ in range(N)]:
            witness = call("mathDivisors", x, y)
            assert witness["greatest"] == math.gcd(x, y)
            assert witness["least"] == math.lcm(x, y)
            a, b = abs(x), abs(y)
            for step in reversed(witness["steps"]):
                q, r = divmod(a, b)
                assert step == {"x": a, "y": b, "q": q, "r": r}
                a, b = b, r
            assert b == 0 and a == witness["greatest"]
    with module("mathreduce") as call:
        for n in range(19):
            a = [RNG.randint(-10, 10) for _ in range(n)]
            b = [RNG.randint(-1000000, 1000000) for _ in range(n)]
            assert call("mathFsum", a) == math.fsum(a)
            assert call("mathProd", a) == math.prod(a)
            assert call("mathSumprod", a, b) == sum(x*y for x, y in zip(a, b))
            assert call("mathPrefixSum", a) == list(itertools.accumulate(a, initial=0))
    with module("numbersfraction") as call:
        for _ in range(N):
            a, b, c, d = [RNG.randint(-10**5, 10**5) or 1 for _ in range(4)]
            f, g = Fraction(a, b), Fraction(c, d)
            p, q = call("numFraction", a, b), call("numFraction", c, d)
            assert (p["numerator"], p["denominator"]) == (f.numerator, f.denominator)
            assert call("numRatioText", p) == str(f)
            assert call("numRatioRound", p) == round(f)
            assert call("numRatioFloorDiv", p, q) == f // g
            for name, expected in [("Add", f+g), ("Sub", f-g), ("Mul", f*g),
                                   ("Div", f/g), ("Mod", f%g)]:
                assert ratio(call("numRatio" + name, p, q)) == expected

def stream_tests():
    with module("itertools") as call:
        for _ in range(N):
            a = [RNG.randint(-5, 5) for _ in range(RNG.randrange(6))]
            b = [RNG.randint(-5, 5) for _ in range(RNG.randrange(6))]
            mask = [v > 0 for v in b]
            start, step, n = RNG.randrange(5), RNG.randint(-3, 3), RNG.randrange(6)
            assert call("iterCount", start, step, n) == list(itertools.islice(itertools.count(start, step), n))
            assert call("iterCycle", a, n) == a * n
            assert call("iterRepeat", start, n) == list(itertools.repeat(start, n))
            assert call("iterCompress", a, mask) == list(itertools.compress(a, mask))
            assert call("iterIslice", a, start, n, 2) == list(itertools.islice(a, start, n, 2))
            assert call("iterChain", a, b) == a + b
            assert call("iterChainFromIterable", [a, [], b]) == a + b
            assert call("iterAccumulate", a) == list(itertools.accumulate(a))
            assert call("iterAccumulateMin", a) == list(itertools.accumulate(a, min))
            assert call("iterAccumulateMax", a) == list(itertools.accumulate(a, max))
            for name, fn in [("Takewhile", itertools.takewhile), ("Dropwhile", itertools.dropwhile),
                             ("Filterfalse", itertools.filterfalse)]:
                assert call("iter"+name, a, "<", 2) == list(fn(lambda v: v < 2, a))
            assert call("iterTeeN", a, 3) == [a, a, a]
            groups = call("iterGroupby", a)
            assert [(g["key"], g["values"]) for g in groups] == [
                (key, list(group)) for key, group in itertools.groupby(a)]
            batches = call("iterBatched", a, 2)
            assert [g["values"] for g in batches] == [a[j:j+2] for j in range(0, len(a), 2)]
            pairs = [{"x": x, "y": y} for x, y in zip(a, b)]
            assert call("iterStarmap", "*", pairs) == [x*y for x, y in zip(a, b)]
            for name, args, expected in [
                ("iterPairwise", [a], zip(a, a[1:])),
                ("iterProduct", [a, b], itertools.product(a, b)),
                ("iterCombinations2", [a], itertools.combinations(a, 2)),
                ("iterCombinationsReplacement2", [a], itertools.combinations_with_replacement(a, 2)),
                ("iterPermutations2", [a], itertools.permutations(a, 2)),
                ("iterZip", [a, b], zip(a, b)),
                ("iterZipLongest", [a, b, 9], itertools.zip_longest(a, b, fillvalue=9)),
            ]:
                assert [(p["x"], p["y"]) for p in call(name, *args)] == list(expected)
            r = RNG.randrange(4)
            for name, expected in [
                ("iterCombinations", itertools.combinations(a, r)),
                ("iterCombinationsWithReplacement", itertools.combinations_with_replacement(a, r)),
                ("iterPermutations", itertools.permutations(a, r)),
                ("iterProductRepeat", itertools.product(a, repeat=r)),
            ]:
                assert call(name, a, r) == [list(row) for row in expected]


def statistics_tests():
    samples = [[7], [7, 7], [-10000, 0, 10000]] + [
        [RNG.randint(-10, 10) for _ in range(RNG.randrange(2, 13))] for _ in range(N)]
    with module("statistics") as call:
        for a in samples:
            mean = call("statFmean", a)
            assert mean == {"total": sum(a), "n": len(a), "average": statistics.fmean(a)}
    with module("statisticsorder") as call:
        for a in samples + [[]]:
            witness = call("statSort", a)
            assert witness["values"] == sorted(a)
            assert witness["order"] == sorted(range(len(a)), key=a.__getitem__)
            v = RNG.randint(-10, 10)
            assert call("statBisectLeft", sorted(a), v) == bisect.bisect_left(sorted(a), v)
            assert call("statBisectRight", sorted(a), v) == bisect.bisect_right(sorted(a), v)
            if a:
                assert call("statMedianLow", a) == statistics.median_low(a)
                assert call("statMedianHigh", a) == statistics.median_high(a)
    with module("statisticsquantiles") as call:
        for a in samples:
            assert ratio(call("statMedian", a)) == statistics.median(a)
            approx = float(ratio(call("statMedianGrouped", a, 1)))
            assert math.isclose(approx, statistics.median_grouped(a), abs_tol=1e-12)
            for method in ("inclusive", "exclusive"):
                bins = RNG.randrange(1, 10)
                got = call("statQuantiles", a, bins, method == "inclusive")
                expected = ([a[0]] * (bins-1) if len(a) == 1 else
                            statistics.quantiles(list(map(Fraction, a)), n=bins, method=method))
                assert [ratio(point) for point in got] == expected, (a, method, bins, got, expected)
    with module("statisticsmode") as call:
        for a in samples:
            assert call("statMode", a) == statistics.mode(a)
            assert call("statMultimode", a) == statistics.multimode(a)
            assert call("statFrequencies", a) == [a.count(x) for x in a]
    with module("statisticsmoments") as call:
        for a in samples:
            fs = list(map(Fraction, a))
            assert ratio(call("statMean", a)) == statistics.mean(fs)
            assert ratio(call("statPvariance", a)) == statistics.pvariance(fs)
            weights = [RNG.randint(1, 10) for _ in a]
            weight_sum = sum(x*w for x, w in zip(fs, weights))
            assert ratio(call("statWeightedMean", a, weights)) == weight_sum / sum(weights)
            if len(a) > 1:
                assert ratio(call("statVariance", a)) == statistics.variance(fs)
                got = ratio(call("statCovariance", a, a[::-1]))
                mu = statistics.mean(fs)
                assert got == sum((x-mu)*(y-mu) for x, y in zip(fs, fs[::-1])) / (len(a)-1)
    with module("statisticsfit") as call:
        for a in samples:
            if len(a) < 2:
                continue
            b = [RNG.randint(-10, 10) for _ in a]
            corr = call("statCorrelation", a, b)
            assert corr["defined"] == (len(set(a)) > 1 and len(set(b)) > 1)
            if corr["defined"]:
                value = corr["cross"] / math.sqrt(corr["xx"] * corr["yy"])
                assert math.isclose(value, statistics.correlation(a, b), abs_tol=1e-12)
            for origin in (False, True):
                fit = call("statLinearRegression", a, b, origin)
                assert fit["defined"] == (any(a) if origin else len(set(a)) > 1)
                if fit["defined"]:
                    ref = statistics.linear_regression(a, b, proportional=origin)
                    assert math.isclose(float(ratio(fit["slope"])), ref.slope, abs_tol=1e-12)
                    assert math.isclose(float(ratio(fit["intercept"])), ref.intercept, abs_tol=1e-12)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so Python checks every comparison.")
    for suite in [integer_tests, math_tests, stream_tests, statistics_tests]:
        suite()
        print("ok", suite.__name__, flush=True)
    print(f"{sum(counts.values())} calls across {len(counts)} Enoch functions")
