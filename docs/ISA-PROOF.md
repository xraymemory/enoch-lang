# Processor conditions and syscall packets

Two checks connect the selected virtual instructions to the processor model.

* For each image, [packet validation](../bootstrap/certpackets.en) first checks the ordinary inverse decoder. A [second reader](../bootstrap/certisapacket.en) independently extracts arithmetic fields from the executable bytes for the operations below. Either rejection stops the build, including for a packet in a retained routine with no callers.
* The separate [architecture proof](../bootstrap/certisalaw.en) imports the same [register and condition tables](../bootstrap/certisacode.en) and arithmetic reader. It checks the transition for arbitrary inputs, including aliases and the minimum signed word. Its obligations can be replayed without compiling a user program. There is no dependency on the emitter or a platform assembler.

| Packet family | Virtual operations | Checks |
| --- | --- | --- |
| Frame entry and exit | 1 and 2 | Save layout, stack alignment, immediate and register adjustments |
| Return, direct jump and calls | 3, 34, 37 and 38 | Link register, return address, register or displacement, signed target |
| Single memory access | 8 through 15 | Base and source registers, displacement, direction, width and zero extension |
| Signed and unsigned integer comparisons | 27 through 33 | Comparison operands, target register, flags, condition and canonical result bit |
| Zero and nonzero branches | 35 and 36 | Tested register, condition polarity, fallthrough length and destination |
| Supervisor calls | 39 | Call number, argument placement, return path and preserved context |
| AArch64 conditional branch | 56 | Operand order, predicate, target and fallthrough |
| AArch64 acquire and release | 60 and 61 | Order tag, aligned word, original base and value |
| AArch64 paired memory access | 63 and 64 | Two ordered addresses, distinct load targets and pre-state sources |
| AArch64 conditional select | 62 | Predicate and both alternatives, including XZR |

## Comparison semantics

The [subtraction model](../bootstrap/certisaflags.en) splits each input into a sign bit and a nonnegative 63-bit low part. AArch64 adds the complement of the right operand with carry-in one. AMD64 propagates a borrow. The proof derives both top columns and the low part of the wrapping result. Overflow is the difference between the incoming and outgoing carries or borrows at the top bit. For any inputs the corrected sign gives signed less-than. AMD64 borrow and the complement of AArch64 carry give unsigned less-than.

The [condition proof](../bootstrap/certisacond.en) relates those flags to each admitted condition number and to the exact SMT predicate name selected by the machine interpreter. It covers the inverted condition of [AArch64 CSET](https://www.scs.stanford.edu/~zyedidia/arm64/cset_csinc.html) following [SUBS](https://www.scs.stanford.edu/~zyedidia/arm64/subs_addsub_shift.html), and the [AMD64 SETcc](https://www.felixcloutier.com/x86/setcc) write to AL followed by a zero-extending move. The [register proof](../bootstrap/certisareg.en) checks that the low-byte write cannot clobber a logical input and that a target alias observes the pre-comparison values. X31 means zero in the admitted compare and select forms. The saved stack address remains unchanged.

The [branch proof](../bootstrap/certisabranch.en) interprets both zero-test sequences. On AArch64 the opposite test can skip an unconditional branch. On AMD64 a register tested against itself supplies the zero flag. The [field checks](../bootstrap/certisafields.en) reconstruct the actual branch displacement, the operand bits of AArch64 comparison words and the REX and ModRM fields used on AMD64.

## Calls and stack frames

The [call reader](../bootstrap/certisacall.en) independently recovers direct branch displacements, register-indirect targets and returns. The [link proof](../bootstrap/certisacalllaw.en) allows an arbitrary image base in the stated address range. The target of a direct jump is relative to the ARM instruction address or the end of the AMD64 instruction. A call records the address immediately following the instruction. A register-indirect call reads the target before creating the return link. The calling code remains responsible for supplying an authorized code pointer.

Let `S` be a 16-byte aligned caller stack address just before a call, and let `N` be the certified local size. The [frame reader](../bootstrap/certisaframe.en) checks each SP adjustment. The [stack proof](../bootstrap/certisastack.en) derives the following positions for a regular framed call.

| Location | AArch64 | AMD64 |
| --- | --- | --- |
| Entry SP | `S` | `S - 8` |
| Local frame base | `S - 16 - N` | `S - 32 - N` |
| Saved context | `S - 16` | `S - 32` |
| Second saved word | Return link at `S - 8` | Entry SP at `S - 24` |
| Return address | X30 on entry | Word at `S - 8` |

On AArch64, [BL](https://www.scs.stanford.edu/~zyedidia/arm64/bl.html) or [BLR](https://www.scs.stanford.edu/~zyedidia/arm64/blr.html) supplies X30. A pre-indexed [store pair](https://www.scs.stanford.edu/~zyedidia/arm64/stp_gen.html) saves X19 and X30. The size adjustment uses immediate parts or a materialized value in X9. Every intermediate SP at an adjustment boundary must remain aligned. A post-indexed [load pair](https://www.scs.stanford.edu/~zyedidia/arm64/ldp_gen.html) restores the context and link.

On AMD64, [CALL](https://www.felixcloutier.com/x86/call) pushes a return address. The entry sequence retains the original RSP in R11, clears the low four bits of RSP, and pushes R11 and R15. The proof checks the alignment mask for both possible low nibbles of an eight-byte-aligned entry. On exit, [POP](https://www.felixcloutier.com/x86/pop) restores the saved RSP before [RET](https://www.felixcloutier.com/x86/ret) reads the caller address.

For every offset and width within the local extent, the proof shows that even an unaligned byte range ends before the saved context. A separate argument follows an arbitrary aligned word through the call, saves, arbitrary changes below the control area and return. In particular the caller's SP, context and continuation are restored. The induction for [Linux thread stack budgets](TASKS.md) compares every accepted frame prefix with the conservative charge of 32 bytes plus local space per level.

The frame theorem assumes available stack storage, a valid caller, matched frame sizes, a returning body that reaches its epilogue with the local SP, and preservation of the saved words. The compiler checks ordinary local access and control flow separately. The theorem does not establish termination, stack sufficiency for arbitrary recursion, or validity of a raw function pointer.

## Effective addresses and memory widths

The [ARM address reader](../bootstrap/certisaaddress.en) distinguishes scaled unsigned immediates, signed nine-bit byte offsets and unshifted X9 offsets. These are different encodings of [LDR](https://www.scs.stanford.edu/~zyedidia/arm64/ldr_imm_gen.html), [LDUR](https://www.scs.stanford.edu/~zyedidia/arm64/ldur_gen.html) and [register addressing](https://www.scs.stanford.edu/~zyedidia/arm64/ldr_reg_gen.html), with corresponding store forms. A scaled immediate is multiplied by the transfer width exactly once. An unscaled offset is sign-extended. The single-word packets cannot update their base as a side effect.

The [AMD64 reader](../bootstrap/certisaamdmem.en) recovers width and direction from [MOV](https://www.felixcloutier.com/x86/mov) and [MOVZX](https://www.felixcloutier.com/x86/movzx). It checks REX extensions, the halfword override, register numbers and the SIB form with no index. It excludes a RIP-relative operand in a base-register slot. Displacements of one or four bytes are signed. Larger offsets use private RAX. A positive offset from 2³¹ through 2³²−1 can be materialized by the zero-extending move to EAX or a full-width move to RAX. Both readers require the actual value to agree.

The [byte proof](../bootstrap/certisabytes.en) divides a signed 64-bit word into eight little-endian octets. It proves reconstruction, uniqueness and the precise effect of a narrow round trip. Loading 1, 2 or 4 bytes preserves exactly those bytes and clears the high part. The [register and memory relation](../bootstrap/certisamemorylaw.en) derives the effective address from the original register state, including when a load overwrites its own base. A store changes an arbitrary watched byte exactly when that byte lies in its selected interval. Other bytes are untouched.

The [pair and ordering proof](../bootstrap/certisapairlaw.en) uses the same pre-state address for both eight-byte transfers, even when a destination equals the base. It allows repeated store sources and rejects coincident load destinations. [LDAR](https://www.scs.stanford.edu/~zyedidia/arm64/ldar.html) and [STLR](https://www.scs.stanford.edu/~zyedidia/arm64/stlr.html) retain distinct acquire and release tags. The proof requires a mapped interval of the correct access type and appropriate alignment. It assumes the processor and surrounding synchronization protocol supply the specified observation order. It makes no atomicity claim about a pair transfer.

## Operating-system handoff

The [service reader](../bootstrap/certisaservice.en) checks the call number directly from the packet. It follows the AArch64 halfword positions and validates their increasing order. It distinguishes the zero-extended, sign-extended and full-width AMD64 immediate forms.

On Linux the theorem checks all six argument positions against the [syscall convention](https://man7.org/linux/man-pages/man2/syscall.2.html). In particular, AMD64 must copy the third argument from RBX to RDX before the transition and copy the return from RAX to RDI afterwards. The kernel controls the result. The model allows the [raw clone](https://man7.org/linux/man-pages/man2/clone.2.html) child to receive a requested nonzero stack in place of its inherited stack. A parent, failed launch or child with no requested stack retains the old stack.

On Darwin the reader checks X16 and the supervisor-call immediate. The [XNU return convention](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/dev/arm/systemcalls.c) supplies the carry flag on error. The proof checks that [CSNEG](https://www.scs.stanford.edu/~zyedidia/arm64/csneg.html) makes the positive error word negative. A failed fork bypasses the parent/child test. On success the [fork discriminator](https://github.com/apple-oss-distributions/xnu/blob/main/libsyscall/custom/__fork.s) in X1 selects the child’s zero return or preserves the parent’s PID.

These are conditional statements about returning calls. The proof assumes the kernel supplies the documented result registers, error convention, protected context and stack behavior. Other allowable kernel outputs are arbitrary. Nonreturning calls such as a successful exec have no subsequent user-mode result to check. See also the [solver and file checks](IO-PROOF.md).

## Boundaries and reproduction

The proof depends on the semantics of the listed instructions, the byte reader, the verifier and its solver. The remaining packet families continue to use the original inverse decoders and their existing checks. This argument does not model a complete processor, exception behavior, cache timing, a full kernel or floating-point flags. The [backend proof](BACKEND-PROOF.md) records the wider assumptions.

~~~sh
bin/enochc verify bootstrap/certisalaw.en -o build/processor.smt2
bin/enoch-replay build/processor.smt2
bin/enoch run tests/backend-packets.en
~~~

The [packet controls](../tests/backend-packets.en) require both readers to accept the original bytes and independently reject one-bit changes that alter the operation. The zero-offset scaled and unscaled ARM addresses differ only at bit 24. Both readers must accept that alternative when its address and width match. They cover frame sizes through 2,147,483,632 bytes, direct and register-indirect control flow, every comparison, high-register encodings, source and target aliases, zero-register selection, syscall immediate widths, and each architecture’s baseline and extended runtime tables. Altered packets are inspected only.
