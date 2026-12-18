"""The comparison with other libraries: one row per dimension, one card per library.

Sources were read in December 2026 (releases named in the matrix). A cell is text, or (class, text)
with class good, mid, bad or na; the class only colours the cell.
"""
AS_OF = "December 2026"

DIMENSIONS = [
    ("version", "Version, license", "the release the row describes"),
    ("daemon", "Daemon or broker", "a process every participant depends on"),
    ("zero_copy", "Zero copy on one host (writer / reader)", "whether the sample is written and read in place"),
    ("isolation", "What a subscriber can write", "shared memory a subscriber can change, which others read"),
    ("slow", "Slow subscriber", "what happens when a subscriber does not keep up"),
    ("crash", "Crashed participant", "how resources of a dead process come back"),
    ("types", "Types for zero copy", "what a zero-copy sample may contain"),
    ("idl", "IDL", "how types are described"),
    ("safety", "Safety certification", "of the library itself, or of a separate product"),
    ("network", "Across hosts", "the same API over the network"),
    ("langs", "Languages, OS", ""),
    ("patterns", "Patterns", "besides publish/subscribe"),
]

GITHUB = "https://github.com/"

LIBRARIES = [
    {
        "id": "zec", "name": "zec_direct", "self": True,
        "cells": {
            "version": "0.1.0; no license file yet",
            "daemon": ("good", "no: the publisher serves its own socket"),
            "zero_copy": ("good", "loan in place / read in place, also for variable-size samples"),
            "isolation": ("mid", "through its mappings, only its own block and its mailbox word, both checked; pool "
                                 "and publisher block read-only, but not yet write-sealed against a deliberate "
                                 "reopen"),
            "slow": ("good", "per-subscriber grant: drops for that subscriber only, counted, gaps exact; or latest "
                             "only; the publisher never waits"),
            "crash": ("good", "pidfd proof of death: slot and buffers back at once, never on a timeout"),
            "types": ("good", "trivially copyable structs; bounded sequences and strings, checked on every access"),
            "idl": ("mid", "zidl, a small IDL of its own (C++ only)"),
            "safety": ("bad", "none; designed for freedom from interference, not assessed"),
            "network": ("bad", "no: one host"),
            "langs": ("bad", "C++17, header-only; Linux"),
            "patterns": ("bad", "publish/subscribe only"),
        },
    },
    {
        "id": "iceoryx2", "name": "iceoryx2",
        "cells": {
            "version": "0.10.1 (pre-release); MIT or Apache-2.0",
            "daemon": ("good", "no"),
            "zero_copy": ("good", "<code>loan_uninit</code> + <code>send</code> / <code>receive</code> in place"),
            "isolation": ("mid", "payload segment read-only; per-connection queues written by both ends; freedom "
                                 "from interference open on the roadmap"),
            "slow": ("good", "per-subscriber buffer (default 2), overwrite oldest; or retry / discard per service"),
            "crash": ("good", "dead-node detection by file lock; cleanup when nodes or services are created or "
                              "opened"),
            "types": ("mid", "self-contained <code>#[repr(C)]</code> types, slices; FlatBuffers since 0.10"),
            "idl": ("mid", "none (type names); FlatBuffers"),
            "safety": ("bad", "none; commercial support toward certification"),
            "network": ("mid", "no; gateways (Zenoh tunnel)"),
            "langs": ("good", "Rust; C, C++, Python; Linux, macOS, Windows, FreeBSD, QNX"),
            "patterns": ("good", "events, request/response, blackboard"),
        },
        "what": "Rust zero-copy IPC with C, C++ and Python bindings, maintained by ekxide as an Eclipse project.",
        "notes": "<p>The design closest to zec_direct: no daemon, the publisher owns its data segment and subscribers "
                 "map it read-only, every subscriber has a bounded buffer, and dead nodes are cleaned up without a "
                 "central process. The differences: its per-connection queues are shared memory that both ends "
                 "write, whereas a zec_direct subscriber writes only its own block and one mailbox word, which the "
                 "publisher checks; the "
                 "open-source roadmap still lists mixed-criticality isolation as open (ekxide offers it as a "
                 "commercial extension); and crashes are noticed through file locks when nodes or services are "
                 "created or opened, where zec_direct watches a pidfd from <code>collect()</code>. iceoryx2 offers "
                 "much more around it: more patterns, platforms and languages. Linux is a tier 2 platform, \"with a "
                 "restricted security and safety feature set\".</p>",
        "choose": "you need request/response, events or a blackboard as well, several languages or operating "
                  "systems, or Rust; and can accept a 0.x release.",
        "sources": [
            ("v0.10.1 release", GITHUB + "eclipse-iceoryx/iceoryx2/releases/tag/v0.10.1"),
            ("subscribers open the data segment read-only",
             GITHUB + "eclipse-iceoryx/iceoryx2/blob/v0.10.1/iceoryx2/src/port/details/data_segment.rs#L261"),
            ("per-connection submission and completion queues",
             GITHUB + "eclipse-iceoryx/iceoryx2/blob/v0.10.1/iceoryx2-cal/src/zero_copy_connection/common.rs#L169-L170"),
            ("roadmap: mixed criticality", GITHUB + "eclipse-iceoryx/iceoryx2/blob/v0.10.1/ROADMAP.md#L153-L154"),
            ("buffer, overflow and backpressure defaults",
             GITHUB + "eclipse-iceoryx/iceoryx2/blob/v0.10.1/iceoryx2/src/config.rs#L349-L362"),
            ("dead-node cleanup", GITHUB + "eclipse-iceoryx/iceoryx2/blob/v0.10.1/FAQ.md#L412-L415"),
            ("platform tiers", GITHUB + "eclipse-iceoryx/iceoryx2/blob/v0.10.1/README.md#L118-L148"),
            ("ekxide: iceoryx2 0.10", "https://ekxide.io/blog/iceoryx2-0.10-release/"),
            ("ekxide: lifecycle support and safety extensions", "https://ekxide.io/mission-critical-lifecycle-support/"),
        ],
    },
    {
        "id": "ecal", "name": "Eclipse eCAL",
        "cells": {
            "version": "6.1.1; Apache-2.0",
            "daemon": ("good", "no"),
            "zero_copy": ("mid", "opt-in <code>zero_copy_mode</code>: write callback on the locked file / pointer "
                                 "during the receive callback; default two copies"),
            "isolation": ("bad", "payload read-only, but files world-writable (0666) and the lock shared with the "
                                 "writer"),
            "slow": ("bad", "no queue: overwritten, with a drop counter; readers can block the writer"),
            "crash": ("mid", "registration timeout (10 s); lock taken over after 200 ms; stale files likely"),
            "types": ("mid", "bytes; serialization of your choice"),
            "idl": ("mid", "any: protobuf, FlatBuffers, Cap'n Proto"),
            "safety": ("bad", "none found"),
            "network": ("good", "yes: UDP multicast, TCP"),
            "langs": ("good", "C++, C, C#, Python; Windows, Linux"),
            "patterns": ("good", "RPC; record, replay, monitor tools"),
        },
        "what": "Brokerless publish/subscribe from Continental, an Eclipse incubating project, with shared-memory, "
                "UDP and TCP layers.",
        "notes": "<p>Network-transparent, serialization-agnostic, with mature tools (recorder, player, monitor). "
                 "On one host it copies twice by default. Its zero-copy mode writes through a callback on the locked "
                 "memory file and lets readers see the sample during their callback. Readers map the payload "
                 "read-only, but the files are created world-writable and readers take the same lock as the "
                 "writer, so a hung reader can stall the publisher. There is no per-subscriber queue: a slow reader "
                 "learns of drops from a counter.</p>",
        "choose": "you want a distributed system with good tooling and the serialization of your choice, on Windows "
                  "and Linux, and isolation between processes is not a requirement.",
        "sources": [
            ("releases", GITHUB + "eclipse-ecal/ecal/releases"),
            ("zero-copy mode", "https://eclipse-ecal.github.io/ecal/stable/advanced/layers/shm_zerocopy.html"),
            ("memory file: O_RDONLY readers, mode 0666",
             GITHUB + "eclipse-ecal/ecal/blob/v6.1.1/ecal/core/src/io/shm/linux/ecal_memfile_os.cpp#L46-L58"),
            ("readers and writer share one lock",
             GITHUB + "eclipse-ecal/ecal/blob/v6.1.1/ecal/core/src/io/shm/ecal_memfile.cpp#L194"),
            ("message drops", "https://eclipse-ecal.github.io/ecal/stable/advanced/message_drops.html"),
            ("performance", "https://eclipse-ecal.github.io/ecal/stable/advanced/performance.html"),
        ],
    },
    {
        "id": "cyclone", "name": "Cyclone DDS",
        "cells": {
            "version": "11.1.0; EPL-2.0 or BSD-3-Clause",
            "daemon": ("mid", "iceoryx classic plugin: RouDi; iceoryx2 plugin: none"),
            "zero_copy": ("mid", "<code>dds_request_loan</code> / <code>dds_take</code> loans, fixed-size types; "
                                 "others serialized"),
            "isolation": ("mid", "classic plugin: read-write unless RouDi groups are configured; iceoryx2 plugin: "
                                 "as iceoryx2"),
            "slow": ("mid", "keep-last: discard oldest; keep-all or keyed: blocks the producer"),
            "crash": ("mid", "RouDi heartbeat; iceoryx2 plugin: dead-node mechanism"),
            "types": ("mid", "fixed-size types"),
            "idl": ("good", "OMG IDL (idlc)"),
            "safety": ("bad", "none; vendor working toward ISO 26262"),
            "network": ("good", "yes"),
            "langs": ("good", "C, C++, Python; Linux, macOS, Windows, QNX, RTOSes"),
            "patterns": ("good", "DDS: keyed topics, history, durability"),
        },
        "what": "Eclipse's DDS implementation; shared memory through PSMX plugins for iceoryx classic or iceoryx2.",
        "notes": "<p>Full DDS, with discovery over the network. With a PSMX plugin configured, loans give zero copy "
                 "for fixed-size types; other types are serialized into shared memory. The iceoryx classic plugin "
                 "needs the RouDi daemon and maps segments read-write unless RouDi is configured with separate "
                 "groups, and iceoryx classic reaches its end of life at the end of 2026. The iceoryx2 plugin is "
                 "early. Keep-all or keyed readers can block the producer.</p>",
        "choose": "you need DDS interoperability and want shared memory for fixed-size types underneath.",
        "sources": [
            ("11.1.0 release", GITHUB + "eclipse-cyclonedds/cyclonedds/releases/tag/11.1.0"),
            ("loan API: fixed-size types only",
             GITHUB + "eclipse-cyclonedds/cyclonedds/blob/11.1.0/src/core/ddsc/include/dds/ddsc/dds_public_loan_api.h#L31-L99"),
            ("iceoryx plugin: queue policies",
             GITHUB + "eclipse-cyclonedds/cyclonedds/blob/11.1.0/src/psmx_iox/src/psmx_iox_impl.cpp#L269-L303"),
            ("iceoryx classic: segment access",
             GITHUB + "eclipse-iceoryx/iceoryx/blob/v2.0.8/iceoryx_posh/source/runtime/shared_memory_user.cpp#L36"),
            ("ZettaScale on ISO 26262", "https://zettascale.tech/cyclone-dds/"),
        ],
    },
    {
        "id": "fastdds", "name": "Fast DDS",
        "cells": {
            "version": "3.6.3; Apache-2.0",
            "daemon": ("good", "no"),
            "zero_copy": ("mid", "data sharing + <code>loan_sample</code> / loaned <code>take</code>"),
            "isolation": ("mid", "data sharing: writer's pool read-only, its contents trusted; SHM transport: "
                                 "read-write"),
            "slow": ("bad", "data sharing: the writer blocks until readers acknowledge (<code>max_blocking_time"
                            "</code>)"),
            "crash": ("mid", "participant lease; SHM transport: lock files and watchdog; data sharing: stale files"),
            "types": ("mid", "plain, bounded, non-keyed types"),
            "idl": ("good", "OMG IDL (Fast DDS-Gen)"),
            "safety": ("mid", "open source: none; separate Safe DDS 4.0: ASIL D (TÜV SÜD), with zero copy"),
            "network": ("good", "yes"),
            "langs": ("mid", "C++ (Python in progress); Linux, Windows, macOS"),
            "patterns": ("good", "DDS; content filters; RPC (Pro)"),
        },
        "what": "eProsima's DDS, the default ROS 2 middleware; zero copy through data sharing and loans.",
        "notes": "<p>With data sharing, readers map the writer's pool read-only, as in zec_direct, but they trust its "
                 "contents, and a reliable writer blocks until readers acknowledge (up to "
                 "<code>max_blocking_time</code>) rather than dropping for the slow reader only. The separate "
                 "shared-memory transport maps read-write. Zero copy needs plain, bounded, non-keyed types. "
                 "eProsima's separate, commercial Safe DDS 4.0 is certified to ASIL D by TÜV SÜD and added zero copy "
                 "in November 2026.</p>",
        "choose": "you live in DDS or ROS 2; or, as Safe DDS, you need a certified product now.",
        "sources": [
            ("releases", GITHUB + "eProsima/Fast-DDS/releases"),
            ("zero copy", "https://fast-dds.docs.eprosima.com/en/latest/fastdds/use_cases/zero_copy/zero_copy.html"),
            ("data sharing: blocking writer", "https://fast-dds.docs.eprosima.com/en/latest/fastdds/transport/datasharing.html"),
            ("readers open the pool read-only",
             GITHUB + "eProsima/Fast-DDS/blob/v3.6.3/src/cpp/rtps/DataSharing/ReaderPool.hpp#L121-L123"),
            ("SHM transport: shared read-write",
             "https://fast-dds.docs.eprosima.com/en/latest/fastdds/transport/shared_memory/shared_memory.html"),
            ("Safe DDS 4.0: ASIL D and zero copy",
             "https://www.eprosima.com/news/safe-dds-4-0-achieves-iso-26262-asil-d-certification-and-introduces-zero-copy-communication"),
        ],
    },
    {
        "id": "zenoh", "name": "Zenoh (SHM)",
        "cells": {
            "version": "1.10.2 (SHM API unstable); EPL-2.0 or Apache-2.0",
            "daemon": ("good", "no; router optional"),
            "zero_copy": ("mid", "explicit <code>ShmProvider</code> buffers / <code>ZShm</code> in place; "
                                 "transparent mode copies once"),
            "isolation": ("bad", "segments and their metadata mapped read-write"),
            "slow": ("mid", "one pool, buffers pinned by holders; the allocation policy decides (error, block)"),
            "crash": ("mid", "watchdog invalidates buffers; orphan sweep on Linux"),
            "types": ("mid", "bytes; typed access for pointer-free types"),
            "idl": ("bad", "none"),
            "safety": ("bad", "none; commercial offer in progress"),
            "network": ("good", "yes, from microcontrollers to the cloud"),
            "langs": ("good", "Rust, C, C++, Python; Linux, macOS, Windows, FreeBSD"),
            "patterns": ("good", "queries, storage, liveliness"),
        },
        "what": "Eclipse Zenoh: publish/subscribe, queries and storage from the edge to the cloud, with an optional "
                "shared-memory path.",
        "notes": "<p>One protocol from microcontrollers to the cloud. Shared memory is a build-time option; its "
                 "explicit provider API gives zero copy, and the transparent mode copies large payloads once into a "
                 "runtime pool. Segments and their metadata are mapped read-write by every participant, and buffers "
                 "come from one pool shared by reference count rather than a grant per subscriber. A watchdog "
                 "reclaims the buffers of crashed processes.</p>",
        "choose": "you need one protocol across hosts and devices, and shared memory is an optimisation rather than "
                  "an isolation boundary.",
        "sources": [
            ("1.10.2 release", GITHUB + "eclipse-zenoh/zenoh/releases/tag/1.10.2"),
            ("SHM API status", "https://docs.rs/zenoh/latest/zenoh/shm/index.html"),
            ("segments mapped read-write", GITHUB + "eclipse-zenoh/zenoh/blob/1.10.2/commons/zenoh-shm/src/shm/unix.rs#L138"),
            ("SHM defaults", GITHUB + "eclipse-zenoh/zenoh/blob/1.10.2/DEFAULT_CONFIG.json5#L746-L781"),
            ("maintainers on ISO 26262", GITHUB + "eclipse-zenoh/roadmap/discussions/167"),
        ],
    },
    {
        "id": "connext", "name": "RTI Connext",
        "cells": {
            "version": "7.7.0 LTS; commercial",
            "daemon": ("good", "no"),
            "zero_copy": ("mid", "<code>get_loan</code> / <code>take</code> in place, checked with "
                                 "<code>is_data_consistent()</code>"),
            "isolation": ("na", "not documented; overwrites detected, not prevented"),
            "slow": ("mid", "reliable: unacknowledged samples not reused; keep-all blocks <code>write()</code>"),
            "crash": ("bad", "participant lease (100 s); leftover segments need <code>ipcrm</code>"),
            "types": ("mid", "fixed-size, or FlatData (C++)"),
            "idl": ("good", "OMG IDL or XML (rtiddsgen)"),
            "safety": ("mid", "Professional: none; separate Connext Drive / Cert: ASIL D (TÜV SÜD)"),
            "network": ("good", "yes"),
            "langs": ("good", "C, C++, Java, C#, Python; Linux, QNX, INTEGRITY, VxWorks, Windows, …"),
            "patterns": ("good", "DDS; RPC; recording, persistence"),
        },
        "what": "Commercial DDS with Zero Copy over shared memory and FlatData.",
        "notes": "<p>Mature, with long-term support and wide platform coverage. Zero Copy sends references to samples "
                 "in the writer's segment; the reader calls <code>is_data_consistent()</code> after use, which "
                 "detects an overwrite rather than preventing it. Whether readers map the segment read-only is not "
                 "documented. The separately sold Connext Drive and Connext Cert are certified to ASIL D by TÜV SÜD; "
                 "Cert has its own zero-copy variant.</p>",
        "choose": "you need supported, certified commercial DDS and its tooling.",
        "sources": [
            ("releases", "https://community.rti.com/connext-releases"),
            ("Zero Copy transfer over shared memory",
             "https://community.rti.com/static/documentation/connext-dds/current/doc/manuals/connext_dds_professional/users_manual/users_manual/SendingLDZeroCopyUsing.htm"),
            ("leftover segments", "https://community.rti.com/kb/high-cpu-usage-after-shmem-resources-are-removed-third-party"),
            ("Connext Drive", "https://www.rti.com/en/products/connext-drive"),
            ("Connext Cert zero copy",
             "https://community.rti.com/static/documentation/connext-cert/2.4.16/doc/html/usersmanual/zerocopy.html"),
        ],
    },
    {
        "id": "aeron", "name": "Aeron",
        "cells": {
            "version": "1.54.4; Apache-2.0",
            "daemon": ("bad", "media driver (standalone or embedded)"),
            "zero_copy": ("mid", "<code>tryClaim</code> (one frame) / <code>poll</code> in place"),
            "isolation": ("bad", "logs and position counters mapped read-write"),
            "slow": ("bad", "back-pressure from the slowest subscriber; untethered ones dropped after 5 s"),
            "crash": ("mid", "client liveness timeout (10 s); a dead subscriber stalls the publisher until then"),
            "types": ("mid", "bytes, one frame per claim"),
            "idl": ("mid", "SBE, its companion codec"),
            "safety": ("bad", "none found"),
            "network": ("good", "yes: UDP unicast and multicast"),
            "langs": ("mid", "Java, C, C++; 64-bit Linux for production"),
            "patterns": ("good", "archive, cluster, request/response"),
        },
        "what": "Low-latency messaging from the capital markets: UDP and IPC through log buffers, with a media "
                "driver.",
        "notes": "<p>Very high throughput. <code>tryClaim</code> writes in place, one frame at most, and subscribers "
                 "read in place; but every client maps logs and position counters read-write, and the slowest "
                 "tethered subscriber holds the publisher back. A media driver, standalone or embedded, is required. "
                 "There is no safety positioning.</p>",
        "choose": "throughput matters most, every process is trusted, and you may want reliable UDP, archive or "
                  "cluster too.",
        "sources": [
            ("1.54.4 release", GITHUB + "aeron-io/aeron/releases/tag/1.54.4"),
            ("tryClaim", GITHUB + "aeron-io/aeron/blob/1.54.4/aeron-client/src/main/java/io/aeron/Publication.java#L521-L557"),
            ("log buffers mapped read-write",
             GITHUB + "aeron-io/aeron/blob/1.54.4/aeron-client/src/main/java/io/aeron/LogBuffers.java#L69-L72"),
            ("back-pressure and untethered subscribers",
             GITHUB + "aeron-io/aeron/blob/1.54.4/aeron-driver/src/main/java/io/aeron/driver/IpcPublication.java#L485-L499"),
            ("IPC cookbook", "https://aeron.io/docs/aeron-cookbook/ipc/"),
        ],
    },
    {
        "id": "ros2", "name": "ROS 2 loaned messages",
        "cells": {
            "version": "Lyrical Luth; Apache-2.0",
            "daemon": ("mid", "depends on the RMW"),
            "zero_copy": ("mid", "publisher loans with Fast DDS (data sharing) or Cyclone + SHM; subscription "
                                 "loans not in rclcpp's user API"),
            "isolation": ("na", "depends on the RMW"),
            "slow": ("na", "QoS of the RMW"),
            "crash": ("na", "depends on the RMW"),
            "types": ("mid", "POD messages: no strings or sequences"),
            "idl": ("good", ".msg / IDL (rosidl)"),
            "safety": ("mid", "core: none; Apex.OS Cert (separate): ASIL B SEooC"),
            "network": ("good", "yes, through the RMW"),
            "langs": ("mid", "C++ (loans); Ubuntu, Windows"),
            "patterns": ("good", "services, actions, parameters"),
        },
        "what": "The loan API of rclcpp, rcl and rmw; the middleware underneath does the work.",
        "notes": "<p>Publisher loans work for POD messages with Fast DDS (data sharing switched on) or Cyclone DDS "
                 "with shared memory; the Connext and Zenoh RMWs do not support loans. Subscription loans are not "
                 "exposed in rclcpp's user API, and the documentation calls loaned messages on subscriptions \"not "
                 "safe\" for now. Isolation, slow-subscriber policy and crash handling are those of the RMW. Apex.OS "
                 "Cert, a separate product based on ROS 2, is assessed at ASIL B as a SEooC.</p>",
        "choose": "your system is ROS 2; a library like zec_direct fits below or beside it, not in place of it.",
        "sources": [
            ("zero-copy design", "https://design.ros2.org/articles/zero_copy.html"),
            ("borrow_loaned_message", GITHUB + "ros2/rclcpp/blob/be0b672adc/rclcpp/include/rclcpp/publisher.hpp#L197-L203"),
            ("loans on subscriptions not safe", GITHUB + "ros2/rclcpp/issues/2401"),
            ("rmw_zenoh: no loans", GITHUB + "ros2/rmw_zenoh/blob/f12ad40404/rmw_zenoh_cpp/src/rmw_zenoh.cpp#L561-L572"),
            ("Apex.OS Cert", "https://www.apex.ai/apexoscert"),
        ],
    },
    {
        "id": "vsomeip", "name": "vsomeip",
        "cells": {
            "version": "3.8.0; MPL-2.0",
            "daemon": ("bad", "a routing manager per host"),
            "zero_copy": ("bad", "none: copies over UNIX domain sockets"),
            "isolation": ("na", "no shared memory; optional uid/gid policy"),
            "slow": ("bad", "unbounded local send queue by default; drops new messages when limited"),
            "crash": ("mid", "a closed socket deregisters the client"),
            "types": ("na", "bytes, serialized"),
            "idl": ("mid", "Franca IDL, through CommonAPI"),
            "safety": ("bad", "none found"),
            "network": ("good", "yes: SOME/IP over UDP and TCP"),
            "langs": ("mid", "C++20; Linux, QNX, Android, Windows"),
            "patterns": ("good", "request/response, events, fields, service discovery, E2E"),
        },
        "what": "COVESA's SOME/IP implementation, originally from BMW.",
        "notes": "<p>Service-oriented communication with service discovery, request/response, events and fields, "
                 "network-transparent by design. On one host it copies over UNIX domain sockets, through a routing "
                 "manager: it has no shared-memory path at all. Local send queues are unbounded by default. Access "
                 "control is an opt-in uid/gid policy.</p>",
        "choose": "you need SOME/IP on the wire, or its service model; pair it with a zero-copy IPC for large local "
                  "data.",
        "sources": [
            ("3.8.0 release", GITHUB + "COVESA/vsomeip/releases/tag/3.8.0"),
            ("routing manager", GITHUB + "COVESA/vsomeip/blob/3.8.0/documentation/vsomeipUserGuide.md#L211-L239"),
            ("local endpoints: queue and drops",
             GITHUB + "COVESA/vsomeip/blob/3.8.0/implementation/endpoints/src/local_endpoint.cpp#L193-L222"),
            ("configuration: queue limits, security",
             GITHUB + "COVESA/vsomeip/blob/3.8.0/documentation/vsomeipConfiguration.md#L368"),
        ],
    },
]
