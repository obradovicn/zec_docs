---
id: typed-snapshots-and-checks
type: permanent
tags: [typed, idl, integrity, isolation]
---
# Snapshots and checks

> **In one line:** zidl decides per subscriber how its Reader takes a sample: in place, as a snapshot of the whole
> sample, or as a partial snapshot of the header and the columns it reads. Before the application sees a sample, the
> Reader checks it, and gives back and counts every sample that fails.

## How a Reader takes a sample (`kTake`)
| `kTake` | When | What the Reader does |
|---|---|---|
| `kInPlace` | the subscriber's integrity is at most its publisher's and it does not state `snapshot = true`, or it states `snapshot = false` | `take()`: the application reads the publisher's buffer |
| `kSnapshot` | the subscriber's integrity is above its publisher's, or it states `snapshot = true`; no partial snapshot applies | `take_copy()` copies the whole sample into a private buffer; the Reader checks the copy |
| `kPartialSnapshot` | a snapshot of a representation of its own, with a `read` set and no CRC check | copies the header and the columns read, then checks the copy |

- By default a subscriber above its publisher's integrity takes snapshots. Only the subscriber's team knows whether
  its code reads every value once, so only it can state `snapshot = false`. zidl then requires a transport that
  seals, in every deployment where the subscriber reads below its level.
- For a whole snapshot, `kZeroCopyIntegrity` is the subscriber's own level. Above its publisher, the library refuses
  `take()`, and only `take_copy()` works ([integrity gate](../isolation/integrity-gate.md)).
- A Reader that copies keeps `hold` private buffers for its copies.

## Partial snapshots
1. The Reader takes the sample in place (`take()`).
2. It copies the header (`kHeaderBytes`).
3. For each column it reads (`kRegions`), it copies `min(count, capacity)` elements at the same offset. The count
   comes from the copied header, not from the shared buffer.
4. It gives the buffer back, then checks the copy.

- The copy holds exactly what its own counts say, whatever the publisher writes meanwhile.
- The Reader calls `take()`, so its `kZeroCopyIntegrity` is the publisher's level. The application never sees the
  shared buffer, only the checked copy.
- A CRC covers the whole sample, so a subscriber that checks one takes a whole snapshot.
- A reader's view offers only the fields it reads, so the code cannot reach a column that was not copied.
- Example: in deployment `two_apps` of zec_direct's `examples/idl`, the ground filter (ASIL B) copies the header
  and 2 columns of the QM driver's PointCloud. That is at most 540 800 B per take, 27% of the 1 982 976 B sample,
  or 5.4 MB/s at 10 Hz. A whole snapshot would copy 19.8 MB/s.

## Checks before the application sees a sample
| Check | When | Verdict |
|---|---|---|
| size: exactly `kSampleBytes`, plus 4 with a CRC | always | `kMalformed` |
| the CRC-32C after the sample | `validation = { crc = true }` | `kCrc` |
| structure: counts and lengths within their capacity, bools 0 or 1, map keys ascending | always | `kMalformed` |
| age: the model's time field is after now, or older than `max_age` | `validation = { max_age = ... }` | `kAge` |
| range: the model's ranges and enum codes, of the fields read | `validation = { range = true }` | `kRange` |

- A sample that fails is given back unseen and counted in `rejected()` (`malformed`, `crc`, `age`, `range`); `take()`
  goes on with the next sample.
- `max_age` compares the time field with `Options::clock`.
- A snapshot is checked after the copy, so nothing changes between the check and the use. In place, a count can
  still change after the check; the views therefore read every count once and bound it by its capacity.

## Evidence
- [`zc/idl/io.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/idl/io.hpp) (`Reader::take`,
  `copy_read`, `judge`); the generated `check()`:
  `lua tools/zidl/zidl.lua examples/idl show two_apps ground_filter/io.hpp`.
- Tests: `idl_plain_c_reads_in_place_and_as_snapshot`, `idl_columns_read_in_place_and_as_partial_snapshot`,
  `idl_checks_reject_what_breaks_the_model`, `idl_hold_limits_what_a_subscriber_keeps`; zidl's test "generate: a
  partial snapshot copies the header and the columns read". MVPs `mixed_integrity`, `partial_snapshot` (4 192 of
  49 664 bytes copied) and `checks` (one rejected sample of each reason); ctest `idl_two_apps`.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [Integrity gate](../isolation/integrity-gate.md)
- related → [Writers and readers](writers-and-readers.md)
- related → [Representations](representations.md)
- related → [Hazards](../isolation/hazards.md)
