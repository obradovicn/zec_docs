---
id: iso-hazards
type: permanent
tags: [isolation, ffi, traceability]
---
# Hazards

> **In one line:** sixteen interference hazards, each with the mechanism that handles it and a test that fails
> without that mechanism. The IDs are those of the hazard table in [`zc_direct.html`](../../zc_direct.html).

| ID | Hazard | Handled by | Proving test (one of) |
|---|---|---|---|
| ZC-01 | A party writes shared memory another party reads | memory split by writer; read-only descriptors; a mailbox per pair | `posix_a_subscriber_process_reads_in_place_and_cannot_write_anything_shared` |
| ZC-02 | A subscriber forges returns | returns only through its own block, checked against private state; the offender is cut off | `direct_a_forged_return_cuts_off_only_the_offender_and_frees_what_it_held` |
| ZC-03 | A sample is checked, then used while the publisher can still change it | integrity gate; `load_once`; checked views; sealed publishing | `idl_plain_c_reads_in_place_and_as_snapshot` |
| ZC-04 | `ftruncate()` of a shared object kills every peer with SIGBUS | memfds sealed against shrinking and growing; seals and size checked before mapping | `posix_a_received_object_can_be_neither_resized_nor_written` |
| ZC-05 | A slot is recovered without proof that its subscriber is gone | fresh objects and epochs; reset only with a proof for the current epoch | `direct_reset_needs_a_proof_for_the_current_incarnation` |
| ZC-06 | The subscriber's ring half trusts a flooded index, a repeated id or a double release | bounded `take`, duplicate refusal, guarded `give_back` | `ring_subscriber_side_refuses_a_flooded_avail_index_at_once` |
| ZC-07 | A subscriber claims a slot or changes who is connected | slots assigned by the rendezvous; join quotes the epoch, the publisher admits | `direct_a_second_subscriber_for_a_taken_slot_is_refused` |
| ZC-08 | Samples are lost silently | sample numbers in the tags; `skipped()`; shared loss counters | `direct_loss_is_visible_to_the_subscriber_itself` |
| ZC-09 | A wake-up blocks the publisher, or does not reach another process | futex in the publisher's block; the publisher never blocks | `threads_a_sleeping_subscriber_is_woken_for_every_sample` |
<<<<<<< Updated upstream
| ZC-10 | Subscribers miss that their publisher restarted | incarnation in the header; channels closed or stopped on shutdown | `direct_a_publisher_restart_is_noticed_by_its_subscribers` |
| ZC-11 | Memory another party can write is read as plain C++ objects | whole-word copies into private memory, then checks; offsets, not pointers | `typed_malformed_samples_are_rejected_before_anyone_reads_them` |
=======
| ZC-10 | Subscribers miss that their publisher restarted | incarnation in the header; slots closed or stopped on shutdown | `direct_a_publisher_restart_is_noticed_by_its_subscribers` |
| ZC-11 | Memory another party can write is read as plain C++ objects | whole-word copies into private memory, then checks; offsets, not pointers; generated checks before the application sees a sample | `idl_checks_reject_what_breaks_the_model` |
>>>>>>> Stashed changes
| ZC-12 | Parties of different layouts attach to the same objects | a fingerprint of every configuration value and size; a checked tag per object | `direct_attach_refuses_objects_that_are_not_what_the_layout_expects` |
| ZC-13 | Shared memory is re-initialised while a party still uses it | never: a successor brings new objects and gets a free slot | `direct_a_stale_incarnation_cannot_disturb_its_successor` |
| ZC-14 | A loan is used after publishing, twice, or with another publisher | move-only loans with generations; misuse refused | `direct_misuse_is_refused_and_counted_never_executed` |
| ZC-15 | A subscriber relies on a publisher of lower integrity | the integrity gate | `idl_plain_c_reads_in_place_and_as_snapshot` |
| ZC-16 | A publisher loans more than the isolation rule assumes | `loan()` refuses beyond `kWorking` | `direct_misuse_is_refused_and_counted_never_executed` |

## A faulty subscriber, case by case
| The subscriber … | The publisher … | Others affected |
|---|---|---|
| writes into the pool or the publisher's block | nothing: the write faults in the subscriber | no |
| resizes an object | nothing: seals forbid it | no |
| forges returns or indices | faults that channel, takes back what it held | no |
| writes a mailbox value it was never given | faults that channel | no |
| releases twice, or something it never took | never sees it: the ring refuses and counts it | no |
| holds its whole grant forever | drops further samples for it, and counts them | no: the pool reserves its grant |
| crashes holding samples | pidfd readable → reset with proof → buffers back | no |
| comes back as a zombie after its slot was reused | nothing: it writes only its own abandoned objects | no |
| is slow | queue: drops once its grant is full; latest: replaces the offer | no |
| asks for a taken slot, or uses another layout or type | refuses at the rendezvous | no |

## Links
- child_of → [Freedom from interference](README.md)
- related → [Gaps](gaps.md)
- related → [Membership](../protocols/membership.md)
- related → [Snapshots and checks](../typed/snapshots-and-checks.md)
