---
id: project-build-and-test
type: permanent
tags: [project, build, tests]
---
# Build and test

> **In one line:** in zec_direct, `cmake -S . -B build && cmake --build build && ctest --test-dir build`; add a
> sanitizer with `-DZC_SANITIZE=address|thread`, and use a Release build for benchmarks.

## Options
| Option | Default | Effect |
|---|---|---|
| `CMAKE_BUILD_TYPE` | Debug | Debug builds trap on misuse (`OnMisuse::kTrap`); use Release (`-O2 -DNDEBUG`) for numbers |
| `ZC_SANITIZE` | `none` | `address` (ASan and UBSan) or `thread` (TSan) for tests and examples |
| `ZC_BUILD_TESTS`, `ZC_BUILD_EXAMPLES` | on when top level | the test binary, the examples and the use-case programs |
| `ZC_BUILD_BENCH` | off | `bench_direct`, `bench_ipc`, `bench_floor` |

## The ctest entries
- `zc_tests`: all unit and process tests, in one binary.
- `zidl_generated_header_is_current`, `zidl_tests`: the IDL tool.
- `zc_overcommit_refused`: a configuration below the isolation minimum must not compile.
- `thread_direct_pubsub`, `ipc_direct_pubsub`, `typed_direct_pubsub`: the examples.
- `mvp_<name>`: the 14 use-case programs.
- The documentation is checked in zec_docs, not by ctest: [documentation generators](docs-generators.md).

## Practical
- Run one area: `build/zc_tests <substring>`, for example `zc_tests slot`.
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
