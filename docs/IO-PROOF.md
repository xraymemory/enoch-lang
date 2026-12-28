# Read, write and solver checks

When a linked image includes `write`, `readAll` or `solve`, the [machine gate](../bootstrap/certioproof.en) adds one `io_bad` challenge per image. A plain writer includes only the write obligations. The checker uses the decoded instructions, the actual stack locations and the target's syscall convention. It compares register values, load and store addresses, stored values, control flow, kernel arguments and result checks. Ordinary [external effect comparisons](EFFECTS.md) and runtime ABI checks still apply.

A malformed transition stops construction. The solver must report a consistent base context and no satisfying assignment to the mismatch query. An inconclusive reply blocks publication. The checker's own formulas use symbolic words. No caller-supplied text becomes a solver expression.

## Transfer progress

The [writer](../bootstrap/certiowrite.en) issues a call only while bytes remain. A positive reply advances the pointer by exactly the accepted byte count and decreases the remaining count by the same amount. The exclusive end stays fixed. An interrupted call retries with the original pointer and count. A zero reply with bytes outstanding, or any other error, fails. The model allows [partial writes](https://man7.org/linux/man-pages/man2/write.2.html).

The [reader](../bootstrap/certioread.en) reserves storage before requesting bytes. A successful query for the current offset requires restoring that offset after the end query. A positive remaining size above 32 MiB is rejected. A smaller positive size provides a reservation hint. A failed initial [seek](https://man7.org/linux/man-pages/man2/lseek.2.html) still permits reading a stream. A changing file need not match its earlier size.

Each [read](https://man7.org/linux/man-pages/man2/read.2.html) requests the smallest of the available space, 65,536 bytes and the allowance remaining through the first byte above 32 MiB. An interruption retries, a positive short reply continues, and only a zero reply signals EOF. Exactly 32 MiB is valid. One more byte causes failure.

The arithmetic check uses arbitrary available space and any positive allowance. It proves that clipping is positive exactly when space exists and that the request never exceeds any of its three bounds. A second fact covers every positive transfer through the remaining allowance. A third characterizes the excess-byte decision for every possible resulting count. Substituting the decoded values gives the complete read step without making the proof depend on particular buffer addresses.

The [growth and completion checks](../bootstrap/certioreceive.en) require a full buffer before requesting a larger one. The prefix transfers into a disjoint successor. Only after copying can the old scratch block be unlinked and released. The original caller block always survives. On success the aligned commitment fits the existing reservation and a view exposes exactly the received bytes. On failure the saved cursor is restored before constructing an error with empty data.

The [finite trace proofs](../bootstrap/certiolaw.en) track the position of an arbitrary byte through a sequence of partial writes. The [input proof](../bootstrap/certioreadlaw.en) records the endpoint after each valid read or retry. Its published length stays zero through an unfinished prefix, a failed read or a failed size check. The [ownership proof](../bootstrap/certarenaownership.en) establishes space for growth, preservation of old intervals and the order of copying and reclamation. These are safety statements over finite prefixes. A blocked kernel call or endless sequence of interruptions need never complete.

## File paths and publication

The [path observer](../bootstrap/certiopath.en) checks the requested allocation, byte loads and stores, first embedded zero and final terminator. A valid kernel path contains 1 through 4,095 nonzero bytes. No text encoding is required. The [path proof](../bootstrap/certiofilelaw.en) follows an arbitrary input byte, proves prefix equality after concatenation and excludes any new slash in the appended decimal PID and fixed suffix.

The temporary-file helper forms its name from the supplied prefix, decimal process ID and suffix. The observer checks the conversion and concatenation calls, the read/write open, exclusive creation and requested mode of 0600. A pre-existing name must fail under the ordinary [open contract](https://man7.org/linux/man-pages/man2/open.2.html). [Darwin](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/fcntl.h) and [Linux](https://github.com/torvalds/linux/blob/master/include/uapi/asm-generic/fcntl.h) encode those flags differently.

Both [file readers](../bootstrap/certiofile.en) must pass the opened descriptor to the bounded reader and return its result through the cleanup path. Standard input uses descriptor 0. Standard error writes to descriptor 2. The [checker](../bootstrap/certiofileproof.en) requires the relevant children of each linked helper.

A save must reject a mode outside 0 through 511 or an invalid path before creating a temporary file. Once creation succeeds, the only route to [rename](https://man7.org/linux/man-pages/man2/rename.2.html) follows a complete payload write, a successful [mode update](https://man7.org/linux/man-pages/man2/chmod.2.html) and a successful close. A failure after creation requires a cleanup request for the temporary name. A failed rename reports failure as well. The [transaction proof](../bootstrap/certiofilelaw.en) covers all orders admitted by the state machine, including which operations are skipped. Under stable namespace and ordinary local rename semantics, the destination contains the original bytes on failure and the supplied bytes on success.

The operating system controls permissions, descriptor lifetime, and interference from other processes. The checker cannot guarantee cleanup if unlink itself fails. A successful rename alone gives no promise about surviving a power loss. File and directory [persistence](https://man7.org/linux/man-pages/man2/fsync.2.html) requires separate guarantees.

## Solver submission

The compiler uses the same [runtime path](../bootstrap/syscode.en) to submit proof obligations that an Enoch program reaches through `solve`.

1. The [submission checker](../bootstrap/certiosubmit.en) checks both temporary-file requests, unlink results, the complete script write, the initial rewind and child creation.
2. The [child checker](../bootstrap/certiosolver.en) requires the two open descriptors to be in increasing order. An inherited standard stream may already be closed. A scratch file occupying its destination stays open. Otherwise the child remaps input and closes its original descriptor before installing output. This also covers input occupying descriptor 1 and avoids an invalid equal-descriptor [dup3](https://man7.org/linux/man-pages/man2/dup.2.html) on Linux ARM64. The ordinary assumption is that each [open](https://man7.org/linux/man-pages/man2/open.2.html) picks the lowest available number and no independent agent changes the descriptor table between the opens.
3. The child must use the reviewed executable paths, argument pointers, terminator and environment. Failed setup or failure of all execution attempts exits with status 127.
4. The parent retries an interrupted [wait](https://man7.org/linux/man-pages/man2/wait4.2.html). It requires the exact child PID and all 32 status bits equal to zero. Only then may it rewind the reply file and call the bounded reader. A child can print a valid answer and subsequently fail. That output is discarded.
5. The machine proof [reply checker](../bootstrap/certgate.en) separately verifies the expected count, ordering and polarity of replies. The low-level `solve` primitive treats successful output as bytes.

The kernel must implement the modeled operations, including bounded transfer counts and descriptor semantics. The executable loader, external solver's mathematical correctness, environmental interference and resource availability remain trust assumptions. A parent close request after collecting a reply does not certify that the OS reclaimed its resources. See also [the arena assumptions](ARENA-PROOF.md).

## Reproduce

~~~sh
bin/enochc build tests/backend-solver.en --keep-all -o build/solver-check
build/solver-check
build/solver-check <&-
build/solver-check >&-
build/solver-check <&- >&-
bin/enochc certificate tests/backend-solver.en --keep-all -o build/solver-machine.smt2
bin/enoch-replay build/solver-machine.smt2
bin/enoch run tests/backend-files.en build
bin/enoch run tests/backend-arena.en
~~~

The [file fixture](../tests/backend-files.en) creates its own exclusive scratch directory and checks a conflicting temporary name, binary replacement, failed rename and an embedded zero. The [solver fixture](../tests/backend-solver.en) checks a multi-reply submission, an error after a successful answer, a 65,537-byte echo payload and successful reuse. The [controller](../tests/backend-arena.en) independently checks that changes to the write cursor, clipping, read growth, rollback, child selection, status handling and argument vector cause a semantic disagreement. Altered images are never executed.
