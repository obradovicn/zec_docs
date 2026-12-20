---
id: kb-open-issues
type: structure
tags: [index, backlog]
---
# Open issues

> **In one line:** what is known to be missing or weak, most important first; none of it is scheduled.

## Freedom from interference
1. **Write seals.** The shared objects are sealed against resizing but not against writing: a malicious process can
   reopen a received object through `/proc/self/fd`, writable. Fix: add `F_SEAL_FUTURE_WRITE` after the owner has
   mapped the object, and have every receiver check it. A probe showed that the owner can still write and toggle
   `mprotect`, and that reopening for writing then fails. → [gaps](isolation/gaps.md)
2. **Rendezvous trust.** Name takeover, connection flood and slot squatting by other local processes. Fixes:
   - check `SO_PEERCRED` right after `accept`;
   - bound the pending connections and remove them in O(1);
   - let the client check the server's credentials, or use a path socket in a directory only the publisher's user
     can write;
   - add a slot quota per process, or slots reserved by credential.

   → [gaps](isolation/gaps.md)
3. **`mprotect` results are not checked** in sealed publishing. → [integrity gate](isolation/integrity-gate.md)
4. **A forged return of the current latest offer goes undetected.** A subscriber can put the offered descriptor on
   its used ring without swapping the mailbox word; the publisher then forgets the offer. Only the forger is harmed.
   Hardening: on such a return, check that the word no longer holds the offer, else fault the channel.
   → [latest delivery](protocols/latest-delivery.md)
5. **A publisher killed without its destructor leaves its channels serving.** Subscribers learn of it only from
   `TopicClient::publisher_alive()`, and one asleep in `wait_for()` wakes at its timeout. Idea: the client watches the
   publisher's pidfd. → [publisher stop](protocols/publisher-stop.md)
6. **`BufferLedger::is_lent()` has no `id < kPool` range check.** It is defensive only: the id comes from a loan
   object the application cannot set.

## API
7. `to_string(Refusal)` is missing; `to_string` exists for `SubscriberState`, `Handshake` and `Misuse`.
8. `LocalDomain::subscribe(kAnySlot)` is refused as out of range; leave the slot out instead. → [slots](architecture/slots.md)
9. Report who holds which slot (credentials per slot, on join and leave), so that a publisher process can address
   subscriber processes without pinned slots. → [slots](architecture/slots.md)
10. A per-channel grant. It would allow a cheap grant-1 queue mode for event-driven subscribers without limiting the
    topic's other subscribers. → [latest alternatives](protocols/latest-alternatives.md)
11. Optional: a latest delivery without a word written by both sides (Simpson's four-slot mechanism).
    → [latest alternatives](protocols/latest-alternatives.md)

## Documentation
12. The comment at the top of `memory/words.hpp` says the two parties only swap the mailbox word; the publisher stores
    new offers with a plain release store.
13. Use case 1 (threads), step "next descriptor", shows `take_raw` and `buffer_of` but not `RxRing::take`.
14. [`guide/site.json`](../guide/site.json), and the code links of this knowledge base, point to
    <https://github.com/obradovicn/zc>, which is not public: readers without access get a 404 from every source link.
15. Nothing checks the pages against new zec_direct commits: ctest no longer runs the generators. A CI job in zec_docs
    that checks out both repositories and runs both generators with `--check` would.

## Project
16. No license file. Version 0.1.0; the API may still change. Not assessed against any safety standard.

## Links
- child_of → [Knowledge base](README.md)
- related → [Gaps](isolation/gaps.md)
