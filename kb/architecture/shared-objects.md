---
id: arch-shared-objects
type: permanent
tags: [architecture, memory, isolation]
---
# Shared objects

> **In one line:** a topic lives in four kinds of objects, and each shared word in them has exactly one writer;
> the latest-delivery mailbox is the only word that two parties write.

| Object | Contents | Written by | Read by | Between processes |
|---|---|---|---|---|
| Publisher block | tag, header (state, incarnation, integrity, type id, topic), one `Slot` for each subscriber | publisher | subscribers | sealed memfd; subscribers get a read-only descriptor |
| Pool | tag, `kPool` buffers of `kBufferSize` bytes | publisher (the application through loans) | subscribers | as above |
| Subscriber block | tag, `join_epoch`, `leave_epoch`, `delivery`, `wakeups`, `sleeping`, the used ring | its subscriber incarnation | publisher | created by the client; the publisher maps it read-only |
| Mailbox | tag, one 64-bit word | publisher and that one subscriber | both | created per slot by the server; read-write for both |

## A slot's part of the publisher's block (`Layout::Slot`)
Each group is on its own cache line:
- `status`: `(epoch << 32) | SlotPhase`, one load tells a subscriber whether it is still served;
- `wake`: the futex word for `wait_for()`;
- `dropped`, `superseded`: the loss counters;
- `desc[kRing]`, `avail`: the descriptor table and the avail ring;
- `seq[kRing]`: exact sample numbers, used only behind a long-gap tag.

## Details
- Every object starts with a `Tag` (magic `kMagic`, kind, layout version `kLayoutVersion`, fingerprint, size).
  `Layout::check()` verifies it before anything is used.
- The fingerprint covers every configuration value, every object size and the cache line. Parties built with
  another Config or library version refuse each other instead of misreading each other.
- Shared memory holds offsets, never pointers. A reader copies shared words once, whole aligned words at a time
  (`load_once`), into private memory before it checks them.
- Every subscriber incarnation brings a new subscriber block and mailbox, so a zombie can only write into its own
  abandoned objects.

## Evidence
- [`memory/layout.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/memory/layout.hpp),
  [`memory/words.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/memory/words.hpp),
  [`memory/checked_load.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/memory/checked_load.hpp)
- Tests: `posix_a_subscriber_process_reads_in_place_and_cannot_write_anything_shared`,
  `posix_a_received_object_can_be_neither_resized_nor_written`,
  `direct_attach_refuses_objects_that_are_not_what_the_layout_expects`, and the layout pin in
  `tests/direct/memory/test_layout.cpp`.

## Links
- child_of → [Architecture](README.md)
- related → [Hazards](../isolation/hazards.md)
- related → [Latest delivery](../protocols/latest-delivery.md)
