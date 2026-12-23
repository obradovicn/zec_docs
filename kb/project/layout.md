---
id: project-layout
type: permanent
tags: [project, layout]
---
# Repository layout

> **In one line:** two repositories, checked out side by side. zec_direct: the library in `include/zc/direct/`, the
> IDL layer in `include/zc/idl/` and its compiler in `tools/zidl/`, the tests in `tests/`, runnable programs in
> `examples/`, measurements in `bench/` and `analysis/`. zec_docs: the generated documentation, its generators and
> this knowledge base.

## zec_direct (<https://github.com/obradovicn/zc>)
| Path | Contents |
|---|---|
| `include/zc/direct/` | the library, in seven units ([units](../architecture/units.md)); umbrella header `direct.hpp` |
| `include/zc/core/` | three small shared headers: `Mask`/`kNone`, `IndexRing`, the split-ring wire structs |
| `include/zc/idl/` | `zc::idl`, the IDL layer, a user of the library's public API: `io.hpp` (`Writer`, `Reader`), `plain.hpp`, `columns.hpp`, `crc32c.hpp` ([writers and readers](../typed/writers-and-readers.md)) |
| `tools/zidl/` | zidl, the IDL compiler, in Lua 5.4: `zidl.lua` (the commands), `dsl.lua`, `check.lua`, `report.lua`, `cpp.lua`, `util.lua`, and its tests `test_zidl.lua` ([zidl](../typed/zidl.md)) |
| `cmake/zidl.cmake` | finds or builds Lua 5.4; `zc_idl_generate()` |
| `tests/` | `test_main.cpp` and `testing.hpp` (a minimal runner); `direct/<unit>/test_*.cpp`; `direct/support.hpp` (the `Small`/`Wide` configs, `pump()`, `send()`); `idl/test_idl.cpp` and its spec tree `idl/spec/`; `compile_fail/` |
| `examples/` | `thread_pubsub.cpp` and `process_pubsub.cpp`, which check their own claims; `idl/`, the IDL's example: a spec tree (`idl/`, `platform/`, `apps/<app>/io.lua`, `deploy/`) and two programs, `apps/lidar_driver/lidar_driver.cpp` and `apps/ground_filter/ground_filter.cpp`; `mvp/`, one minimal program per use case, and `mvp/idl/`, the spec tree of three of them |
| `bench/` | `bench_direct.cpp` (in one process), `bench_ipc.cpp` (between processes), `bench_floor.cpp` (one cache line), `run_bench_ipc.py`, `run_pingpong_vs_iceoryx2.sh` |
| `analysis/iceoryx2/` | the experiments that explain the gap to iceoryx2 |
| `.clang-format`, `CMakeLists.txt`, `README.md` | style, build, entry point |

## zec_docs (<https://github.com/obradovicn/zec_docs>, published at <https://obradovicn.github.io/zec_docs/>)
| Path | Contents |
|---|---|
| `index.html` + `guide/` | the main documentation and its generator; `guide/site.json` names the checkout and the repository that source links point to |
| `zc_direct.html` + `src/` | the design internals and their generator, with `bench_final.json` |
| `idl.html` + `idl/` | the IDL page and its generator; `run.sh`, which runs zec_direct's zidl on `examples/idl` and writes what the page quotes to `idl/out/` |
| `kb/` | this knowledge base |
| `README.md` | what is where, and how to regenerate the pages |

## Links
- child_of → [Working on the project](README.md)
- related → [Units](../architecture/units.md)
- related → [Build and test](build-and-test.md)
