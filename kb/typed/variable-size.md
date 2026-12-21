---
id: typed-variable-size
type: permanent
tags: [typed, variable-size, arena]
---
# Variable-size samples

> **In one line:** variable size is supported but always bounded: a fixed part followed by its variable parts in the
> same buffer, which is sized for the worst case; only the bytes used are published, and readers reach the variable
> parts only through checked views.

```
one buffer of kBufferSize bytes, sized for the largest sample the IDL allows
[ PointCloud: 48 B fixed | points: n × Vec3 | detections | source | unused ]
  points = {offset, count}: the offset counts from the start of the sample; it is not a pointer
  published size = arena().used()
```

## Two levels
- **Raw:** any length from 1 to `kBufferSize` per sample. The descriptor carries the length, `buffer_of()` checks it,
  and `Sample::size()` reports it. The layout is up to the application.
- **Typed (zidl):**
  - each variable field is a `Seq<T>` or `Str`: two `u32`, offset and count;
  - the writer uses `loan.arena()`: `allocate(field, n)` returns a pointer to fill in place and sets the field;
    `assign(field, data)` copies;
  - if a part does not fit, the arena returns `nullptr` or `false` and leaves the field untouched.

## Reading
- `take()` gives back, and counts in `rejected()`, any sample that is shorter than the fixed part or fails the
  generated `validate()`: every offset and count must lie inside the sample, be aligned, and stay within its bound.
- After that, `sample.view().view(field, max)` returns a `Span<T>` and `text(field, max)` a `string_view`, or
  nothing. The view re-reads the field on every access, so even a field changed after validation cannot lead outside
  the sample.

## Buffer size
zidl adds the worst case of every variable part, including alignment padding and nested parts, to the fixed part:
`PointCloud` is 48 + 49 155 + 323 + 64 = 49 590 bytes, rounded up to `kBufferSize = 49 600`.

## Costs and limits
- **Memory for the worst case:** `PointCloudTopic` reserves 6 buffers × 49 600 B ≈ 298 KB, however little a sample
  uses. There are no size classes and no buffers that grow; use one topic per size class, or tighter bounds.
- **No unbounded types**, by design: the pool and the isolation rule are fixed at compile time.
- **The arena only appends:** it cannot free or grow a field. If the final count is unknown, allocate the bound, fill
  what you need, then lower `count`; the reserved bytes are still published.
- **Validation cost:** a sequence of plain numbers costs one bounds check; a sequence of structs with enums or nested
  parts is checked element by element on every take.
- **Logging raw bytes:** the used bytes are a flat record that can be copied anywhere, with two caveats. They are in
  host byte order and compiler layout. And alignment gaps, or the rest of a shortened field, still hold bytes of an
  earlier sample.

## Evidence
- [`memory/arena.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/memory/arena.hpp)
  (`Seq`, `SampleView`, `Arena`),
  [`typed/typed.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/typed/typed.hpp),
  [`tools/zidl/zidl.py`](https://github.com/obradovicn/zc/blob/master/tools/zidl/zidl.py) (`dynamic_bytes`).
- Tests: `typed_variable_parts_round_trip_through_the_arena`, `typed_the_arena_refuses_what_does_not_fit`,
  `typed_malformed_samples_are_rejected_before_anyone_reads_them`,
  `typed_a_view_never_leaves_the_sample_even_if_the_field_changes_later`. MVP `variable_size`.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [zidl](zidl.md)
- related → [Integrity gate](../isolation/integrity-gate.md)
