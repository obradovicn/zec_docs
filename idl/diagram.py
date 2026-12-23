"""The diagram of idl.html: what is configured when, for a lidar driver and a ground filter.

The block diagram reads top to bottom in time: three bands of files written by people (design,
development, integration), the tool, what it generates, and the two processes at run time. The
sequence walks through it. {{V:name}} is a value the prototype computed (idl/out/values.json);
code references name snippets of gen.py (SNIPPETS). Shapes and kinds: guide/diagrams.py.
"""
from diagrams import arrow, block, group, note, part, step

WHEN = "<b>When</b>: "


def blocks():
    return {
        "w": 1000, "h": 790,
        "groups": [
            group("g_design", "design · once per channel · interface owner, performance team", 4, 4, 992, 96, "spec",
                  WHEN + "once per channel, when it is designed or changed.<br>The interface owner states what the data "
                  "means and what flows; the performance team decides how it is laid out. Nothing here knows which "
                  "processes will run, at which integrity, or how many subscribers a topic will have."),
            group("g_dev", "development · per application, next to its code · each team", 4, 108, 992, 96, "spec",
                  WHEN + "while an application is developed.<br>The team that owns the code states, next to it, what "
                  "the code publishes and subscribes to, and how many samples it keeps: numbers only that team knows."),
            group("g_int", "platform and integration · per platform, per vehicle variant · platform team, integrator",
                  4, 212, 992, 90, "spec",
                  WHEN + "per platform, and per vehicle variant.<br>The platform team states how channels are carried. "
                  "System integration states which topics exist and on which transport, which processes run, at which "
                  "integrity, under which uid, and which topic each publisher and subscriber connects to."),
            group("g_tool", "every build · zidl", 4, 310, 992, 100, "build",
                  WHEN + "every build.<br>zidl evaluates every file, checks them together and writes the code and the "
                  "reports; nobody edits its output. For this page, a prototype in <code>idl/prototype</code> does all of "
                  "it.", lb=True),
            group("g_out", "generated · compiled into each application", 4, 418, 992, 96, "build",
                  WHEN + "every build.<br>Two applications built apart agree on the layout, the slots and the sizes "
                  "because they are built from the same IR."),
            group("g_pdrv", "lidar_driver · QM · uid {{V:publisher_uid}}", 4, 530, 320, 252, "process",
                  WHEN + "run time.<br>The publisher's process, developed to QM. Its io creates the topic's objects, "
                  "sized by the Config.", ["sketch:driver"], lb=True),
            group("g_mem", "{{V:topic}} · shared memory", 340, 530, 320, 214, "memory",
                  WHEN + "start-up.<br>The topic's shared objects, memfds sealed against resizing and sized by the "
                  "Config: a pool of {{V:pool}} buffers of "
                  "{{V:buffer}} B ({{V:pool_bytes}}), the publisher's block and the mailbox of slot {{V:slot}}. The "
                  "subscriber's own block, through which it gives buffers back, is not drawn.", lb=True),
            group("g_pflt", "ground_filter · ASIL B · uid {{V:reader_uid}}", 676, 530, 320, 252, "process",
                  WHEN + "run time.<br>The subscriber's process, developed to ASIL B.", ["sketch:filter"], lb=True),
        ],
        "blocks": [
            # design
            block("b_repr", "idl/perception/repr.lua", 30, 30, 240, 58, "spec",
                  WHEN + "design. <b>Who</b>: the performance team.<br><b>Configures</b>: one encoding per field, each "
                  "checked against the model (a 16-bit intensity meets 1e-4; 8 bits would not); the points as columns "
                  "with room for {{V:capacity}}; stamp, points and quality in the first cache line.<br><b>Determines</b>: "
                  "<code>kBufferSize</code> = {{V:buffer}} B, and the layout id {{V:layout_id}}, which both applications "
                  "must share to read in place.", ["lua:repr.columns", "out:layout"],
                  sub="how it is laid out · performance team"),
            block("b_model", "idl/perception/model.lua", 380, 30, 240, 58, "spec",
                  WHEN + "design. <b>Who</b>: the interface owner.<br><b>Configures</b>: what a scan is: a time stamp, a "
                  "frame name of at most 32 ASCII characters, at most {{V:capacity}} points (each with a position in "
                  "metres within ±300 m to 1 mm, an intensity in 0..1 to 1e-4, a laser number 0..127 and a valid flag), "
                  "the share of each laser blocked by dirt, and an optional quality.<br><b>Determines</b>: the type id "
                  "{{V:type_id}}. No bytes, no field order, no layout.", ["lua:model.pointcloud", "lua:quantities"],
                  sub="what a scan is · interface owner"),
            block("b_chan", "idl/perception/lidar.lua", 730, 30, 240, 58, "spec",
                  WHEN + "design. <b>Who</b>: the interface owner.<br><b>Configures</b>: what flows from a lidar, wherever "
                  "it is mounted: <code>lidar.points</code>, an event of <code>PointCloud</code> at {{V:rate}}, laid out as "
                  "<code>PointCloud.columns</code>; and <code>lidar.status</code>, a field.<br><b>Determines</b>: what a "
                  "topic of the channel carries; the default delivery (an event: queue; a field: latest); the "
                  "representation that zero-copy partners share; and the rate the monitors check.", ["lua:lidar"],
                  sub="what flows · interface owner"),
            # development
            block("b_dio", "apps/lidar_driver/io.lua", 30, 134, 300, 58, "spec",
                  WHEN + "development. <b>Who</b>: the driver team.<br><b>Configures</b>: the publisher "
                  "<code>scan_writer</code> on <code>lidar.points</code>. It writes whole scans and holds one loan at a "
                  "time, so it states no <code>working</code>.<br><b>Determines</b>: <code>kWorking</code> = "
                  "{{V:kWorking}}; the view <code>ScanWriter</code>. That every field is written before "
                  "<code>publish()</code> is the driver's concern, as with any struct it fills.", ["lua:driver"],
                  sub="publisher scan_writer · driver team"),
            block("b_fio", "apps/ground_filter/io.lua", 670, 134, 300, 58, "spec",
                  WHEN + "development. <b>Who</b>: the ground filter team.<br><b>Configures</b>: the subscriber "
                  "<code>ground_input</code> on <code>lidar.points</code>: only the newest scan (<code>latest</code>), one "
                  "held at a time (<code>hold = {{V:hold}}</code>); sleep until a scan comes; scans older than "
                  "{{V:max_age}} are reported, not used; and the {{V:reads}} fields it reads: the stamp, the heights "
                  "(<code>position.z</code>) and the valid flags. <code>read</code> is optional: without it, every "
                  "field.<br><b>Determines</b>: its grant, {{V:kGrant}} (hold + 1 with latest delivery); wake-ups; the "
                  "age monitor; the view <code>GroundInput</code>; and what a snapshot copies: {{V:snapshot}} B per "
                  "scan.", ["lua:filter"], sub="subscriber ground_input · filter team"),
            # integration
            block("b_transp", "platform/transports.lua", 30, 236, 250, 56, "spec",
                  WHEN + "per platform. <b>Who</b>: the platform team.<br><b>Configures</b>: <code>shm</code>, zec_direct's "
                  "shared memory, and <code>shm_sealed</code>, which also makes a published buffer read-only for its "
                  "publisher.<br><b>Determines</b>: <code>kSealPublished</code> of every topic on it: {{V:kSealPublished}} "
                  "for <code>{{V:transport}}</code>. Room is not stated here: it depends on one topic in one deployment.",
                  ["lua:transports"], sub="how it is carried · platform team"),
            block("b_deploy", "deploy/two_apps.lua", 620, 236, 300, 56, "spec",
                  WHEN + "integration. <b>Who</b>: the integrator.<br><b>Configures</b>: the topic <code>{{V:topic}}</code>, "
                  "carrying <code>lidar.points</code> on <code>{{V:transport}}</code>, with no room stated; "
                  "<code>lidar_driver</code> at QM under uid {{V:publisher_uid}}, connecting <code>scan_writer</code>; "
                  "<code>ground_filter</code> at ASIL B under uid {{V:reader_uid}}, connecting "
                  "<code>ground_input</code>.<br><b>Determines</b>: <code>kSubscribers</code> = {{V:kSubscribers}}; "
                  "<code>kIntegrity</code> = {{V:kIntegrity}}; slot {{V:slot}} and the access rule for uid "
                  "{{V:reader_uid}}; and, because the connection states no <code>snapshot</code> and ASIL B is above QM, "
                  "that the filter reads checked snapshots and never the shared buffer. <code>snapshot = false</code> "
                  "would read in place, and needs a transport that seals.", ["lua:two_apps"],
                  sub="topic · processes · integrity · uids · connections"),
            # every build
            block("b_eval", "evaluate", 30, 334, 170, 56, "tool",
                  "Each file runs in its own Lua 5.4 sandbox: only the vocabulary (<code>record</code>, "
                  "<code>repr</code>, <code>channel</code>, <code>subscriber</code>, …) and pure helpers; an unknown name is an error; "
                  "<code>pairs()</code> runs in sorted order; a step limit ends a loop that never ends. Every node keeps "
                  "the file and line it came from.", ["ir:ground_input"], sub="a Lua sandbox per file"),
            block("b_ir", "IR", 228, 334, 160, 56, "build",
                  "The intermediate representation: canonical JSON with sorted keys, every node with its file and line. "
                  "The checker and the generators read only this, and reviewers read its diff: Lua is for writing, the "
                  "IR is the contract.", ["ir:point", "ir:repr.points"], sub="JSON · file:line on every node"),
            block("b_check", "check", 416, 334, 170, 56, "tool",
                  "Checks all files together and names the line to change: every encoding against the model; capacities "
                  "against maxima; every path a subscriber reads; every option name; one publisher per topic; the room "
                  "of every topic; a transport that seals for every subscriber that reads in place above its "
                  "publisher; distinct uids; connections to topics of the right channel.", ["out:mistakes"],
                  sub="all files together"),
            block("b_gen", "generate", 614, 334, 160, 56, "tool",
                  "Writes what each application compiles: the topic's Config (<code>{{V:struct}}</code>), the "
                  "subscriber options, a view per publisher and subscriber, each process's io, and the reports. Every "
                  "number is derived: "
                  "<code>kGrant</code> {{V:kGrant}} from <code>hold = {{V:hold}}</code>; <code>kRing</code> {{V:kRing}}, "
                  "the next power of two; a pool of {{V:pool}} buffers, the isolation minimum.",
                  ["gen:topic", "gen:reader", "gen:view.ground"], sub="Configs · options · views · io"),
            block("b_reports", "reports", 802, 334, 170, 56, "build",
                  "What reviewers read instead of computing it: sizing (Configs, pools, snapshot costs), layout (offsets "
                  "and cache lines), cost (cache lines per reader and layout) and data flow (who reads each field, at "
                  "which integrity and how).", ["out:sizing_two_apps", "out:cost"], sub="sizing · layout · cost · flow"),
            # generated
            block("b_dview", "ScanWriter", 20, 444, 180, 58, "build",
                  "A writable view of every field of a scan: the only way the driver's code touches a loan. That every "
                  "field is written is the driver's concern: <code>loan()</code> does not clear a buffer.",
                  ["gen:view.writers"], sub="lidar_driver's view"),
            block("b_dgen", "lidar_driver io", 210, 444, 180, 58, "build",
                  "The publisher's side of <code>{{V:topic}}</code>: a <code>TopicServer</code> that gives uid "
                  "{{V:reader_uid}} slot {{V:slot}} and refuses every other uid.", ["gen:topics"],
                  sub="server · slot table"),
            block("b_config", "{{V:struct}}", 410, 444, 180, 58, "build",
                  "The Config both applications compile: <code>kSubscribers</code> {{V:kSubscribers}}, "
                  "<code>kGrant</code> {{V:kGrant}}, <code>kRing</code> {{V:kRing}}, <code>kWorking</code> {{V:kWorking}}, "
                  "<code>kBufferSize</code> {{V:buffer}}, <code>kSealPublished</code> {{V:kSealPublished}}, "
                  "<code>kIntegrity</code> {{V:kIntegrity}}, and the layout id as the type id. It is today's zec_direct "
                  "Config: the library checks it at compile time, and a pool of {{V:pool}} buffers is its isolation "
                  "minimum.", ["gen:topic"], sub="the topic's Config"),
            block("b_fgen", "ground_filter io", 610, 444, 180, 58, "build",
                  "The subscriber's side of <code>{{V:topic}}</code>: a <code>TopicClient</code> set up from "
                  "<code>{{V:reader_struct}}</code>: latest delivery, wake-ups, <code>zero_copy_integrity</code> "
                  "{{V:zero_copy_integrity}}, and snapshots, because the connection states none and B is above QM; and a "
                  "monitor that reports scans older than {{V:max_age}} and skipped ones.", ["gen:reader", "sketch:filter"],
                  sub="client · latest · snapshots"),
            block("b_fview", "GroundInput", 800, 444, 180, 58, "build",
                  "A read-only view of the stamp, the heights and the valid flags. <code>estimate_ground()</code> takes "
                  "it as its parameter: code that touches another field does not compile, and a new layout does not "
                  "change the algorithm.", ["gen:view.ground"], sub="ground_filter's view"),
            # run time: lidar_driver
            block("b_scan", "scan assembler", 20, 556, 288, 52, "app",
                  "Writes stamp, frame and points into the loaned buffer through <code>ScanWriter</code>: the only "
                  "copy is the one that produces the data.", ["sketch:driver"], sub="ScanWriter: stamp, frame, points"),
            block("b_health", "health monitor", 20, 618, 288, 48, "app",
                  "Reads the laser numbers and valid flags of the same loan, and writes blocked and quality through the "
                  "same <code>ScanWriter</code>.", ["sketch:driver"], sub="ScanWriter: blocked, quality"),
            block("b_pub", "Publisher · TopicServer", 20, 676, 288, 80, "lib",
                  "zec_direct's publisher and the generated server: it lends one of the {{V:pool}} buffers, publishes "
                  "the scan as the newest offer of slot {{V:slot}}, and at start-up admits uid {{V:reader_uid}} to its "
                  "slot.", ["gen:topics"], sub="loan · publish · admit by uid"),
            # run time: shared memory
            block("b_pool", "Pool", 356, 556, 288, 52, "pubmem",
                  "{{V:pool}} buffers of {{V:buffer}} B, laid out as <code>PointCloud.columns</code>. "
                  "<code>lidar_driver</code> writes them through loans; <code>ground_filter</code> maps them read-only.",
                  ["out:layout"], sub="{{V:pool}} × {{V:buffer}} B"),
            block("b_pblock", "PublisherBlock", 356, 618, 288, 48, "pubmem",
                  "Written by the publisher only. Its header holds the publisher's integrity (QM) and the layout's "
                  "fingerprint, which the client checks when it joins; per scan it holds the offered buffer's "
                  "descriptor.", [], sub="header: integrity QM · layout"),
            block("b_mbox", "Mailbox of slot {{V:slot}}", 356, 676, 288, 46, "mail",
                  "One word, the only one both sides write: the publisher offers its newest scan here, the subscriber "
                  "takes the offer by exchanging the word with 0.", [], sub="the newest offer"),
            # run time: ground_filter
            block("b_sub", "Subscriber · TopicClient", 692, 556, 288, 110, "lib",
                  "zec_direct's subscriber and the generated client: joins slot {{V:slot}}, takes the newest offer and, "
                  "because the publisher is QM, copies the header and the two columns it reads ({{V:snapshot}} B) into "
                  "private memory and validates the copy before anyone reads it.", ["gen:view.ground"],
                  sub="latest · wake-ups · snapshots"),
            block("b_est", "estimate_ground", 692, 690, 140, 66, "app",
                  "<code>estimate_ground(const GroundInput &amp;)</code>: the algorithm knows its subscriber's view and "
                  "nothing else.", ["sketch:filter"], sub="takes a GroundInput"),
            block("b_mon", "age monitor", 840, 690, 140, 66, "app",
                  "Generated from <code>max_age</code> and the channel's rate: a scan older than {{V:max_age}}, or "
                  "skipped scans, are reported to the application.", ["sketch:filter"], sub="≤ {{V:max_age}} · gaps"),
        ],
        "arrows": [
            arrow("a_repr_model", "b_repr", "b_model", "read", "checked against",
                  "Every encoding is checked against the model's limits and every capacity against its maximum. An "
                  "8-bit intensity would stop the build, naming both lines: <code>repr.lua:17</code> and "
                  "<code>model.lua:10</code>.", ["out:mistakes"]),
            arrow("a_chan_model", "b_chan", "b_model", "read", "carries",
                  "The channel carries the model's record: whoever subscribes to <code>lidar.points</code> gets a "
                  "<code>PointCloud</code>.", ["lua:lidar"]),
            arrow("a_conn_d", "b_deploy", "b_dio", "flow", "connects",
                  "The deployment connects the publisher <code>scan_writer</code> of <code>lidar_driver</code> to the "
                  "topic <code>{{V:topic}}</code>.", ["lua:two_apps"], fs="t", fp=0.08, ts="r", tp=0.5),
            arrow("a_conn_f", "b_deploy", "b_fio", "flow", "connects",
                  "The deployment connects the subscriber <code>ground_input</code> of <code>ground_filter</code> to the "
                  "topic <code>{{V:topic}}</code>.", ["lua:two_apps"]),
            arrow("a_uses", "b_deploy", "b_transp", "read", "uses",
                  "The topic names its transport, <code>{{V:transport}}</code>; the transport knows no topic.",
                  ["lua:two_apps", "lua:transports"]),
            arrow("a_files", "g_int", "b_eval", "flow", "every file",
                  "zidl reads every spec file of the bands above, not only the ones a deployment names: a "
                  "mistake in any of them stops the build."),
            arrow("a_eval_ir", "b_eval", "b_ir", "flow", "", "The evaluator writes the IR.", t="writes the IR"),
            arrow("a_ir_check", "b_ir", "b_check", "flow", "", "The checker reads only the IR.", t="checks the IR"),
            arrow("a_check_gen", "b_check", "b_gen", "flow", "",
                  "Nothing is generated while the checker has findings.", t="only without findings"),
            arrow("a_gen_reports", "b_gen", "b_reports", "flow", "", "The reports come from the same derivation as "
                  "the code.", t="reports"),
            arrow("a_gen_out", "b_gen", "g_out", "flow", "", "The generators write the headers each application "
                  "compiles.", t="writes the headers"),
            arrow("a_dview", "b_dview", "g_pdrv", "flow", "", "The publisher's view is compiled into "
                  "<code>lidar_driver</code>.", t="compiled into lidar_driver"),
            arrow("a_dgen", "b_dgen", "g_pdrv", "flow", "", "The io and the Config are compiled into "
                  "<code>lidar_driver</code>.", t="compiled into lidar_driver"),
            arrow("a_config", "b_config", "g_mem", "flow", "", "The Config sizes every shared object; both "
                  "applications compile the same one.", t="sizes the shared objects"),
            arrow("a_fgen", "b_fgen", "g_pflt", "flow", "", "The io, the monitor and the Config are compiled "
                  "into <code>ground_filter</code>.", t="compiled into ground_filter"),
            arrow("a_fview", "b_fview", "g_pflt", "flow", "", "The view is compiled into <code>ground_filter</code>.",
                  t="compiled into ground_filter"),
            arrow("a_scan_pool", "b_scan", "b_pool", "write", "writes",
                  "Stamp, frame and points, in place in the loaned buffer.", ["gen:view.writers"]),
            arrow("a_health_pool", "b_health", "b_pool", "write", "writes",
                  "Blocked and quality, in the same buffer.", ["gen:view.writers"]),
            arrow("a_pub_pblock", "b_pub", "b_pblock", "write", "writes",
                  "The header once (integrity, layout fingerprint); per scan, the descriptor of the offered buffer.",
                  fp=0.1, tp=0.75),
            arrow("a_pub_mbox", "b_pub", "b_mbox", "write", "offers",
                  "The newest scan; an older offer the filter did not take is withdrawn.", fp=0.5, tp=0.6),
            arrow("a_pool_sub", "b_pool", "b_sub", "read", "copies",
                  "The snapshot: the {{V:header}}-byte header, the heights ({{V:z_column}} B) and the valid flags "
                  "({{V:valid_column}} B): {{V:snapshot}} B, {{V:snapshot_share}} of the buffer, {{V:snapshot_rate}} "
                  "at {{V:rate}}.", ["gen:view.ground"], tp=0.24),
            arrow("a_pblock_sub", "b_pblock", "b_sub", "read", "checks",
                  "At join: the layout's fingerprint and the publisher's integrity.", tp=0.62),
            arrow("a_mbox_sub", "b_mbox", "b_sub", "read", "takes",
                  "Exchanges the word with 0: the offer is the filter's.", fp=0.5, tp=0.95),
            arrow("a_sub_est", "b_sub", "b_est", "call", "GroundInput",
                  "The validated snapshot, through the subscriber's view.", ["gen:view.ground"]),
            arrow("a_sub_mon", "b_sub", "b_mon", "call", "every take",
                  "The stamp of every scan, and the number skipped before it.", ["sketch:filter"]),
        ],
    }


def sequence():
    return {
        "parts": [part("owner", "interface owner"), part("perf", "performance team"), part("dteam", "driver team"),
                  part("fteam", "filter team"), part("plat", "platform team"), part("integ", "integrator"),
                  part("zidl", "zidl"), part("drv", "lidar_driver"), part("flt", "ground_filter")],
        "steps": [
            note(["owner"], "model: what a scan is",
                 "<b>Design</b>, once per record, by the interface owner. The model states what each field means and "
                 "its limits: at most {{V:capacity}} points; positions in metres within ±300 m to 1 mm; intensity in "
                 "0..1 to 1e-4. It gives the type id {{V:type_id}}. No bytes and no layout yet.",
                 ["lua:model.pointcloud", "lua:quantities"], ["b_model"]),
            note(["perf"], "representation: the points as columns",
                 "<b>Design</b>, by the performance team: one encoding per field, and the layout. The checker proves "
                 "that each encoding meets the model: <code>unorm16</code> steps by 1.5e-5, within the 1e-4 asked for. "
                 "Result: {{V:buffer}} B per buffer, a {{V:header}}-byte header, and the layout id {{V:layout_id}}.",
                 ["lua:repr.columns", "out:layout"], ["b_repr", "a_repr_model"]),
            note(["owner"], "channel {{V:channel}}: an event at {{V:rate}}",
                 "<b>Design</b>, by the interface owner. The channel <code>{{V:channel}}</code> carries a "
                 "<code>PointCloud</code> as an event at {{V:rate}}, laid out as <code>PointCloud.columns</code>: a queue "
                 "unless a subscriber asks for the newest sample only; the rate is what the monitors check. Every "
                 "lidar's points topic carries it.", ["lua:lidar"], ["b_chan", "a_chan_model"]),
            note(["dteam"], "publisher scan_writer: whole scans",
                 "<b>Development</b>, by the driver team, next to the driver's code. <code>scan_writer</code> publishes on "
                 "<code>{{V:channel}}</code> and writes every field of a scan. It holds one loan at a time, so it states "
                 "no <code>working</code>: <code>kWorking</code> = {{V:kWorking}}.", ["lua:driver"], ["b_dio"]),
            note(["fteam"], "subscriber: latest, hold {{V:hold}}, {{V:reads}} fields",
                 "<b>Development</b>, by the filter team. <code>ground_input</code> subscribes to "
                 "<code>{{V:channel}}</code>. Latest delivery with one scan held gives the grant: hold + 1 = "
                 "{{V:kGrant}}. <code>wake = \"on_data\"</code> turns on wake-ups, <code>max_age</code> becomes the age "
                 "monitor, and <code>read</code>, which is optional, becomes the view <code>GroundInput</code> and what a "
                 "snapshot copies.", ["lua:filter"], ["b_fio"]),
            note(["plat"], "transports: shm and shm_sealed",
                 "<b>Per platform</b>, by the platform team. <code>shm</code> carries topics in zec_direct's shared "
                 "memory; <code>shm_sealed</code> does the same and makes a published buffer read-only for its "
                 "publisher. A transport knows no topic: room is stated on the topic.", ["lua:transports"],
                 ["b_transp"]),
            note(["integ"], "a topic and two processes: QM and ASIL B",
                 "<b>Integration</b>, per vehicle variant, by system integration. The topic <code>{{V:topic}}</code> "
                 "carries <code>{{V:channel}}</code> on <code>{{V:transport}}</code>, with no room stated. The driver's "
                 "QM becomes <code>kIntegrity</code>; the filter's ASIL B is above it and its connection states no "
                 "<code>snapshot</code>, so the filter will read snapshots. Uids decide slots and access: uid "
                 "{{V:reader_uid}} gets slot {{V:slot}}. One subscriber: <code>kSubscribers</code> = {{V:kSubscribers}}.",
                 ["lua:two_apps"], ["b_deploy", "a_conn_d", "a_conn_f", "a_uses"]),
            note(["zidl"], "evaluate every file into the IR",
                 "<b>Every build.</b> zidl runs each file in its own sandbox and writes the IR: canonical JSON in which "
                 "every node carries its file and line. Reviewers read the IR's diff, not the Lua.",
                 ["ir:ground_input", "ir:two_apps"], ["b_eval", "b_ir", "a_files", "a_eval_ir"]),
            note(["zidl"], "check all files together",
                 "<b>Every build.</b> Encodings against the model, capacities against maxima, every path a subscriber "
                 "reads, every option name, one publisher per topic, the room of every topic, a transport that seals "
                 "for every subscriber in place above its publisher, uids and connections. Each finding names the line "
                 "to change; the example has none. Mistakes like these would stop the build:",
                 ["out:mistakes"], ["b_check", "a_ir_check"]),
            note(["zidl"], "derive: grant {{V:kGrant}}, ring {{V:kRing}}, pool {{V:pool}}",
                 "<b>Every build.</b> Nobody writes a Config. <code>kGrant</code> {{V:kGrant}} is hold + 1; "
                 "<code>kRing</code> {{V:kRing}} the next power of two; <code>kWorking</code> {{V:kWorking}}, because the "
                 "driver states no <code>working</code>; the pool of {{V:pool}} buffers ({{V:pool_bytes}}) is the "
                 "isolation minimum, "
                 "<code>kSubscribers × kGrant + kWorking</code>. The sizing report shows it for review.",
                 ["out:sizing_two_apps", "gen:topic"], ["b_gen", "a_check_gen", "b_config", "b_reports", "a_gen_reports"]),
            step("zidl", "drv", "Config, ScanWriter, io",
                 "<b>Build.</b> <code>lidar_driver</code> compiles the Config, its publisher's view and its io: the "
                 "server and the slot table. zec_direct's compile-time rules check the Config.",
                 ["gen:view.writers", "sketch:driver"],
                 ["a_gen_out", "b_dview", "b_dgen", "b_config", "a_dview", "a_dgen"]),
            step("zidl", "flt", "Config, options, GroundInput, io",
                 "<b>Build.</b> <code>ground_filter</code> compiles the same Config, its subscriber's options "
                 "<code>{{V:reader_struct}}</code>, the view <code>GroundInput</code>, its io and the age monitor. Its "
                 "algorithm depends on <code>GroundInput</code> only.",
                 ["gen:reader", "gen:view.ground", "sketch:filter"],
                 ["a_gen_out", "b_fview", "b_fgen", "b_config", "a_fview", "a_fgen"]),
            note(["drv"], "start: objects sized by the Config",
                 "<b>Start-up.</b> The driver's io creates the topic's objects as memfds sealed against resizing: "
                 "{{V:pool}} buffers of "
                 "{{V:buffer}} B ({{V:pool_bytes}}), and its block, whose header holds the integrity QM and the layout's "
                 "fingerprint.", ["gen:topic"], ["b_pub", "g_mem", "a_config", "b_pool", "b_pblock"]),
            step("flt", "drv", "connect as uid {{V:reader_uid}}",
                 "<b>Start-up.</b> The filter's io connects to the topic's socket and sends the layout's fingerprint "
                 "and the layout id. It asks for no slot.", [], ["b_sub", "b_pub"]),
            step("drv", "flt", "slot {{V:slot}}; a QM publisher: snapshots",
                 "<b>Start-up.</b> The server reads the peer's uid from the socket, finds {{V:reader_uid}} in the "
                 "generated slot table and admits it to slot {{V:slot}}; any other uid is refused. The client checks the "
                 "layout and reads the publisher's integrity: QM is below the <code>zero_copy_integrity</code> "
                 "{{V:zero_copy_integrity}} of its options, so <code>take()</code> is refused and it reads snapshots.",
                 ["gen:topics"], ["b_pub", "b_sub", "b_pblock", "a_pblock_sub"]),
            note(["drv"], "loan; assemble, then check health",
                 "<b>Every scan</b>, at {{V:rate}}. The driver loans one of the {{V:pool}} buffers. The scan assembler "
                 "writes stamp, frame and points through <code>ScanWriter</code>; the health monitor reads the laser "
                 "numbers and valid flags and writes blocked and quality through the same view.",
                 ["gen:view.writers"], ["b_scan", "b_health", "b_pool", "a_scan_pool", "a_health_pool"]),
            step("drv", "flt", "publish: the newest scan",
                 "<b>Every scan.</b> The descriptor goes into the publisher's block and the offer into the mailbox of "
                 "slot {{V:slot}}; an older offer the filter did not take is withdrawn. A sleeping filter is woken.",
                 [], ["b_pub", "b_mbox", "b_pblock", "a_pub_mbox", "a_pub_pblock"]),
            note(["flt"], "snapshot of {{V:reads}} fields: {{V:snapshot}} B",
                 "<b>Every scan.</b> The filter takes the offer, copies the header and the two columns it reads into "
                 "private memory ({{V:snapshot}} B, {{V:snapshot_share}} of the buffer, {{V:snapshot_rate}}) and "
                 "validates the copy. Nothing the QM driver does afterwards can change what the filter reads. (Today "
                 "zec_direct copies the whole sample; copying only the fields in <code>read</code> is one of the changes "
                 "the chain needs.)", ["gen:view.ground"], ["b_sub", "b_mbox", "b_pool", "a_mbox_sub", "a_pool_sub"]),
            note(["flt"], "estimate; age at most {{V:max_age}}",
                 "<b>Every scan.</b> <code>estimate_ground()</code> gets the snapshot as a <code>GroundInput</code>. The "
                 "monitor compares the scan's stamp with the clock and counts skipped scans; a scan older than "
                 "{{V:max_age}} makes the subscriber report the input as stale.", ["sketch:filter"],
                 ["b_est", "b_mon", "a_sub_est", "a_sub_mon"]),
        ],
    }


TWO_APPS = {"blocks": blocks(), "seq": sequence()}

LEGEND = """<div class="legend-static">
  <span class="lg k-spec">written by people</span> <span class="lg k-tool">zidl</span>
  <span class="lg k-build">generated</span> <span class="lg k-app">application code</span>
  <span class="lg k-lib">zec_direct</span> <span class="lg k-pubmem">shared, written by the publisher</span>
  <span class="lg k-mail">shared, written by both</span>
  <span class="la a-flow">feeds, compiled into</span> <span class="la a-write">writes</span>
  <span class="la a-read">reads, checks</span> <span class="la a-call">calls</span>
</div>"""
