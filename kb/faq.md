---
id: kb-faq
type: structure
tags: [index, faq]
---
# FAQ

> **In one line:** the questions asked during the design work, each answered in a sentence or two, with the note
> that has the full answer.

**Where does a subscriber read the publisher's avail index?**
In `RxRing::take()`: an acquire load of `avail.idx` in its channel of the publisher's block, then a one-time copy of
the ring entry and the descriptor. The pointers are set when the `Subscriber` is constructed.
→ [queue delivery](protocols/queue-delivery.md)

**What is in the latest-delivery mailbox, and how do both sides use it?**
One 64-bit word: 0 when empty, else `(seq << 16) | desc`, where `desc` indexes the channel's descriptor table. The
publisher swaps it to 0 to withdraw an untaken offer before storing a new one; the subscriber swaps it to 0 to take.
→ [latest delivery](protocols/latest-delivery.md)

**How does a latest subscriber give its buffer back?**
Like a queue subscriber: through its own used ring. When the returned id is the current offer, the publisher clears
its record of the offer. → [returns and grant](protocols/returns-and-grant.md)

**How does the grant work with the mailbox?**
The offer counts as held. Each publish withdraws an untaken offer (−1), then offers the new sample if the grant
allows (+1). → [returns and grant](protocols/returns-and-grant.md)

**Why does a subscriber need its slot? Must subscribers agree on slot numbers?**
The slot locates its channel in the publisher's block. Subscribers need not agree on numbers: both rendezvous give
the lowest free slot unless one is pinned. → [slots](architecture/slots.md)

**Could latest delivery use the ring with a grant of 1 instead of the mailbox?**
Yes, but it would keep the oldest untaken sample instead of the newest, because a ring cannot take a posted sample
back. → [latest alternatives](protocols/latest-alternatives.md)

**How are variable-size types handled?**
Bounded in the IDL. In plain C a list or a map keeps a count and room for its maximum, so a sample is one struct of
fixed size, without pointers or offsets. Readers read each count once and never past the maximum.
→ [representations](typed/representations.md)

**Why does `publish()` not use the loan's data pointer?**
It derives the address from the validated buffer id; the pointer is only the application's cache.
→ [misuse and loans](protocols/misuse-and-loans.md)

**Should the IDL be Cap'n Proto? What are the options for IDL and service descriptions?**
<<<<<<< Updated upstream
Keep zidl's checks; the current draft is a chain of model, representation, interface, access profile and deployment
files in Lua, evaluated into a JSON IR, with CDR for logging (see [`idl.html`](../idl.html)).
→ [IDL options](typed/idl-options.md)

=======
No: zec_direct has an IDL of its own. zidl, one Lua program, checks five kinds of Lua files together (model,
representation, transport, publishers and subscribers, deployment) and generates the C++ for `zc::idl`. Protobuf and
SOME/IP are placeholders: checked, not generated (see [`idl.html`](../idl.html)).
→ [IDL options](typed/idl-options.md)

**Can each subscriber of a channel get a grant of its own?**
Not without a library change. The IDL layer gives every slot the same grant: the largest that one of its subscribers
needs. With latest delivery the library replaces offers inside `publish()`, and `held(slot)` cannot tell a pending
offer from a taken sample. → [IDL options](typed/idl-options.md)

**Must an ASIL B reader of a QM publisher copy? Is `kSealPublished` not enough?**
By default it takes checked snapshots; with columns and a `read` set, partial ones of the columns it reads. In the
IDL the subscriber's team can state `snapshot = false`, and zidl then requires the channel to be on a transport that
seals (`kSealPublished`) in every deployment where the subscriber reads below its level. The seal stops a write after
`publish()`, but not a buffer lent again by corrupted bookkeeping, and ASan sees neither.
→ [integrity gate](isolation/integrity-gate.md), [snapshots and checks](typed/snapshots-and-checks.md)

>>>>>>> Stashed changes
**How does the comparison with iceoryx2 work, and why is zec_direct faster?**
Both tools run iceoryx2's own ping-pong loop on the same cores. The gap comes from cache lines written by both sides
(about two thirds) and code (one third). → [vs iceoryx2](performance/vs-iceoryx2.md)

**How good is it, for design, usability and performance?**
8 out of 10 overall: design 9, freedom from interference 6, usability 9, performance 9.
→ [rating](isolation/rating.md)

## Links
- child_of → [Knowledge base](README.md)
