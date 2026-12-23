---
id: kb-decisions
type: structure
tags: [index, decisions]
---
# Decisions

> **In one line:** every design decision that shapes the library, with the reason it was made and the note that
> explains it.

A decision that a later one replaced stays in the table, marked **Superseded by** the later one.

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
| 10 | A stopping publisher marks serving channels `kStopped`. | Subscribers first take what was delivered, then learn that the publisher is gone. | [publisher stop](protocols/publisher-stop.md) |
| 11 | Zero copy only from a publisher of sufficient integrity; checked copies otherwise. | Checking a buffer the publisher can still write proves nothing about the next read. | [integrity gate](isolation/integrity-gate.md) |
| 12 | **Superseded by 22.** Variable size is bounded: a fixed part plus an arena in one buffer, with offsets instead of pointers, read through checked views. | Fixed memory, samples valid in every mapping, and readers that never step outside a sample. | [representations](typed/representations.md) |
| 13 | Keep the own IDL (zidl) rather than adopt Cap'n Proto. | Bounded types, no allocation, no exceptions, a small safety case. | [IDL options](typed/idl-options.md) |
| 14 | Seven units with an include rule; `Publisher` and `Subscriber` are facades over small classes that return results. | Each fact has one owner, there are no include cycles, and no component calls back into the code that found a fault. | [units](architecture/units.md), [components](architecture/components.md) |
| 15 | A subscriber takes any free slot unless it pins one. | Subscribers need not agree on slot numbers; pinning remains for addressing by slot. | [slots](architecture/slots.md) |
| 16 | The documentation is generated from the sources, fails to build when they disagree, and describes the current design only. | Documentation cannot drift from the code unnoticed, and there is no history to confuse readers. | [documentation generators](project/docs-generators.md) |
| 17 | The library and its documentation are two repositories: zec_direct and zec_docs. | The library repository holds only what a user builds; the documentation is published from its own repository. | [layout](project/layout.md) |
<<<<<<< Updated upstream
=======
| 18 | In the IDL, a publisher declares no write set, and a subscriber's read set is optional (default: every field). | A publisher writes the whole sample anyway; a read set pays only for large samples read through snapshots, or for a layout chosen for its readers. | [IDL options](typed/idl-options.md) |
| 19 | The IDL has five kinds of files: model (with plain C, protobuf and SOME/IP derived; for protobuf and SOME/IP, **superseded by 23**), representation, transport, publishers and subscribers, deployment. A channel is one model in one representation on one transport, declared in the deployment; ends name their channels, and every subscriber option but the channel has a default. | Each file is written by whoever knows its contents, and the defaults do the common case; one concept, the channel, replaces channel, topic and connection. | [IDL options](typed/idl-options.md) |
| 20 | zidl is one Lua program: it evaluates, checks and generates, with no intermediate JSON. | The JSON only joined two languages; one language for the files and the tool is simpler to learn, to run and to qualify. | [zidl](typed/zidl.md) |
| 21 | The IDL is a layer, `zc::idl` in `include/zc/idl/`, that uses only `zc::direct`'s public API; the library does not change for it. The layer replaces the typed layer and the Python zidl. | The library and its shared-memory protocol stay unchanged, and with them their review and tests; the IDL can change on its own. | [units](architecture/units.md), [IDL options](typed/idl-options.md) |
| 22 | Every model has a plain C representation: a list or a map keeps a count and room for its maximum, a text its length and its characters. A sample is one struct of fixed size; there is no arena. | The struct means the same in every mapping and needs no offsets and no allocator; the pool is sized for the largest sample anyway. | [representations](typed/representations.md) |
| 23 | Protobuf and SOME/IP, as representations, and gRPC, UDP and SOME/IP, as transports, are placeholders. zidl checks which transport carries which representation; it generates no encoder and computes no message size. An end on such a channel is unconnected. | Nothing needs them yet. Checking them keeps the deployments that name them valid, and their code can follow later. | [IDL options](typed/idl-options.md) |
| 24 | History lives in the layer: the Writer keeps private copies of the last N samples and republishes them to the slot of a new subscriber. `kWorking` is `working + 1`; the pool does not grow. | It needs no library change. Private copies take no buffer of the pool, and one loan more is enough to republish one sample at a time. | [writers and readers](typed/writers-and-readers.md) |
| 25 | A partial snapshot takes the sample in place, copies the header, then copies each column read with the count from the copied header, and checks the copy. Its `zero_copy_integrity` is therefore the publisher's level. It applies to a representation of its own, with a `read` set and no CRC check. | The ground filter of `examples/idl` copies 27% of each sample instead of all of it. The copy agrees with its own counts whatever the publisher does, and the application sees only the checked copy. | [snapshots and checks](typed/snapshots-and-checks.md) |
| 26 | Slots by uid: the Writer's `allow` callback admits only the uids of the generated slot table, and each generated Reader asks for its own slot. Gap: the callback cannot see which slot a client asks for. | It needs no library change: the rendezvous checks the peer's credentials and calls `allow` already. Closing the gap needs a library change. | [writers and readers](typed/writers-and-readers.md), [open issues](open-issues.md) |
| 27 | No grant per slot: one grant, the largest that a subscriber needs, for every slot; the pool is the isolation minimum. | The layer cannot enforce a smaller grant. With latest delivery the library replaces offers inside `publish()`, `held(slot)` cannot tell a pending offer from a taken sample, and leaving a slot out of the `to` mask would break latest delivery. It needs a library change. | [IDL options](typed/idl-options.md), [open issues](open-issues.md) |
| 28 | The header of a column representation keeps only the counts, and no column offsets. | The layout fixes every position, and the layout id, checked at join, guards it. An offset in the sample would be one more value to check. | [representations](typed/representations.md) |
| 29 | A publisher end writes at most one zec_direct channel, and zidl generates no conversion between representations. | A Writer writes one buffer; a second zec_direct channel would need a second write or a conversion. | [IDL options](typed/idl-options.md) |
| 30 | An end that a deployment does not connect stays a member of `Io`, as an `UnconnectedWriter` or `UnconnectedReader`. | One app's code builds for every deployment. | [writers and readers](typed/writers-and-readers.md) |
| 31 | zidl needs Lua 5.4. CMake finds one (`ZC_LUA`, else `lua5.4`, `lua54` or `lua`), or downloads Lua 5.4.7 and builds it (`ZC_FETCH_LUA`). Without it the library still builds, and the IDL's tests and examples are skipped. | The spec files are Lua (decision 20). Lua builds from source with a C compiler, so nothing needs to be installed, and users of the library alone need nothing new. | [zidl](typed/zidl.md), [build and test](project/build-and-test.md) |
>>>>>>> Stashed changes

## Links
- child_of → [Knowledge base](README.md)
