---
id: kb-decisions
type: structure
tags: [index, decisions]
---
# Decisions

> **In one line:** every design decision that shapes the library, with the reason it was made and the note that
> explains it.

| # | Decision | Why | More |
|---|---|---|---|
| 1 | Memory is split by writer: every shared word has one writer; the latest mailbox is the only exception. | A party can corrupt only what it writes; everybody else maps it read-only. | [shared objects](architecture/shared-objects.md) |
| 2 | Every subscriber incarnation gets fresh objects and a new epoch. | Nothing an old incarnation does can reach its successor; shared memory is never re-initialised under a party. | [membership](protocols/membership.md) |
| 3 | A slot is recovered only with a proof of death; a subscriber that breaks the protocol is cut off at once. | Taking buffers from a live subscriber would harm it; an offender can only harm itself. | [membership](protocols/membership.md) |
| 4 | The pool holds at least `kSubscribers × kGrant + kWorking` buffers, checked at compile time (`kOvercommit` opts out). | A subscriber that holds its whole grant can never starve the publisher or the others. | [returns and grant](protocols/returns-and-grant.md) |
| 5 | Misuse is refused and counted, or trapped, never executed; loans and samples are move-only RAII types with generations. | API misuse must not become undefined behaviour in the shared bookkeeping. | [misuse and loans](protocols/misuse-and-loans.md) |
| 6 | `publish()` takes the buffer's address from the validated buffer id, never from the loan's data pointer. | The id is checked against the ledger; the pointer is only the application's cache. | [misuse and loans](protocols/misuse-and-loans.md) |
| 7 | Sample numbers ride in the descriptor's 16-bit tag; a side table is used only for gaps of 65535 or more. | Numbering costs no extra cache line; a separate table cost 55 to 60 ns per hop. | [design for speed](performance/design-for-speed.md) |
| 8 | Returns are collected in batches of `min(8, grant)`. | The subscriber's used ring stays in its own cache; the pool never needs the returns sooner. | [design for speed](performance/design-for-speed.md) |
| 9 | Latest delivery uses a revocable mailbox word, not the avail ring. | Replacing an untaken sample needs an atomic exchange; a ring cannot take a posted sample back. | [latest alternatives](protocols/latest-alternatives.md) |
| 10 | A stopping publisher marks serving slots `kStopped`. | Subscribers first take what was delivered, then learn that the publisher is gone. | [publisher stop](protocols/publisher-stop.md) |
| 11 | Zero copy only from a publisher of sufficient integrity; checked copies otherwise. | Checking a buffer the publisher can still write proves nothing about the next read. | [integrity gate](isolation/integrity-gate.md) |
| 12 | Variable size is bounded: a fixed part plus an arena in one buffer, with offsets instead of pointers, read through checked views. | Fixed memory, samples valid in every mapping, and readers that never step outside a sample. | [variable size](typed/variable-size.md) |
| 13 | Keep the own IDL (zidl) rather than adopt Cap'n Proto. | Bounded types, no allocation, no exceptions, a small safety case. | [IDL options](typed/idl-options.md) |
| 14 | Eight units with an include rule; `Publisher` and `Subscriber` are facades over small classes that return results. | Each fact has one owner, there are no include cycles, and no component calls back into the code that found a fault. | [units](architecture/units.md), [components](architecture/components.md) |
| 15 | A subscriber takes any free slot unless it pins one. | Subscribers need not agree on slot numbers; pinning remains for addressing by slot. | [slots](architecture/slots.md) |
| 16 | The documentation is generated from the sources, fails to build when they disagree, and describes the current design only. | Documentation cannot drift from the code unnoticed, and there is no history to confuse readers. | [documentation generators](project/docs-generators.md) |
| 17 | The library and its documentation are two repositories: zec_direct and zec_docs. | The library repository holds only what a user builds; the documentation is published from its own repository. | [layout](project/layout.md) |
| 18 | In the IDL, a publisher declares no write set, and a subscriber's read set is optional (default: every field). | A publisher writes the whole sample anyway; a read set pays only for large samples read through snapshots, or for a layout chosen for its readers. | [IDL options](typed/idl-options.md) |
| 19 | The IDL describes topics in six kinds of files: model, representation, channel, publishers and subscribers, transport, deployment. Room for subscribers is stated on the topic, not on the transport. | Each file is written by whoever knows its contents; a transport holds only what many topics share, and room depends on one topic in one deployment. | [IDL options](typed/idl-options.md) |

## Links
- child_of → [Knowledge base](README.md)
