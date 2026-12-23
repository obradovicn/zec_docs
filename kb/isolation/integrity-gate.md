---
id: iso-integrity-gate
type: permanent
tags: [isolation, integrity, sealing]
---
# Integrity gate and sealed publishing

> **In one line:** a subscriber reads in place only from a publisher that declares at least the integrity it needs;
> otherwise it reads checked private copies. Sealing makes published buffers read-only for the publisher as well.

## The gate
- Levels: `Integrity::kQM < kA < kB < kC < kD`. The publisher writes its `kIntegrity` into its header; a subscriber
  states what it needs with `Options::zero_copy_integrity` (default `kQM`, which allows everything).
- Below that level, `take()` is refused as misuse (`kZeroCopyForbidden`). The subscriber reads with `take_copy()`,
  which copies the sample into private memory. A generated `zc::idl::Reader` takes such a snapshot and checks the
  copy before the application sees it. Nothing can change between the check and the use.
- A partial snapshot of the IDL layer also starts with `take()`: it copies the header and the columns read, gives the
  buffer back, and checks the copy. Its `zero_copy_integrity` is therefore the publisher's level, and the
  application sees only the copy ([snapshots and checks](../typed/snapshots-and-checks.md)).
- Why: checking a shared buffer proves nothing about the next read if the publisher can still write it.
- Limit: the declared integrity is a claim. It decides whether zero copy is allowed; nothing verifies it.

## Sealed publishing (`kSealPublished`; in the IDL, a `zec_direct` transport with `seal = true`)
- Buffers become page-sized. `publish()` makes a buffer read-only for the publisher too (`mprotect`), and `loan()`
  makes it writable again.
- Cost: two `mprotect` calls per sample, plus the TLB invalidation they cause.
- Gap: the results of `mprotect` are not checked yet. If the kernel refused one (for example at the limit on memory
  mappings), a published buffer would stay writable, or a loaned one read-only.

<<<<<<< Updated upstream
=======
## Reading in place from a lower integrity
- Possible only with `zero_copy_integrity` at or below the publisher's level. In the IDL a subscriber states it
  (`snapshot = false`), and zidl then requires the channel's transport to seal in every deployment where the
  subscriber reads below its level ([snapshots and checks](../typed/snapshots-and-checks.md)).
- The seal makes a write after `publish()` fault in the publisher. It does not stop a buffer that corrupted
  bookkeeping lends again while a reader still reads it; a generation per buffer, checked by the reader after use,
  would detect that.
- The reader's code must read each count and each value once.
- ASan detects neither case: the pool is valid memory, and ASan runs only in tests.

>>>>>>> Stashed changes
## Evidence
- [`communication/subscriber.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/subscriber.hpp)
  (`take`, `take_copy`),
  [`zc/idl/io.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/idl/io.hpp) (`Reader::take`),
  [`posix/pages.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/posix/pages.hpp).
- Tests: `idl_plain_c_reads_in_place_and_as_snapshot`, `idl_columns_read_in_place_and_as_partial_snapshot`,
  `posix_sealed_publishing_makes_a_published_buffer_read_only_for_the_publisher`. MVPs `mixed_integrity`,
  `sealed_publishing`.

## Links
- child_of → [Freedom from interference](README.md)
- related → [Snapshots and checks](../typed/snapshots-and-checks.md)
- related → [Misuse and loans](../protocols/misuse-and-loans.md)
