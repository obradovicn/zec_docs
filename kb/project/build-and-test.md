---
id: project-build-and-test
type: permanent
tags: [project, build, tests]
---
# Build and test

> **In one line:** in zec_direct, `cmake -S . -B build && cmake --build build && ctest --test-dir build`; add a
> sanitizer with `-DZC_SANITIZE=address|thread`, and use a Release build for benchmarks. The IDL's tests and examples
> need Lua 5.4, which CMake finds or builds.

## Options
| Option | Default | Effect |
|---|---|---|
| `CMAKE_BUILD_TYPE` | Debug | Debug builds trap on misuse (`OnMisuse::kTrap`); use Release (`-O2 -DNDEBUG`) for numbers |
| `ZC_SANITIZE` | `none` | `address` (ASan and UBSan) or `thread` (TSan) for tests and examples |
| `ZC_BUILD_TESTS`, `ZC_BUILD_EXAMPLES` | on when top level | the test binary, the examples and the use-case programs |
| `ZC_BUILD_BENCH` | off | `bench_direct`, `bench_ipc`, `bench_floor` |
| `ZC_LUA` | empty | the Lua 5.4 for zidl; empty: CMake looks for `lua5.4`, `lua54` or `lua`, and keeps it only if it is 5.4 |
| `ZC_FETCH_LUA` | on when top level | without a Lua 5.4, download lua-5.4.7 from lua.org, check its SHA-256, and build `zc_lua` |

## The ctest entries (27)
- `zc_tests`: all unit and process tests of the library, in one binary.
- `zidl_tests`: zidl's 38 tests, `tools/zidl/test_zidl.lua`.
- `zc_idl_tests`: the 9 tests of `zc::idl`, with the code that zidl generates from `tests/idl/spec`.
- `zc_overcommit_refused`: a configuration below the isolation minimum must not compile.
- `thread_direct_pubsub`, `ipc_direct_pubsub`: the examples.
- `mvp_<name>`: the programs of the 19 use cases, 20 entries. The 8 programs of the IDL layer generate their
  deployments from `examples/mvp/idl`; `deployments.cpp` is built for two, as `mvp_deployments_base` and
  `mvp_deployments_premium`.
- `idl_two_apps`: runs the IDL example's two programs, `lidar_driver` and `ground_filter`, side by side.
- Without Lua 5.4, `zidl_tests`, `zc_idl_tests`, the 9 entries of the IDL use cases and `idl_two_apps` are not built:
  15 entries remain.
- The documentation is checked in zec_docs, not by ctest: [documentation generators](docs-generators.md).

## Practical
- Run one area: `build/zc_tests <substring>`, for example `zc_tests slot`; the IDL layer's tests:
  `build/zc_idl_tests <substring>`.
- Run zidl's tests from zec_direct's root: `lua tools/zidl/test_zidl.lua`, where `lua` is a Lua 5.4 (for example
  `lua5.4`, or the `build/zc_lua` that CMake built).
- TSan stops at start-up with "unexpected memory mapping" on kernels with high mmap randomisation. Run it as
  `setarch "$(uname -m)" -R ctest`.
- Process tests fork. Children turn SIGSEGV into exit code 77, because ASan intercepts the signal. Fork before
  creating the server, or the children inherit its writable mappings.
- In one thread, drive a join yourself: `while (sub.state() != kServing) { pub.collect(); sub.refresh(); }`; the
  tests' `pump()` does this.
- Forked programs must `fflush(stdout)` before `_exit()`.
- On a shared machine, keep builds off the benchmark cores (for example `taskset -c 0-7,16-23`) and benchmark on
  cores 9 and 10.

## Links
- child_of → [Working on the project](README.md)
- related → [Conventions](conventions.md)
- related → [Results](../performance/results.md)
- related → [zidl](../typed/zidl.md)
