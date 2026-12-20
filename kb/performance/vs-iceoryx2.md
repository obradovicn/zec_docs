---
id: perf-vs-iceoryx2
type: permanent
tags: [performance, comparison, iceoryx2, method]
---
# vs iceoryx2

> **In one line:** both libraries run iceoryx2's own ping-pong loop on the same two cores. zec_direct needs 2.2× less
> time per hop: about two thirds of the gap comes from cache lines that both cores write in iceoryx2's protocol, and
> one third from code.

## How the comparison is made fair
[`bench/run_pingpong_vs_iceoryx2.sh`](https://github.com/obradovicn/zc/blob/master/bench/run_pingpong_vs_iceoryx2.sh):
- **Builds:** it builds iceoryx2's `benchmark-publish-subscribe` (v0.10.1, `cargo build --release`: LTO, one codegen
  unit) and `bench_ipc` (`-O2 -DNDEBUG`).
- **Same loop:** A loans, then repeats {send; loan the next; wait for B}; B repeats {loan; wait for A; send}. The
  payload is never touched, and the metric is elapsed time / (2 × round trips).
- **Same machine state:** a discarded warm-up run of each, because these cores need about 3 s under load to reach full
  clock. The order is rotated per repetition, and medians are reported.
- **Processes vs threads:** iceoryx2 runs two pinned threads, zec_direct two processes. A control measured no
  difference, once false sharing and NUMA first-touch were ruled out.
- **Published numbers:** iceoryx2's own charts (92 ns on an i7-13700H, 168 ns on a Ryzen 9 5950X) come from desktop
  processors, where a cache line moves between cores much faster. Only numbers from one machine and the same pair of
  cores compare.

## Where the difference comes from
In one run of 9 rotated repetitions the two took 188 and 365 ns, against a floor of 127 ns.
- **Cache lines: 115 of the 177 ns.** A replay of only the protocols' shared-memory accesses takes 171 ns for zec_direct
  and 286 ns for iceoryx2. In zec_direct every shared line has one writer, and a sample moves information one way;
  the publisher reads the used ring once per 8 samples, off the critical path, and counts credits itself. In
  iceoryx2, each of the three lines a connection uses on the data path is written by both cores for every sample:
  - the submission queue's indices;
  - the completion queue's indices;
  - the completion slots, which share a line with `sample_size`.

  On top of that, every send first drains the completion queue.
- **Code: 62 ns.** iceoryx2 executes 3.9× as many instructions per sample (1455 against 371). They go to:
  - a heap allocation and free per loan;
  - reference counts;
  - a check for new or departed ports on every send and receive;
  - divisions that turn offsets into indices;
  - bookkeeping for crash recovery.
- **Experiments:**
  - Giving every iceoryx2 word its own line makes it slower (517 against 391 ns).
  - Adding iceoryx2's "collect returns on every send" to zec_direct's replay costs 78 ns.
  - Removing iceoryx2's locked instructions saves at most 8 ns.
- **What the extra work buys:** any number of publishers and subscribers found at run time, history for late joiners,
  safe overflow, payloads that grow, thread-safe ports, many operating systems. zec_direct has one publisher per
  topic, at most 32 subscribers, a fixed pool, and Linux only between processes.

The experiments are in [`analysis/iceoryx2/`](https://github.com/obradovicn/zc/tree/master/analysis/iceoryx2) (`replay_protocols.cpp`,
`patch_iceoryx2.py`, `zc_cost.cpp`, `iceoryx2_cost.rs`).

## Beyond iceoryx2
[`index.html`](../../index.html) compares ten libraries along the same dimensions: zec_direct, iceoryx2, Eclipse eCAL, Cyclone DDS,
Fast DDS, Zenoh, RTI Connext, Aeron, ROS 2 loaned messages and vsomeip. In short:
- **Choose zec_direct** for large or frequent samples within one Linux host, where a faulty, slow or crashed
  consumer must not affect the others and sizes can be fixed at compile time.
- **Choose something else** for communication across hosts, request/response, discovery at run time or many
  publishers per topic.
- **Combine them:** zec_direct for the large data on the host, a network middleware for the rest.

## Links
- child_of → [Performance](README.md)
- related → [Results](results.md)
- related → [Design for speed](design-for-speed.md)
