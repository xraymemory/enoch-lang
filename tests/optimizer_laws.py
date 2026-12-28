#!/usr/bin/env python3
"""Check local AArch64 rewrites: python3 tests/optimizer_laws.py ./bin/enochc

A checked fixture runs the repository's selectors and encoder. For each concrete
IR shape, Z3 searches for *any* 64-bit register values distinguishing the source
from the decoded instructions. Arithmetic fragments expose only R0 at exit;
guards expose the successor, not the dead Boolean or flags. Rotation assumes a
single latch, unique local labels and no other entry to the head. Check entry
and latch separately, allowing arbitrary register values after the unchanged
body. This is not a proof of liveness analysis, allocation or the whole compiler.
"""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from typing import NamedTuple


FIXTURE = Path(__file__).resolve().with_name('optimizer-fixtures') / 'select.en'
SWEEP, FORWARD, ROTATE = range(3)


class I(NamedTuple):
    op: int
    a: int = 0
    b: int = 0
    c: int = 0
    imm: int = 0


class Probe(NamedTuple):
    mode: int
    before: tuple
    after: tuple = ()  # no rewrite permitted
    join_mask: int = 0


EXIT = I(34, imm=99)  # optBefore: only R0 live here
HEAD, DONE = I(0, imm=10), I(0, imm=11)
INVERSE = {27: 28, 28: 27, 29: 32, 30: 31, 31: 30, 32: 29}


def probes():
    # Every encodable immediate, including all low-mask and ASR widths.
    for op, selected, values, invalid in [
        (16, 51, range(4096), (-1, 4096)), (17, 52, range(4096), (-1, 4096)),
        (21, 53, range(1, 64), (-1, 0, 10)), (25, 54, range(64), (-1, 64)),
    ]:
        use = I(op, 0, 7, 3)
        for k in values:
            lit = I(4, 3, imm=(1 << k) - 1 if op == 21 else k)
            yield Probe(FORWARD, (lit, use), (lit, I(selected, 0, 7, imm=k)))
        for k in invalid:
            yield Probe(FORWARD, (I(4, 3, imm=k), use))

    for t, b, c, addend in [(3, 1, 2, 4), (0, 0, 12, 12), (1, 1, 2, 0)]:
        mul = I(18, t, b, c)
        for l, r in [(t, addend), (addend, t)]:
            yield Probe(SWEEP, (mul, I(16, 0, l, r), EXIT), (I(49, 0, b, c, addend), EXIT))
        yield Probe(SWEEP, (mul, I(16, 0, t, t), EXIT))  # two reads of product
    yield Probe(SWEEP, (I(18, 3, 1, 2), I(16, 0, 3, 4), I(16, 0, 0, 3), EXIT))  # still live
    for k in range(64):
        shift = I(54, 3, 12, imm=k)
        for op, fused in [(23, 50), (16, 57), (17, 58)]:
            new = (I(fused, 0, 1, 12, k), EXIT)
            yield Probe(SWEEP, (shift, I(op, 0, 1, 3), EXIT), new)
            yield Probe(SWEEP, (shift, I(op, 0, 3, 1), EXIT), new if op != 17 else ())
            yield Probe(SWEEP, (shift, I(op, 0, 3, 3), EXIT))
        yield Probe(SWEEP, (shift, I(5, 0, 3), EXIT), (shift._replace(a=0), EXIT))
    for width in range(1, 64):
        madd, mask = I(49, 3, 1, 2, 4), I(53, 0, 3, imm=width)
        narrowed = madd._replace(op=55) if width <= 32 else madd
        yield Probe(SWEEP, (madd, mask, EXIT), (narrowed, mask, EXIT))

    for op, inverse in INVERSE.items():
        cmp = I(op, 3, 1, 12)
        for jump in (35, 36):
            tail = (I(51, 0, 0, imm=1), DONE, EXIT)
            before = (cmp, I(jump, 3, imm=11), *tail)
            guard = I(56, 1, inverse if jump == 35 else op, 12, 11)
            yield Probe(SWEEP, before, (guard, *tail), join_mask=1)  # R0 live at DONE
            yield Probe(SWEEP, before, join_mask=1 | (1 << 3))  # Boolean also live
            yield Probe(SWEEP, (cmp, I(jump, 3, imm=42), *tail), join_mask=1)  # not local
        guard, step = I(56, 1, op, 12, 11), I(51, 1, 1, imm=1)
        loop = (HEAD, guard, step, I(34, imm=10), DONE)
        yield Probe(ROTATE, loop, (guard, HEAD, step, I(56, 1, inverse, 12, 10), DONE))
        yield Probe(ROTATE, (*loop, I(36, 3, imm=10)))  # second incoming edge


def select(compiler, cases, tmp):
    exe, request = tmp / 'select', tmp / 'cases'
    subprocess.run([compiler, 'build', FIXTURE, '-o', exe], cwd=tmp, check=True, timeout=15)
    with request.open('wb') as f:
        for p in cases:
            for x in (*p.before, I(255, p.mode, imm=p.join_mask)):
                f.write(struct.pack('<BBBBq', *x))
    output = subprocess.check_output([exe, request], cwd=tmp, timeout=5)
    lines = iter(output.splitlines())
    for p in cases:
        wanted = p.after or p.before
        count = int(next(lines))
        assert count == len(wanted), (p, count)
        words = []
        for x in wanted:
            op, a, b, c, imm, w, extra = map(int, next(lines).split())
            assert I(op, a, b, c, imm) == x, (p, I(op, a, b, c, imm))
            assert bool(w) == (op >= 49) and bool(extra) == (op == 56), (x, w, extra)
            if op >= 49 and op != 56:
                assert w & 31 == a, (x, hex(w))
            words.append((w, extra))
        yield p, words
    assert next(lines, None) is None, 'extraneous fixture output'


REGS = {r: f'x{r}' for r in (*range(8), *range(10, 16))}


def bv(n):
    return f'(_ bv{n} 64)'


def source(body):
    """Straight-line source IR (internal/direct/asm/ir.go); read before write."""
    reg = REGS.copy()
    binary = {16: 'bvadd', 17: 'bvsub', 18: 'bvmul', 21: 'bvand', 23: 'bvxor'}
    for op, a, b, c, n in body:
        if op == 34:
            break
        if op == 4:
            reg[a] = bv(n)
        elif op == 5:
            reg[a] = reg[b]
        elif op == 25:
            reg[a] = f'(bvashr {reg[b]} (bvand {reg[c]} {bv(63)}))'
        elif op == 49:
            reg[a] = f'(bvadd (bvmul {reg[b]} {reg[c]}) {reg[n]})'
        elif op == 53:
            reg[a] = f'((_ zero_extend {64-n}) ((_ extract {n-1} 0) {reg[b]}))'
        elif op == 54:
            reg[a] = f'(bvashr {reg[b]} {bv(n)})'
        else:
            reg[a] = f'({binary[op]} {reg[b]} {reg[c]})'
    return reg[0]


def decode(w, reg):
    """Only the allowed A64 forms. Check fixed bits, read operands from the word."""
    b = reg[w >> 5 & 31]
    m, k = w >> 16 & 31, w >> 10 & 63
    if w & 0x7fe08000 == 0x1b000000:  # MADD X or W; W writes zero-extend
        c, acc = reg[m], reg[k & 31]
        if w >> 31:
            return f'(bvadd {acc} (bvmul {b} {c}))'
        b, c, acc = (f'((_ extract 31 0) {x})' for x in (b, c, acc))
        return f'((_ zero_extend 32) (bvadd {acc} (bvmul {b} {c})))'
    shifted = {0xca800000: 'bvxor', 0x8b800000: 'bvadd', 0xcb800000: 'bvsub'}
    if w & 0xffe00000 in shifted:
        return f'({shifted[w & 0xffe00000]} {b} (bvashr {reg[m]} {bv(k)}))'
    if w & 0xbfc00000 == 0x91000000:  # ADD/SUB, unshifted imm12
        op = 'bvsub' if w & (1 << 30) else 'bvadd'
        return f'({op} {b} {bv(w >> 10 & 4095)})'
    if w & 0xffff0000 == 0x92400000 and k < 63:  # AND N=1, immr=0
        return f'(bvand {b} {bv((1 << (k+1)) - 1)})'
    if w & 0xffc0fc00 == 0x9340fc00:  # SBFM, imms=63
        return f'(bvashr {b} {bv(w >> 16 & 63)})'
    raise AssertionError(f'unexpected A64 word {w:#010x}')


def emitted(words, literal=None):
    reg = REGS.copy()
    if literal:  # optForward retains the original literal load
        reg[literal.a] = bv(literal.imm)
    for w, extra in words:
        assert not extra
        if w:  # only selected arithmetic has a word
            reg[w & 31] = decode(w, reg)
    return reg[0]


def branch(words, delta):
    cmp, jump = words
    assert cmp & 0xffe0fc1f == 0xeb00001f and jump & 0xff000010 == 0x54000000, words
    assert jump >> 5 & 0x7ffff == (delta // 4) & 0x7ffff, words
    # CMP = SUBS XZR. Signed overflow requires opposite operand signs and a
    # result with a different sign from the minuend. LT iff N differs from V.
    left, right = REGS[cmp >> 5 & 31], REGS[cmp >> 16 & 31]
    diff = f'(bvsub {left} {right})'
    a, b, n = (f'(bvslt {x} {bv(0)})' for x in (left, right, diff))
    z = f'(= {diff} {bv(0)})'
    v = f'(and (xor {a} {b}) (xor {a} {n}))'
    lt = f'(xor {n} {v})'
    return {0: z, 1: f'(not {z})', 10: f'(not {lt})', 11: lt,
            12: f'(and (not {z}) (not {lt}))', 13: f'(or {z} {lt})'}[jump & 15]


def laws(p, words):
    """A satisfiable disequality is required only for deliberately bad rewrites."""
    x, y = p.before[:2]
    if p.mode == ROTATE or y.op in (35, 36):
        op, left, right = (y.b, y.a, y.c) if p.mode == ROTATE else (x.op, x.b, x.c)
        rel = {27: '=', 28: 'distinct', 29: 'bvslt', 30: 'bvsle', 31: 'bvsgt', 32: 'bvsge'}[op]
        test = f'({rel} {REGS[left]} {REGS[right]})'
        if p.mode == ROTATE:
            yield 'unsat', test, branch(words[0], 16)
            yield 'unsat', test, f'(not {branch(words[3], -8)})'
        else:
            taken = f'(not {test})' if y.op == 35 else test
            yield 'unsat', taken, branch(words[0], 8)
            if op == 29 and y.op == 36:  # invert B.LT
                cmp, jump = words[0]
                yield 'sat', taken, branch((cmp, jump ^ 1), 8)
        return
    original = source(p.before)
    yield 'unsat', original, emitted(words, x if x.op == 4 else None)
    w, _ = words[0]
    if x.op == 54 and x.imm == 17 and y.op == 17:  # wrong shift count
        yield 'sat', original, emitted([(w ^ (1 << 10), 0)])
    if x.op == 49 and y.imm == 33:  # force W form despite bit 32 being observable
        yield 'sat', original, emitted([(w ^ (1 << 31), 0), words[1]])
    if x == I(18, 3, 1, 2) and y == I(16, 0, 3, 4):
        # Two reads of the product cannot become one read of the old temporary.
        twice = source((x, y._replace(c=x.a)))
        yield 'sat', twice, emitted([((w & ~0x7c00) | (x.a << 10), 0)])


def main(compiler, tmp):
    cases = list(probes())
    script = ['(set-logic QF_BV)', '(set-option :timeout 2000)']
    script += [f'(declare-const {r} (_ BitVec 64))' for r in REGS.values()]
    expected = []
    for p, words in select(compiler, cases, tmp):
        if not p.after:
            continue
        for verdict, lhs, rhs in laws(p, words):
            script.append(f'(push 1) (assert (distinct {lhs} {rhs})) (check-sat) (pop 1)')
            expected.append((p, verdict))
    solver = subprocess.run([os.getenv('ENOCH_Z3', 'z3'), '-in', '-smt2'], input='\n'.join(script),
                            capture_output=True, cwd=tmp, text=True, timeout=10, check=True)
    answers = solver.stdout.splitlines()
    assert not solver.stderr, solver.stderr
    assert len(answers) == len(expected), (len(answers), len(expected))
    for (p, want), got in zip(expected, answers):
        assert got == want, (p, want, got)
    controls = sum(v == 'sat' for p, v in expected)
    assert controls == 4
    print(f'ok {len(expected)-controls} local AArch64 equivalences (QF_BV), '
          f'{controls} counterexamples and {sum(not p.after for p in cases)} rejected rewrites')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        sys.exit('usage: python3 tests/optimizer_laws.py ./bin/enochc (without -O)')
    with tempfile.TemporaryDirectory(prefix='enoch-laws-') as work:
        os.environ.update(GOMAXPROCS='2', TMPDIR=work)
        main(Path(sys.argv[1]).resolve(), Path(work))
