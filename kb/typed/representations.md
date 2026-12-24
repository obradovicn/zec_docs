---
id: typed-representations
type: permanent
tags: [typed, idl, variable-size, layout]
---
# Representations and variable size

> **In one line:** every model has a plain C representation, in which a list or a map keeps a count and room for its
> maximum, so a sample is one struct of fixed size, without pointers or offsets. A representation of its own, such as
> columns, lays a model out for the code that reads it, through generated views. Either way a buffer holds the
> largest sample the model allows.

## Plain C (`models.hpp`, `zc/idl/plain.hpp`)
- One struct per model. The fields are in name order, because a Lua table keeps no order, and each is aligned to its
  size. `static_assert`s pin the size, the alignment and every offset.
- A scalar gets the smallest C type that holds its range and meets its precision.
- The containers are trivially copyable and standard layout:
  - `List<T, N>`: `count` and `items[N]`. `view()` returns a `Span<T>`; `resize(n)` refuses `n > N`.
  - `Text<N>`: `length` and `chars[N]`, not NUL-terminated. `view()` returns a `string_view`; `assign()` refuses a
    longer text.
  - `Map<K, V, N>`: `count` and `entries[N]` in ascending key order. `insert()` refuses a key that is not above the
    last; `find()` uses binary search.
  - `Optional<T>`: `present` and `value`.
- Every reading accessor reads the count once and bounds it by the capacity. A loop over a view cannot leave the
  struct, whatever the count says.
- The writer fills the struct in place. `loan()` does not clear it, so the code sets every field and every count.
- A sample always has the struct's size, `kSampleBytes`.

## A representation of its own: columns (`zc/idl/columns.hpp`)
- `repr "<Model>.<name>"` is written by the team that knows how the data is read, only where plain C is not good
  enough. zidl checks it against the model: every field, in an encoding that holds the field's range and meets its
  precision, with a capacity of at least the field's maximum.
- Encodings: `u8` to `u64`, `i8` to `i64`, `f32`, `f64`; `unorm8` and `unorm16` for a real in 0..1; `bit` for a bool
  in a column (8 to a byte); `inline_text(n)` for a length byte and at most 255 characters; `f32 { absent = "nan" }`
  for an optional real.
- Layouts: `columns` (one column per field of a list's elements, in a stated order) and `sorted_columns` (a map as a
  column of keys, ascending, and a column of values).
- `hot` and `cold` name every field once. The header fields of `hot` come first; those of `cold` start on a cache line
  of their own. After the header, every column starts on a cache line of its own.
- The header holds the scalar fields, the texts, and the count of each list and map. It holds no column offsets:
  the layout fixes every position, and the layout id guards it.
- `order` names each column of a list once, by its path, and is the order of the columns in memory. A list of plain
  values (`list(real)`) cannot be laid out yet: its element must be a model. zidl names a layout that does not fit
  its field: columns for a list of records, sorted columns for a map.
- A field of a nested model goes into the header by its path: `["origin.x"] = f32`, named so in `hot` or `cold` too.
  Its accessor is `origin_x()`, as a column `position.x` gives `position_x()`; an enum there has the type that the
  nested model declares. zidl reports two fields whose accessors would have one name.
- Generated views read and write through `load()` and `store()` (`memcpy`). `Column<E>` writes and spans the capacity;
  `Column<const E>` reads and spans the count read once. `SortedMap` does the same for a map.
- Why columns: the ground filter of `examples/idl` reads `position.z` and `valid`. Per 1024 points it loads 66 cache
  lines in columns, 128 in chunks of 16 points, and 256 in packed structs (`zidl cost PointCloud.columns points`).

- Step by step, with the rules and zidl's messages: [How to write a representation](../../idl.html#repr-howto). The
  guide shows a representation in use case 15 and in its IDL section.

## Ids
- The type id is FNV-1a 64 over the model: fields, kinds, units and limits.
- The layout id is FNV-1a 64 over the type id and the layout. A channel's `kTypeId` is its layout id, so the library
  refuses, at join, a subscriber built for another layout.

## Sizes
| Model | Plain C | Columns |
|---|---|---|
| `PointCloud` of `examples/idl` (131 072 points) | 2 622 528 B, 32% more | 1 982 976 B, header 128 B; layout id `bf519963791917c0` |
| `PointCloud` of the MVP `variable_size` (4096 points, 16 detections, 64 characters) | 49 568 B, in buffers of 49 600 B | — |

The type id of `examples/idl`'s PointCloud is `1b859bd6718621eb`.

## Costs and limits
- **Memory for the worst case.** A buffer holds the largest sample. In deployment `two_apps` of `examples/idl`, the
  pool of 3 buffers takes 5.9 MB; in `l2`, 21 buffers take 41.6 MB. There are no size classes and no buffers that
  grow: use tighter maximums, or another model.
- **No unbounded types**, by design: the pool and the isolation rule are fixed at compile time.
- **The whole struct travels.** A whole snapshot copies `kSampleBytes`, however few elements a list holds. A partial
  snapshot copies only the counted elements of the columns read ([snapshots and checks](snapshots-and-checks.md)).
- **Logging raw bytes:** a sample is a flat record in host byte order and compiler layout. Padding, and the room
  behind a count, still hold bytes of an earlier sample.
- **Protobuf and SOME/IP:** every model also has these two representations by name, and each transport states which
  one it carries. They are placeholders: zidl generates no encoder and computes no message size
  ([IDL options](idl-options.md)).

## Evidence
- [`zc/idl/plain.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/idl/plain.hpp),
  [`zc/idl/columns.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/idl/columns.hpp),
  [`examples/idl/idl/perception/repr.lua`](https://github.com/obradovicn/zc/blob/master/examples/idl/idl/perception/repr.lua);
  `lua tools/zidl/zidl.lua examples/idl layout PointCloud.columns`.
- Tests: `idl_plain_c_reads_in_place_and_as_snapshot`, `idl_columns_read_in_place_and_as_partial_snapshot`,
  `idl_crc32c_and_views_keep_their_bounds`; zidl's tests "layout: PointCloud.columns" and "mistake: intensity stored
  in 8 bits", "generate: the fields of a nested model in a columns header" and "mistake: two fields that become one
  name in C++". MVPs `variable_size` and `partial_snapshot`.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [zidl](zidl.md)
- related → [Snapshots and checks](snapshots-and-checks.md)
- related → [Integrity gate](../isolation/integrity-gate.md)
