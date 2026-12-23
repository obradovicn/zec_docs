---
id: project-conventions
type: permanent
tags: [project, conventions]
---
# Conventions

> **In one line:** format with zec_direct's `.clang-format`; make small commits with one concern; add tests that
> fail without the change; regenerate the documentation after changing code it shows; measure in Release on pinned,
> warmed-up cores.

## Code
- `.clang-format` is the style of record: LLVM base, 100 columns, aligned consecutive assignments, declarations and
  macros, includes not sorted, comments not reflowed. Check changed files with
  `clang-format --dry-run -Werror <files>`.
- Comments explain why, not what.
- Shared memory holds offsets, never pointers. A reader copies shared words once (`load_once`) before checking them.
- A component returns a result; the facade decides what happens.

## Tests
- Names are sentences that state the behaviour, prefixed by area: `direct_`, `threads_`, `posix_`, `ring_`,
  `ledger_`, `membership_`, `latest_`, and `idl_` for the IDL layer. zidl's tests in `test_zidl.lua` name a
  report or a mistake, for example `mistake: a typo in a channel name`.
- Add a few focused cases that would fail without the change; a concurrency fix gets a test that races.
- The layout test pins the shared-memory layout. Changing it means changing the wire format: bump `kLayoutVersion`.

## Commits and documentation
- One concern per commit. Commits made with an AI agent carry a `Co-authored-by: Copilot` trailer.
- After a change to code that the documentation shows, run the three generators in zec_docs
  ([how](docs-generators.md)) and commit the regenerated pages there. A change to zidl or to `examples/idl` can
  change the IDL page.
- The documentation and this knowledge base describe the current design only: no version history.

## Benchmarks
- Release build; publisher and subscriber pinned to two cores of one socket; a warm-up run; variants rotated;
  medians of at least 5 to 7 runs.
- Compare only numbers from the same machine and the same pair of cores.

## Links
- child_of → [Working on the project](README.md)
- related → [Build and test](build-and-test.md)
