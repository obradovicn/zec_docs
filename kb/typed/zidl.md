---
id: typed-zidl
type: permanent
tags: [typed, idl, tooling]
---
# zidl

> **In one line:** a small IDL and a Python generator. A `.zidl` file declares enums, structs and topics; the output
> is a self-checking C++ header.

## The language (see [`idl/demo.zidl`](https://github.com/obradovicn/zc/blob/master/idl/demo.zidl))
- `package demo;`, one per file.
- `enum Health : u8 { ok = 0, … }`. The base is `u8`, `u16`, `u32`, `i8`, `i16` or `i32`; values must be unique and
  fit the base.
- `struct Name { … }` with fields of these types:
  - primitives `u8`…`u64`, `i8`…`i64`, `f32`, `f64` and `char`. There is no `bool`, because not every byte is a valid
    bool; use `u8`.
  - enums, earlier structs, and fixed arrays `T name[N]`;
  - `sequence<T, max>` and `string<max>`, with a mandatory bound from 1 to 2³¹−1. A sequence cannot hold sequences or
    strings directly (wrap them in a struct), and they cannot be arrays.
- `topic Name : Struct { name = "/a/b"; subscribers; grant; working; ring?; pool?; integrity?; seal?; }`:
  - `ring` defaults to the smallest power of two that is at least the grant;
  - `integrity` defaults to `QM`, and `seal` to `false`;
  - a `pool` below the isolation minimum is an error.

## What it generates (see [`idl/demo.zidl.hpp`](https://github.com/obradovicn/zc/blob/master/idl/demo.zidl.hpp))
- Plain structs, with `static_assert`s on every size, alignment and offset, so the generator's layout model and the
  compiler must agree.
- `validate(const T&, const SampleView&)` per struct. It checks enum values and the bounds of every sequence and
  string, and recurses into struct elements.
- A topic struct carrying:
  - the Config constants;
  - `kTypeId`, an FNV-1a 64 over a canonical form: package, type and field names, field types, array sizes and
    bounds;
  - `kBufferSize`: the fixed part plus the worst case of all variable parts, rounded up to 64 bytes (to 4096 when
    sealed).

## Use
- Generate: `python3 tools/zidl/zidl.py idl/demo.zidl -o idl/demo.zidl.hpp`.
- Check: `--check` reports a stale header (ctest `zidl_generated_header_is_current`).
- Tests: [`tools/zidl/test_zidl.py`](https://github.com/obradovicn/zc/blob/master/tools/zidl/test_zidl.py)
  (ctest `zidl_tests`). They cover names,
  keywords, enum values, nesting rules, alignment, buffer sizes, sealed buffers and type-id stability.

## Links
- child_of → [Typed samples and IDL](README.md)
- related → [Variable size](variable-size.md)
- related → [IDL options](idl-options.md)
- related → [Config and names](../architecture/config-and-names.md)
