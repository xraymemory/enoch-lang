#!/usr/bin/env python3
"""Word-for-word CUDA differential oracle for native Enoch executables."""
import argparse
from array import array
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


HEADER = 'status workers rounds delivered sent dropped restarts pending'.split()
MIN = -(1 << 63)
MAX = (1 << 63) - 1
STRIDE = 2862933555777941757
MUL = 6364136223846793005
GAP = -7046029254386353131
TURN_STEPS = 17


# Small-case specification. Python integers don't overflow. Do not use floats
# or Python's // and % on *negative* dividends for Enoch truncation.
def signed(x):
    return (x - MIN) % (1 << 64) + MIN


def mix(x, y, steps):
    for k in range(steps):
        p = signed((x << (y % 64)) ^ (y >> ((x-k) % 64)))
        q = signed((x * MUL + y) ^ (y >> 17))
        z = signed((p + q) * GAP)
        if x < y:
            x = signed((q << 11) - (~p | z))
            quotient = abs(x) // 97
            y = signed((y ^ z) + (-quotient if x < 0 else quotient))
        else:
            x = signed((q >> 13) + (p & z))
            remainder = abs(x) % 257
            y = signed(-y - (-remainder if x < 0 else remainder) + z)
        y = signed((y << 9) ^ (y >> 23) ^ q)
        x = signed((x + (y >> 57) + k) ^ (y * STRIDE))
    return x


def scalar(workload, n, limit, seed, workers):
    initial = [signed(seed + i*STRIDE) for i in range(n)]
    data = [signed(~seed ^ (i*GAP)) for i in range(n)]
    if workload == 'words':
        return [mix(x, y, limit) for x, y in zip(initial, data)]

    # Literal queue simulation. Traverse the original messages, dispatching
    # each live turn in FIFO order, never deriving a per-actor permutation.
    tag = 2 * (limit - 1 + (seed & 1))
    queue = []
    for i in range(n):
        queue.append((i, -1, tag, data[i]))
        queue.append((i, -1, tag + 1, signed(seed - i*MUL)))
    state = initial.copy()
    stopped = set()
    rounds = delivered = sent = dropped = restarts = 0
    while queue and rounds < limit:
        out = []
        for i, sender, tag, payload in queue:
            if i in stopped:
                dropped += 1
                continue
            delivered += 1
            salt = (sender << 32) ^ (i << 9) ^ tag
            v = mix(state[i] ^ payload, salt, TURN_STEPS)
            state[i] = v
            if tag % 2:
                if v % 32 == 0:
                    state[i] = initial[i]
                    restarts += 1
            elif tag == 0:
                stopped.add(i)
            else:
                out.append(((i+1) % n, i, tag-2, signed(v+payload)))
                out.append((n-1-i, i, tag-1, v ^ (payload >> 7)))
        sent += len(out)
        queue = out
        rounds += 1
    return [2 if queue else 0, workers, rounds, delivered, sent, dropped,
            restarts, len(queue)] + state


# Device implementation. Signed int64 tensors provide wraparound. Explicitly
# mask dynamic counts: PyTorch out-of-range shifts are not Enoch shifts.
def mix_tensor(torch, x, y, steps):
    for k in range(steps):
        left = x < y
        p = (x << (y & 63)) ^ (y >> ((x - k) & 63))
        q = (x * MUL + y) ^ (y >> 17)
        z = (p + q) * GAP
        x = torch.where(left, (q << 11) - (~p | z), (q >> 13) + (p & z))
        y = torch.where(left, (y ^ z) + torch.div(x, 97, rounding_mode='trunc'),
                        z - y - torch.fmod(x, 257))
        y = (y << 9) ^ (y >> 23) ^ q
        x = (x + (y >> 57) + k) ^ (y * STRIDE)
    return x


def tensor(torch, device, workload, n, limit, seed, workers):
    i = torch.arange(n, device=device, dtype=torch.int64)
    initial = i * STRIDE + seed
    a = i * GAP ^ ~seed
    if workload == 'words':
        return mix_tensor(torch, initial, a, limit)

    # There is exactly one even (A) and one odd (B) message per actor.
    # At epoch t>0, pair j was emitted by (j+t-1) % n: only A emits, and
    # its destination advances by 1 at every epoch. The pair's destinations
    # are j+t and -(j+t) mod n. Invert these permutations to find the FIFO
    # order at i. On equal ranks the two came from the same turn (A first).
    b = seed - i * MUL
    state = initial
    restarts = torch.zeros((), dtype=torch.int64, device=device)
    dropped = 0
    for t in range(limit):
        tag = 2 * (limit - 1 - t + (seed & 1))
        if t == 0:
            b_first = i < 0
            send_a = send_b = torch.full_like(i, -1)
        else:
            b_first = ((-i-t) % n) < ((i-t) % n)
            send_a = (i-1) % n
            send_b = n-1-i
        sa = (send_a << 32) ^ (i << 9) ^ tag
        sb = (send_b << 32) ^ (i << 9) ^ (tag+1)
        first = mix_tensor(torch, state ^ torch.where(b_first, b, a),
                           torch.where(b_first, sb, sa), TURN_STEPS)
        reset = b_first & ((first & 31) == 0)
        mid = torch.where(reset, initial, first)
        second = mix_tensor(torch, mid ^ torch.where(b_first, a, b),
                            torch.where(b_first, sa, sb), TURN_STEPS)
        if tag == 0:
            # A stops: ignore any subsequent B (including its restart).
            dropped = (~b_first).sum().item()
            state = torch.where(b_first, second, first)
        else:
            reset_last = ~b_first & ((second & 31) == 0)
            state = torch.where(reset_last, initial, second)
            reset = reset | reset_last
            even = torch.where(b_first, second, first)
            b = torch.flip(even ^ (a >> 7), [0])
            a = torch.roll(even + a, 1)
        restarts += reset.sum()
    pending = 2*n if seed & 1 else 0
    header = [2 if pending else 0, workers, limit, 2*n*limit - dropped,
              2*n*(limit-1) + pending, dropped, restarts.item(), pending]
    return torch.cat((torch.tensor(header, dtype=torch.int64, device=device), state))


def cases(args, index):
    # Tiny runs are independently checked in Python *before* scaling up. The
    # law for ring queue order is stressed at ties, odd/even n and wraparound.
    seed = signed(args.seed + index*GAP)
    w = args.workers
    if args.workload != 'ring':
        for n, steps, key in [(5, 0, MIN), (129, 1, MAX), (1021, 23, seed)]:
            yield True, ('words', n, steps, key, None)
    if args.workload != 'words':
        for n, rounds, key, lanes in [(1, 1, 0, 1), (2, 5, -1, w),
                                      (31, 7, seed & ~1, 1), (31, 7, seed & ~1, w),
                                      (4096, 5, seed | 1, w)]:
            yield True, ('ring', n, rounds, key, lanes)
    if args.full:
        for rep in range(args.repeat):
            key = signed(seed + rep*STRIDE)
            if args.workload != 'ring':
                yield False, ('words', 4194301, 257, key, None)
            if args.workload != 'words':
                yield False, ('ring', 524287, 17, key & ~1, w)
                yield False, ('ring', 262144, 23, key | 1, w)


def compare(row, source, actual, expected, torch):
    if torch is None:
        diffs = [i for i, (x, y) in enumerate(zip(actual, expected)) if x != y]
        count = len(diffs)
        if count:
            idx = diffs[0]
    else:
        diffs = actual != expected
        count = diffs.sum().item()
        if count:
            idx = diffs.int().argmax().item()
    if count:
        field = f'lane[{idx}]'
        if row['workload'] == 'ring':
            field = HEADER[idx] if idx < len(HEADER) else f'states[{idx-len(HEADER)}]'
        row['mismatch'] = dict(count=count, source=source, word=idx, field=field,
                               actual=int(actual[idx]), expected=int(expected[idx]))
        raise ValueError(f'{source} differs at {field}')


def run_case(args, device, torch, row, small, case):
    workload, n, limit, seed, workers = case
    row.update(workload=workload, size=n, seed=seed)
    if workers is None:
        row.update(steps=limit)
    else:
        row.update(rounds=limit, workers=workers)
    if small:
        start = perf_counter()
        expected = scalar(*case)
        row['scalar_seconds'] = perf_counter() - start
    if torch is not None:
        start = perf_counter()
        reference = tensor(torch, device, *case)
        size = n if workload == 'words' else n + len(HEADER)
        if reference.device != device or reference.dtype != torch.int64 or reference.shape != (size,):
            raise ValueError(f'expected {size} int64 words on {device}, got '
                             f'{reference.shape} {reference.dtype} on {reference.device}')
        torch.cuda.synchronize(device)
        row['cuda_oracle_seconds'] = perf_counter() - start
        if small:
            truth = torch.tensor(expected, dtype=torch.int64, device=device)
            compare(row, 'cuda vs scalar', reference, truth, torch)
        expected = reference

    with TemporaryDirectory(dir=args.scratch) as temp:
        path = Path(temp) / 'output.bin'
        cmd = [args.bin_dir / workload, path, str(n), str(limit), str(seed)]
        if workers is not None:
            cmd.append(str(workers))
        start = perf_counter()
        proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=300)
        row['native_seconds'] = perf_counter() - start
        if proc.returncode:
            raise RuntimeError(f'native exit {proc.returncode}: {proc.stderr[:512]!r}')
        start = perf_counter()
        size = path.stat().st_size
        if size != len(expected)*8:
            raise ValueError(f'native size: {size} bytes; expected {len(expected)*8}')
        data = bytearray(path.read_bytes())
        if torch is None:
            actual = array('q')
            actual.frombytes(data)
        else:
            actual = torch.frombuffer(data, dtype=torch.int64).to(device)
        compare(row, 'native vs scalar' if torch is None else 'native vs cuda',
                actual, expected, torch)
        row['read_compare_seconds'] = perf_counter() - start
        row['checked_words'] = len(expected)
        row['output_sha256'] = sha256(data).hexdigest()
        if workers is not None:
            row['actor_report'] = dict(zip(HEADER, array('q', data[:len(HEADER)*8])))
            row['mix_iterations'] = row['actor_report']['delivered'] * TURN_STEPS
        else:
            row['mix_iterations'] = n * limit


def run_device(args, index):
    start = perf_counter()
    report = dict(device='scalar' if index is None else f'cuda:{index}', cases=[])
    try:
        if index is None:
            torch = device = None
        else:
            import torch
            torch.set_num_threads(1)
            device = torch.device('cuda', index)
            torch.cuda.set_device(device)
            info = torch.cuda.get_device_properties(device)
            report.update(name=info.name, memory_bytes=info.total_memory,
                          sm=f'{info.major}.{info.minor}', torch=str(torch.__version__),
                          cuda=torch.version.cuda, torch_arches=torch.cuda.get_arch_list())
        for small, case in cases(args, index or 0):
            row = {}
            report['cases'].append(row)
            run_case(args, device, torch, row, small, case)
        if torch is not None:
            report['peak_tensor_bytes'] = torch.cuda.max_memory_allocated(device)
    except Exception as exc:
        report['error'] = f'{type(exc).__name__}: {exc}'
    report['seconds'] = perf_counter() - start
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--smoke', action='store_true')
    mode.add_argument('--full', action='store_true', help='run smoke, then large device cases')
    parser.add_argument('--scalar', action='store_true', help='smoke only, no PyTorch needed')
    parser.add_argument('--devices', default='all', help='all visible CUDA devices or 0,1,...')
    parser.add_argument('--workload', choices=['words', 'ring', 'both'], default='both')
    parser.add_argument('--seed', type=int, default=20261227)
    parser.add_argument('--workers', type=int, default=4, help='native actor lanes per GPU')
    parser.add_argument('--repeat', type=int, default=1, help='independent large seeds per GPU')
    parser.add_argument('--bin-dir', type=Path, default=Path('build/oracle'))
    parser.add_argument('--scratch', type=Path, default=Path('build/oracle'))
    args = parser.parse_args()
    if args.full and args.scalar:
        parser.error('--scalar requires --smoke')
    if not (1 <= args.workers <= 64 and args.repeat > 0):
        parser.error('require 1..64 workers and positive repeat count')
    start = perf_counter()
    report = dict(mode='full' if args.full else 'smoke', ok=False)
    try:
        if sys.byteorder != 'little':
            raise RuntimeError('little-endian host required')
        args.scratch.mkdir(parents=True, exist_ok=True)
        args.bin_dir = args.bin_dir.resolve()
        names = ['words', 'ring'] if args.workload == 'both' else [args.workload]
        report['native_sha256'] = {name: sha256((args.bin_dir / name).read_bytes()).hexdigest()
                                   for name in names}
        if args.scalar:
            indices = [None]
        else:
            import torch
            count = torch.cuda.device_count()
            indices = (list(range(count)) if args.devices == 'all' else
                       [int(i) for i in args.devices.split(',')])
            if not indices or len(set(indices)) != len(indices) or min(indices) < 0 or max(indices) >= count:
                raise RuntimeError(f'invalid GPU selection {args.devices!r}; {count} visible devices')
        if len(indices) == 1:
            runs = [run_device(args, indices[0])]
        else:
            with ProcessPoolExecutor(len(indices), mp_context=get_context('spawn')) as pool:
                jobs = [pool.submit(run_device, args, i) for i in indices]
                runs = [job.result() for job in jobs]
        rows = [row for run in runs for row in run['cases']]
        report.update(devices=runs, ok=all('error' not in run for run in runs),
                      checked_words=sum(r.get('checked_words', 0) for r in rows),
                      mix_iterations=sum(r.get('mix_iterations', 0) for r in rows),
                      actor_turns=sum(r.get('actor_report', {}).get('delivered', 0) for r in rows))
    except Exception as exc:
        report['error'] = f'{type(exc).__name__}: {exc}'
    report['seconds'] = perf_counter() - start
    print(json.dumps(report, indent=2))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
