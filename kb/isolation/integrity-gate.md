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
- Below that level, `take()` is refused as misuse (`kZeroCopyForbidden`). The subscriber reads with `take_copy()`, or
  with `TypedSubscriber::take_snapshot()`, which copies the used bytes into a reusable private `Snapshot` and then
  validates the copy. Nothing can change between the check and the use.
- Why: checking a shared buffer proves nothing about the next read if the publisher can still write it.
- Limit: the declared integrity is a claim. It decides whether zero copy is allowed; nothing verifies it.

## Sealed publishing (`kSealPublished`, zidl `seal = true`)
- Buffers become page-sized. `publish()` makes a buffer read-only for the publisher too (`mprotect`), and `loan()`
  makes it writable again.
- Cost: two `mprotect` calls per sample, plus the TLB invalidation they cause.
- Gap: the results of `mprotect` are not checked yet. If the kernel refused one (for example at the limit on memory
  mappings), a published buffer would stay writable, or a loaned one read-only.

## Evidence
- [`communication/subscriber.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/subscriber.hpp)
  (`take`, `take_copy`),
  [`typed/typed.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/typed/typed.hpp) (`take_snapshot`),
  [`posix/pages.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/posix/pages.hpp).
- Tests: `typed_a_strict_subscriber_reads_a_lower_integrity_publisher_only_through_snapshots`,
  `posix_sealed_publishing_makes_a_published_buffer_read_only_for_the_publisher`. MVPs `mixed_integrity`,
  `sealed_publishing`.

## Links
- child_of → [Freedom from interference](README.md)
- related → [Variable size](../typed/variable-size.md)
- related → [Misuse and loans](../protocols/misuse-and-loans.md)
