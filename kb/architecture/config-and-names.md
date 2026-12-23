---
id: arch-config-and-names
type: permanent
tags: [architecture, config, naming]
---
# Config and topic names

> **In one line:** a Config is a struct of `static constexpr` members that fixes a topic at compile time;
> `Traits<Cfg>` fills in the defaults and turns every rule into a compile error.

| Member | Required | Meaning |
|---|---|---|
| `kSubscribers` | yes | channel slots, 1 to 32 (a slot mask is one 32-bit word) |
| `kGrant` | yes | samples one subscriber may hold at once, at least 1 |
| `kWorking` | yes | loans the publishing application may hold at once, at least 1 |
| `kRing` | yes | descriptors per channel: a power of two, at least `kGrant`, at most 32768 |
| `kBufferSize` | yes | bytes per buffer: a multiple of the cache line (of the page size with `kSealPublished`) |
| `kPool` | no | buffers; default and minimum `kSubscribers × kGrant + kWorking`; buffer ids are 16 bit |
| `kIntegrity` | no | the integrity the publisher process is developed to; default `kQM` |
| `kSealPublished` | no | published buffers become read-only for the publisher too; default `false` |
| `kOvercommit` | no | accept a `kPool` below the minimum; default `false` |

## Rules worth knowing
- `kReapBatch = min(kGrant, 8)`.
- Latest delivery needs `kGrant ≥ samples held at once + 1`, so that a new offer can wait while the subscriber holds
  a sample.
- A pool below the isolation minimum does not compile unless `kOvercommit` is set. The ctest
  `zc_overcommit_refused` checks that it does not compile.
- A channel struct that zidl generates is its own Config. Its other members (`kName`, `kTypeId`, `kSampleBytes`,
  `kCrc`, `kHistory`, `kSlotTable`) are for `zc::idl`; `Traits` does not read them.

## Topic names
- `/<segment>/<segment>[/...]`: 2 to 8 segments, each `[a-z][a-z0-9_]*` of at most 32 characters, at most 95
  characters in total. `/zc/...` is reserved for the library.
- `check_topic_name()` returns the error (`TopicNameError`); `is_valid_topic_name()` is `constexpr`, so a name can
  be checked at compile time.
- zidl derives a channel's topic from the channel's name, lower-cased, with each run of characters other than
  `[a-z0-9_]` replaced by `/`. It checks the topic against these rules before it generates code.
- The name becomes the socket name `"\0zc" + topic` and the memfd names `zc<topic>#...`.

## Evidence
- [`config/traits.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/config/traits.hpp),
  [`config/config.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/config/config.hpp),
  [`config/topic_name.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/config/topic_name.hpp)

## Links
- child_of → [Architecture](README.md)
- related → [Returns and grant](../protocols/returns-and-grant.md)
- related → [zidl](../typed/zidl.md)
