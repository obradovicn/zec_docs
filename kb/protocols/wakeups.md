---
id: proto-wakeups
type: permanent
tags: [protocols, futex, wait]
---
# Wake-ups

> **In one line:** a subscriber that may sleep announces it in its own block and waits on a futex word in the
> publisher's block. After delivering, the publisher wakes only subscribers that announced they sleep, and it never
> blocks.

## The protocol
| Subscriber (`WakeProtocol::sleep`) | Publisher (`WakeProtocol::wake`) |
|---|---|
| `sleeping = 1` | deliver the sample |
| `fence(seq_cst)` | `fence(seq_cst)` |
| still nothing to take, and still served? then futex-wait on `channel.wake` with the remaining timeout | for each delivered slot that allows wake-ups: if `sleeping`, bump `wake` and futex-wake |
| `sleeping = 0` | |

The paired fences ensure that either the publisher sees `sleeping`, or the subscriber sees the new sample before it
sleeps.

## Details
- A subscriber asks for wake-ups with `Options::wakeups`; without them, `wait_for()` polls and yields.
- `wait_for(timeout)` returns true when a sample is there, and false on timeout or once the channel will never
  deliver again. It notices a publisher that stops while it waits.
- The futex is not private (`FUTEX_PRIVATE_FLAG` is not set), so it works across processes and on the subscriber's
  read-only mapping.

## Evidence
- [`communication/wake_protocol.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/communication/wake_protocol.hpp),
  [`posix/futex.hpp`](https://github.com/obradovicn/zc/blob/master/include/zc/direct/posix/futex.hpp).
- Tests: `threads_a_sleeping_subscriber_is_woken_for_every_sample`,
  `threads_a_waiting_subscriber_notices_its_publisher_stopping`. MVP `wait_for`.

## Links
- child_of → [Protocols](README.md)
- related → [Publisher stop](publisher-stop.md)
