# Structured tasks

`async f(args)` evaluates the arguments once, in source order, before starting the pure function `f`. Store the handle in a fresh local. Join that handle exactly once with `await` in the same lexical block. An outstanding handle cannot escape that block or cross a yield or return. Joins can occur in a different order from launches.

```enoch
○ plus(x,y) § ●==x+y{x+y}

►() § ●==0{
 a←◇ plus(20,22)
 b1←◇ plus(6,7)
 right←◆ b1
 left←◆ a
 ✔ left==42&&right==13
 ★(left+right)
}
```

For any execution that returns normally, the result equals the value computed with the original arguments. The argument expressions may have effects in the caller. A worker cannot perform external operations. An expression that may print, consume input or launch a host process is rejected as a task target. Nested pure computations remain possible.

## Native execution

Each parent may have eight scalar jobs in flight. An integer, boolean or binary64 result occupies one word. A separate flag distinguishes an in-flight job from an inline answer, leaving every bit pattern available as a result. Strings, records and vectors return inline to preserve their storage. Nested jobs, actor turns and launches above the budget also run inline.

| Target and mode | Scalar job when a worker is available |
| --- | --- |
| Linux ARM64 or AMD64, ordinary build | OS thread with its own stack, context and arena |
| Linux, traced build | Child process with a shared result page |
| Darwin ARM64 | Child process with a shared result page |

The [process path](../bootstrap/lowerasync.en) inherits arguments through copy-on-write. The parent stores a PID and the child stores its result in a separate word on the shared page. A wait retries interruption, checks the child's status and releases the page. A failed fork releases the page before falling back to inline evaluation.

### Linux threads

The [Linux path](../bootstrap/lowerthread.en) uses the raw [`clone` system call](https://man7.org/linux/man-pages/man2/clone.2.html) with `CLONE_THREAD`, `CLONE_VM`, `CLONE_SIGHAND`, `CLONE_FS`, `CLONE_FILES`, `CLONE_SYSVSEM`, `CLONE_PARENT_SETTID` and `CLONE_CHILD_CLEARTID`. The kernel receives the child TID address in the fourth argument on AMD64 and the fifth on ARM64. No C library, dynamic loader, pthread library or TLS setup is required. The syscall numbers follow the kernel's [AMD64 table](https://github.com/torvalds/linux/blob/master/arch/x86/entry/syscalls/syscall_64.tbl) and [generic table](https://github.com/torvalds/linux/blob/master/scripts/syscall.tbl).

The parent reserves a zero-filled private anonymous mapping with no initial access and grants read/write access to the header and stack separately. The middle 128 KiB stays inaccessible. There is no eager page population or swap-reservation override. Linux provides [demand-backed anonymous memory](https://www.kernel.org/doc/html/latest/admin-guide/mm/concepts.html). Its [commit policy](https://www.kernel.org/doc/html/latest/mm/overcommit-accounting.html) may still account for all writable pages before first use.

| Part of the mapping | Purpose |
| --- | --- |
| First 128 KiB | Private context, publication and wait metadata, root arena, argument snapshot |
| Next 128 KiB | No-access guard wider than the maximum checked frame and linkage record |
| Remainder | Downward-growing worker stack, 128 KiB through 8 MiB |

The [size proposal](../bootstrap/lowerthreadsize.en) walks post-optimization direct calls. It adds the maximum callee depth to the current frame, charging 32 bytes per call including alignment and saved words. It includes the allocator cleanup path and reserves an extra 64 KiB before rounding to a 64 KiB boundary. The [independent checker](../bootstrap/certthreadstack.en) starts from the decoded target and proves that each reduced budget covers every call, matching frame exit and local branch. Recursion, indirect calls, and analyses exceeding 128 levels or 512 visits retain the 8 MiB default. That fallback still requires adequate stack space. The guard does not make unbounded recursion safe.

The parent copies argument words into the mapping before publication. The worker receives immutable references to earlier storage. Its own context starts with an independent 1 KiB root, forces copy-on-append even when a vector has spare capacity, and prevents nested worker launches. A [separate dependency check](../bootstrap/certthreadborrow.en) requires every asynchronous target to belong to a transitively effect-free set. The parent may rebind its local variables, but cannot overwrite the captured prefix through an Enoch operation.

The parent temporarily masks asynchronous signals around clone and restores its original [signal mask](https://man7.org/linux/man-pages/man2/sigprocmask.2.html) on both return paths. A failed reservation, guard setup, mask setup or clone falls back to inline evaluation after releasing any acquired mapping. The child releases descendant arena blocks and the remaining cached block before publishing success. ARM64 uses acquire and release instructions. AMD64 uses aligned loads and stores under its memory ordering rules.

A join samples the kernel's [clear-on-exit TID](https://man7.org/linux/man-pages/man2/set_tid_address.2.html). A [futex wait](https://man7.org/linux/man-pages/man2/FUTEX_WAIT.2const.html), signal, timeout or race leads back to the same sample. If waiting is unavailable, the join briefly sleeps and retries. Only TID zero permits reclaiming the stack. The parent acquires completion, copies the scalar, releases the whole mapping and checks the completion status. Missing success, broken accounting or failed cleanup takes a fatal path. The worker uses the raw Linux [single-thread exit](https://man7.org/linux/man-pages/man2/_exit.2.html). A fatal thread-protocol failure requests group exit.

## Checks and limits

The [task events](../bootstrap/certjobevent.en) compare guarded launches and joins, target identity, argument words, result type, slot and workspace. A slot-specific handle may span a loop. The [frame checker](../bootstrap/certjobmachine.en) protects its flag and rejects control transfers across a task packet. [Process checks](../bootstrap/certjobcode.en) and [thread checks](../bootstrap/certthreadcode.en) validate their respective execution and fallback paths against the decoded instructions. A malformed call cannot select a more permissive checker by changing its packet length.

The [task scheduling model](../bootstrap/certjoblaw.en) checks the active budget and mapping accounting. [Linux ownership proofs](../bootstrap/certthreadlaw.en) and the [thread replay](../bootstrap/certthreadreplay.en) check argument capture, append separation, stack and metadata bounds, signal bits, publication slots, cleanup and the condition for release. These checks assume fresh nonoverlapping mappings, valid immutable source objects, a correct allocator, and the documented syscall and hardware memory semantics. They do not prove kernel behavior, physical-memory availability, thread scheduling fairness or completion deadlines.

## Exercises

~~~sh
bin/enoch run tests/backend-tasks.en
bin/enoch run tests/backend-generators.en
bin/enoch run tests/backend-threads.en
bin/enoch run examples/parallel.en
bin/enoch run tests/backend-effect-guards.en
~~~

The [task fixture](../tests/backend-tasks.en) launches ten jobs, joins out of order and checks scalar and reference results. The [generator fixture](../tests/backend-generators.en) carries pending jobs through loops and joins them before suspension. The [thread fixture](../tests/backend-threads.en) covers a recursive fallback stack and concurrent appends to aliases of the same immutable prefix. The [negative tests](../tests/backend-effect-guards.en) modify instructions, relink and reseal the images, then require rejection. Changed images are never executed.

### Observe live Linux workers

~~~sh
bin/enoch build tests/linux-thread-memory.en -o build/thread-memory
build/thread-memory 240000000
~~~

The [Linux probe](../tests/linux-thread-memory.en) samples `/proc/self/status` and `/proc/self/smaps_rollup`. Its argument controls the length of the worker loop. A slow host or a small iteration count can let a worker finish before the sample. `VmSize` measures reserved virtual space, and the rollup reports resident pages. System-wide `Committed_AS` includes other processes and is a different measure.

A two-vCPU Linuxkit 5.15.49 ARM64 guest produced these measurements in KiB with eight jobs. Actual sizes depend on the program, kernel and host.

| Sample | Threads | VmSize | Resident | Anonymous resident |
| --- | ---: | ---: | ---: | ---: |
| Before | 1 | 176 | 36 | 8 |
| During | 9 | 3,248 | 100 | 72 |
| After all joins | 1 | 176 | 36 | 8 |

Eight small stacks and their headers and guards reserved 3,072 KiB. Resident anonymous memory increased by 64 KiB. In a separate stopped-worker sample, the guest's global commitment increased from 13,284 to 15,476 KiB and returned to 13,296 KiB. All eight guard ranges remained inaccessible. Stop/continue and forced mapping, clone and worker-allocation failures were exercised separately. AMD64 execution used an x86-64 user-mode emulator inside the ARM64 guest. The emulator's own thread and memory use prevent direct comparison with native ARM64 memory figures.
