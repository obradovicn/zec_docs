---
id: proto-misuse-and-loans
type: permanent
tags: [protocols, api, misuse, raii]
---
# Misuse and loans

> **In one line:** loans and samples are move-only RAII objects; a stale, foreign or double use is refused and
> counted (or trapped in debug builds) instead of corrupting the bookkeeping.

## Loans
- `loan()` lends a free buffer and returns a `Loan` holding the publisher, the buffer id, a generation and a data
  pointer. At most `kWorking` loans can be out at once.
- `publish(std::move(loan), size, to)` consumes the loan. A loan that is dropped unpublished, or `cancel()`led, gives
  its buffer back.
- Before publishing, `publish()` checks:
  - the loan is not empty;
  - it belongs to this publisher;
  - the ledger still lends this id with this generation;
  - `size` is between 1 and `kBufferSize`.

  A refused call leaves the loan with the caller.

## Why `publish()` ignores `Loan::data_`
The publisher derives the buffer's address from the validated id (`buffer(id)`): every record it keeps is keyed by id
or offset. `data_` is only the application's cached pointer for writing. Trusting it would let a stale or forged
pointer make the publisher post an arbitrary address.

## Misuse kinds and the policy
| Kind | Meaning |
|---|---|
| `kNotALoan` | `publish()` or `cancel()` of an empty or moved-from loan |
| `kForeignLoan` | a loan of another publisher |
| `kInvalidSize` | `publish()` with size 0 or larger than the buffer |
| `kWorkingExceeded` | `loan()` while `kWorking` loans are already out |
| `kZeroCopyForbidden` | `take()` where only checked copies are allowed (the integrity gate) |

- `OnMisuse::kTrap` stops the program and is the default in debug builds. `kCount` refuses the call and counts it,
  and is the default with `NDEBUG`. `misuse()` returns the counts.
- On the subscriber side, releasing a sample twice, or one it never took, is refused and counted by the ring
  (`refused_releases()`).

## Samples
A `Sample` is move-only and lives in the subscriber's intrusive list. A sample that outlives its subscriber becomes
empty instead of dangling.

## Evidence
- [`communication/publisher.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/publisher.hpp),
  [`common/misuse.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/common/misuse.hpp),
  [`communication/buffer_ledger.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/buffer_ledger.hpp).
- Tests: `direct_loans_are_move_only_and_come_back_when_dropped`, `direct_misuse_is_refused_and_counted_never_executed`,
  `direct_a_loan_of_another_publisher_is_refused`, `direct_a_sample_outliving_its_subscriber_becomes_empty`.

## Links
- child_of → [Protocols](README.md)
- related → [Components](../architecture/components.md)
- related → [Integrity gate](../isolation/integrity-gate.md)
