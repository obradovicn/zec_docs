"""The diagram of idl.html: what is configured when, for a lidar driver and a ground filter.

The block diagram reads top to bottom in time: three bands of files written by people (design,
development, platform and integration), the tool, what it generates, and the two processes at run
time. The sequence walks through it. {{V:name}} is a value zidl computed (idl/out/facts.json);
code references name snippets of gen.py (SNIPPETS). Shapes and kinds:
guide/diagrams.py.
"""
from diagrams import arrow, block, group, note, part, step

WHEN = "<b>When</b>: "


def blocks():
    return {
        "w": 1000, "h": 824,
        "groups": [
<<<<<<< Updated upstream
            group("g_design", "design · once per interface · interface owner, performance team", 4, 4, 992, 96, "spec",
                  WHEN + "once per interface, when it is designed or changed.<br>The interface owner states what the data "
                  "means; the performance team decides how it is laid out. Nothing here knows which processes will run, "
                  "at which integrity, or how many readers a topic will have."),
            group("g_dev", "development · per application, next to its code · each team", 4, 108, 992, 96, "spec",
                  WHEN + "while an application is developed.<br>The team that owns the code states, next to it, what "
                  "the code touches and how many samples it keeps: numbers only that team knows."),
            group("g_int", "integration · per vehicle variant · integrator", 4, 212, 992, 90, "spec",
                  WHEN + "per vehicle variant.<br>System integration states which processes run, at which integrity, "
                  "under which uid, and which instance each port uses."),
=======
            group("g_design", "design · once per model · interface owner, performance team", 4, 4, 992, 96, "spec",
                  WHEN + "once per model, when it is designed or changed.<br>The interface owner states what the data "
                  "means; the performance team writes a layout only where plain C is not good enough. Nothing here "
                  "knows which channels will carry the data, which processes will run, or at which integrity."),
            group("g_dev", "development · per application, next to its code · each team", 4, 108, 992, 96, "spec",
                  WHEN + "while an application is developed.<br>The team that owns the code states, next to it, which "
                  "channels the code publishes and subscribes to, and how it reads: numbers only that team knows."),
            group("g_int", "platform and integration · platform team, integrator", 4, 212, 992, 90, "spec",
                  WHEN + "per platform, and per vehicle variant.<br>The platform team states how channels can be "
                  "carried. System integration states which channels exist, each one model in one representation on "
                  "one transport, and which processes run, at which integrity and under which uid.", lb=True),
>>>>>>> Stashed changes
            group("g_tool", "every build · zidl", 4, 310, 992, 100, "build",
                  WHEN + "every build.<br>zidl, one Lua program, evaluates every file, checks them together and writes "
                  "the code and the reports; nobody edits its output. CMake runs it, through "
                  "<code>zc_idl_generate()</code>.", ["zidl:main", "zidl:cmake"], lb=True),
            group("g_out", "generated · compiled into each application", 4, 418, 992, 96, "build",
                  WHEN + "every build.<br>Two applications built apart agree on the layout, the slots and the sizes "
                  "because the same files and the same tool made their code."),
            group("g_pdrv", "lidar_driver · QM · uid {{V:publisher_uid}}", 4, 530, 320, 252, "process",
<<<<<<< Updated upstream
                  WHEN + "run time.<br>The publisher's process, developed to QM. Its port creates the topic's objects, "
                  "sized by the Config.", ["sketch:driver"], lb=True),
            group("g_mem", "{{V:topic}} · sealed memfds", 340, 530, 320, 214, "memory",
                  WHEN + "start-up.<br>The topic's shared objects, sized by the Config: a pool of {{V:pool}} buffers of "
                  "{{V:buffer}} B ({{V:pool_bytes}}), the publisher's block and the mailbox of slot {{V:slot}}. The "
                  "subscriber's own block, through which it gives buffers back, is not drawn.", lb=True),
=======
                  WHEN + "run time.<br>The publisher's process, developed to QM. Its <code>Io</code> creates the topic's "
                  "objects, sized by the Config. Its channel to the data logger is a placeholder.", ["program:driver"],
                  lb=True),
            group("g_mem", "{{V:topic}} · shared memory", 340, 530, 320, 214, "memory",
                  WHEN + "start-up.<br>The channel's shared objects: zec_direct's topic {{V:topic}}, memfds sealed "
                  "against resizing and sized by the Config: a pool of {{V:pool}} buffers of {{V:buffer}} B "
                  "({{V:pool_bytes}}), the publisher's block and the mailbox of slot {{V:slot}}. The subscriber's own "
                  "block, through which it gives buffers back, is not drawn.", lb=True),
>>>>>>> Stashed changes
            group("g_pflt", "ground_filter · ASIL B · uid {{V:reader_uid}}", 676, 530, 320, 252, "process",
                  WHEN + "run time.<br>The subscriber's process, developed to ASIL B.", ["program:filter"], lb=True),
        ],
        "blocks": [
            # design
            block("b_model", "idl/perception/model.lua", 380, 30, 240, 58, "spec",
                  WHEN + "design. <b>Who</b>: the interface owner.<br><b>Configures</b>: what a scan is: a time stamp, a "
                  "frame name of at most 32 ASCII characters, at most {{V:capacity}} points (each with a position in "
                  "metres within ±300 m to 1 mm, an intensity in 0..1 to 1e-4, a laser number 0..127 and a valid flag), "
                  "the share of each laser blocked by dirt, and an optional quality.<br><b>Determines</b>: the type id "
<<<<<<< Updated upstream
                  "{{V:type_id}}. No bytes, no field order, no layout.", ["lua:model.pointcloud", "lua:quantities"],
                  sub="what a scan is · interface owner"),
            block("b_iface", "idl/perception/lidar.lua", 730, 30, 240, 58, "spec",
                  WHEN + "design. <b>Who</b>: the interface owner.<br><b>Configures</b>: what a lidar offers, wherever it "
                  "is mounted: <code>points</code>, an event at {{V:rate}}, and <code>status</code>, a field.<br>"
                  "<b>Determines</b>: the topic names (<code>/&lt;instance&gt;/points</code>), the default delivery (an "
                  "event: queue; a field: latest), and the rate the monitors check.", ["lua:lidar"],
                  sub="what a lidar offers · interface owner"),
            # development
            block("b_dprof", "apps/lidar_driver/profiles.lua", 30, 134, 300, 58, "spec",
                  WHEN + "development. <b>Who</b>: the driver team.<br><b>Configures</b>: two stages that fill one loan. "
                  "<code>scan_writer</code> holds up to {{V:kWorking}} loans (the next scan is assembled while the last "
                  "one is checked) and writes stamp, frame and points; <code>health_writer</code> runs after it on the "
                  "same loan, reads the laser numbers and valid flags, and writes blocked and quality.<br>"
                  "<b>Determines</b>: <code>kWorking</code> = {{V:kWorking}}; the views <code>ScanWriter</code> and "
                  "<code>HealthWriter</code>; and the check that every field is written exactly once, so that nothing of "
                  "an earlier scan survives in a reused buffer.", ["lua:driver"],
                  sub="scan_writer · health_writer · driver team"),
            block("b_fprof", "apps/ground_filter/profiles.lua", 670, 134, 300, 58, "spec",
                  WHEN + "development. <b>Who</b>: the ground filter team.<br><b>Configures</b>: only the newest scan "
                  "(<code>latest</code>), one held at a time (<code>hold = {{V:hold}}</code>); sleep until a scan comes; "
                  "scans older than {{V:max_age}} are reported, not used; and the {{V:reads}} fields it reads: the stamp, "
                  "the heights (<code>position.z</code>) and the valid flags.<br><b>Determines</b>: its grant, "
                  "{{V:kGrant}} (hold + 1 with latest delivery); wake-ups; the age monitor; the view "
                  "<code>GroundInput</code>; and what a snapshot copies: {{V:snapshot}} B per scan.", ["lua:filter"],
                  sub="ground_input · filter team"),
            # integration
            block("b_deploy", "deploy/two_apps.lua", 355, 236, 290, 56, "spec",
                  WHEN + "integration. <b>Who</b>: the integrator.<br><b>Configures</b>: the instance "
                  "<code>lidar_front</code> of <code>Lidar</code>, laid out as <code>PointCloud.columns</code>; "
                  "<code>lidar_driver</code> at QM under uid {{V:publisher_uid}} with its two write ports; "
                  "<code>ground_filter</code> at ASIL B under uid {{V:reader_uid}} with its read port.<br>"
                  "<b>Determines</b>: the topic <code>{{V:topic}}</code>; <code>kSubscribers</code> = {{V:kSubscribers}}; "
                  "<code>kIntegrity</code> = {{V:kIntegrity}}; slot {{V:slot}} and the access rule for uid "
                  "{{V:reader_uid}}; and, because ASIL B is above QM, that the filter reads checked snapshots and never "
                  "the shared buffer.", ["lua:two_apps"], sub="processes · integrity · uids · ports"),
            # every build
            block("b_eval", "evaluate", 30, 334, 170, 56, "tool",
                  "Each file runs in its own Lua 5.4 sandbox: only the vocabulary (<code>record</code>, "
                  "<code>repr</code>, <code>access</code>, …) and pure helpers; an unknown name is an error; "
                  "<code>pairs()</code> runs in sorted order; a step limit ends a loop that never ends. Every node keeps "
                  "the file and line it came from.", ["ir:ground_input"], sub="a Lua sandbox per file"),
            block("b_ir", "IR", 228, 334, 160, 56, "build",
                  "The intermediate representation: canonical JSON with sorted keys, every node with its file and line. "
                  "The checker and the generators read only this, and reviewers read its diff: Lua is for writing, the "
                  "IR is the contract.", ["ir:point", "ir:repr.points"], sub="JSON · file:line on every node"),
            block("b_check", "check", 416, 334, 170, 56, "tool",
                  "Checks all files together and names the line to change: every encoding against the model; capacities "
                  "against maxima; every path a profile reads or writes; exactly one writer per field; one publisher per "
                  "topic; distinct uids; ports bound to instances of the right interface.", ["out:mistakes"],
                  sub="all files together"),
            block("b_gen", "generate", 614, 334, 160, 56, "tool",
                  "Writes what each application compiles: the topic's Config (<code>{{V:struct}}</code>), a view per "
                  "profile, the ports of each process, and the reports. Every number is derived: <code>kGrant</code> "
                  "{{V:kGrant}} from <code>hold = {{V:hold}}</code>; <code>kRing</code> {{V:kRing}}, the next power of "
                  "two; a pool of {{V:pool}} buffers, the isolation minimum.", ["gen:topic", "gen:view.ground"],
                  sub="Configs · views · ports"),
            block("b_reports", "reports", 802, 334, 170, 56, "build",
                  "What reviewers read instead of computing it: sizing (Configs, pools, snapshot costs), layout (offsets "
                  "and cache lines), cost (cache lines per reader and layout) and data flow (who writes and who reads "
                  "each field).", ["out:sizing_two_apps", "out:cost"], sub="sizing · layout · cost · flow"),
            # generated
            block("b_dview", "ScanWriter · HealthWriter", 20, 444, 180, 58, "build",
                  "Writable views of exactly what each stage declared. The scan assembler cannot touch "
                  "<code>quality</code>; the health monitor cannot touch a position.", ["gen:view.writers"],
                  sub="lidar_driver's views"),
            block("b_dports", "lidar_driver ports", 210, 444, 180, 58, "build",
                  "The publisher's side of <code>{{V:topic}}</code>: a <code>TopicServer</code> that gives uid "
                  "{{V:reader_uid}} slot {{V:slot}} and refuses every other uid.", ["gen:topics"],
                  sub="server · slot table"),
            block("b_config", "{{V:struct}}", 410, 444, 180, 58, "build",
                  "The Config both applications compile: <code>kSubscribers</code> {{V:kSubscribers}}, "
                  "<code>kGrant</code> {{V:kGrant}}, <code>kRing</code> {{V:kRing}}, <code>kWorking</code> {{V:kWorking}}, "
                  "<code>kBufferSize</code> {{V:buffer}}, <code>kIntegrity</code> {{V:kIntegrity}}, and the layout id as "
                  "the type id. It is today's zec_direct Config: the library checks it at compile time, and a pool of "
                  "{{V:pool}} buffers is its isolation minimum.", ["gen:topic"], sub="the topic's Config"),
            block("b_fports", "ground_filter ports", 610, 444, 180, 58, "build",
                  "The subscriber's side of <code>{{V:topic}}</code>: a <code>TopicClient</code> with latest delivery, "
                  "wake-ups and <code>zero_copy_integrity</code> B, so it reads snapshots; and a monitor that reports "
                  "scans older than {{V:max_age}} and skipped ones.", ["sketch:filter"],
                  sub="client · latest · snapshots"),
=======
                  "{{V:type_id}}, and the limits that validation checks. No bytes: plain C is the default layout.",
                  ["lua:model.pointcloud", "lua:quantities"], sub="what a scan is · interface owner"),
            block("b_repr", "idl/perception/repr.lua", 30, 30, 240, 58, "spec",
                  WHEN + "design. <b>Who</b>: the performance team.<br><b>Configures</b>: <code>PointCloud.columns</code>: "
                  "one encoding per field, each checked against the model (a 16-bit intensity meets 1e-4; 8 bits would "
                  "not); the points as columns with room for {{V:capacity}}; stamp, points and quality in the first cache "
                  "line.<br><b>Determines</b>: <code>kBufferSize</code> = {{V:buffer}} B instead of {{V:plain_buffer}} B "
                  "in plain C, and the layout id {{V:layout_id}}, which both applications must share to read in place.",
                  ["lua:repr.columns", "out:layout"], sub="columns for the readers · performance team"),
            block("b_derived", "plain C · protobuf · SOME/IP", 730, 30, 240, 58, "build",
                  WHEN + "every build. <b>Who</b>: nobody; zidl makes them from every model.<br>Plain C: a struct with "
                  "the fields in name order, {{V:plain_buffer}} B for a PointCloud, its offsets confirmed by the compiler. "
                  "Protobuf and SOME/IP: named, and checked against the transports; their encoders are placeholders "
                  "for now. A channel names one of them, or a representation of its own.",
                  ["gen:model.pointcloud"], sub="every model has them · plain C made by zidl"),
            # development
            block("b_dio", "apps/lidar_driver/io.lua", 30, 134, 300, 58, "spec",
                  WHEN + "development. <b>Who</b>: the driver team.<br><b>Configures</b>: the app <code>lidar_driver</code> "
                  "and its publisher <code>{{V:writer}}</code>: each scan is written once, to <code>{{V:channel}}</code> "
                  "and to <code>{{V:log_channel}}</code>, at {{V:rate}}. It holds one loan at a time, so it states no "
                  "<code>working</code>.<br><b>Determines</b>: <code>kWorking</code> = {{V:kWorking}}; the view "
                  "<code>ScanWriter</code>; the logger's channel is a placeholder. That every field is written before "
                  "<code>publish()</code> is the driver's concern, as with any struct it fills.", ["lua:driver"],
                  sub="publisher scan_writer · two channels · driver team"),
            block("b_fio", "apps/ground_filter/io.lua", 670, 134, 300, 58, "spec",
                  WHEN + "development. <b>Who</b>: the ground filter team.<br><b>Configures</b>: the app "
                  "<code>ground_filter</code> and its subscriber <code>{{V:subscriber}}</code> on <code>{{V:channel}}</code>. "
                  "The defaults give the newest scan, one held at a time; it adds wake-ups, the {{V:reads}} fields it "
                  "reads (the stamp, the heights and the valid flags), and validation: no scan older than {{V:max_age}}, "
                  "no value outside the model's limits.<br><b>Determines</b>: its grant, {{V:kGrant}} (hold + 1); "
                  "wake-ups; the view <code>GroundInput</code>; the validation; and what a snapshot copies: "
                  "{{V:snapshot}} B per scan.", ["lua:filter"], sub="subscriber ground_input · filter team"),
            # platform and integration
            block("b_transp", "platform/transports.lua", 30, 226, 250, 56, "spec",
                  WHEN + "per platform. <b>Who</b>: the platform team.<br><b>Configures</b>: <code>shm</code>, zec_direct's "
                  "shared memory; <code>shm_sealed</code>, which also makes a published buffer read-only for its "
                  "publisher; <code>{{V:log_transport}}</code>, gRPC to the data logger; and <code>someip</code>.<br>"
                  "<b>Determines</b>: what each channel on it may carry: <code>{{V:log_transport}}</code> takes protobuf, "
                  "a placeholder for now; <code>kSealPublished</code> = "
                  "{{V:kSealPublished}} for <code>{{V:transport}}</code>.", ["lua:transports"],
                  sub="how it is carried · platform team"),
            block("b_deploy", "deploy/two_apps.lua", 355, 226, 290, 56, "spec",
                  WHEN + "integration. <b>Who</b>: the integrator.<br><b>Configures</b>: two channels: "
                  "<code>{{V:channel}}</code>, a PointCloud as columns on <code>{{V:transport}}</code>, with no room "
                  "stated, and <code>{{V:log_channel}}</code>, a PointCloud as protobuf on "
                  "<code>{{V:log_transport}}</code>; and two processes: <code>lidar_driver</code> at QM under uid "
                  "{{V:publisher_uid}}, <code>ground_filter</code> at ASIL B under uid {{V:reader_uid}}.<br>"
                  "<b>Determines</b>: <code>kSubscribers</code> = {{V:kSubscribers}}; <code>kIntegrity</code> = "
                  "{{V:kIntegrity}}; slot {{V:slot}} and the access rule for uid {{V:reader_uid}}; and, because ASIL B "
                  "is above QM and the filter states no <code>snapshot</code>, that the filter reads checked snapshots, "
                  "never the shared buffer.", ["lua:two_apps"], sub="channels · processes · integrity · uids"),
            # every build
            block("b_eval", "evaluate", 30, 334, 190, 56, "tool",
                  "Each file runs in a Lua 5.4 sandbox of its own: only the vocabulary (<code>model</code>, "
                  "<code>repr</code>, <code>publisher</code>, <code>channel</code>, …) and pure helpers; an unknown name "
                  "is an error; <code>pairs()</code> runs in sorted order; a step limit ends a loop that never ends. "
                  "Every declaration keeps the file and line it came from.", ["zidl:sandbox"],
                  sub="a Lua sandbox per file"),
            block("b_check", "check", 290, 334, 190, 56, "tool",
                  "Checks all files together and names the line to change: every encoding against the model; capacities "
                  "against maxima; every path a subscriber reads; every option name; each channel's representation "
                  "against its transport; one publisher per channel, and one channel in shared memory per publisher; "
                  "the room of every channel; a transport that seals for every subscriber in place above its publisher; "
                  "distinct uids; channel names that stay distinct.", ["out:mistakes"], sub="all files together"),
            block("b_gen", "generate", 550, 334, 190, 56, "tool",
                  "Writes what each application compiles: the Config of each channel in shared memory "
                  "(<code>{{V:struct}}</code>), each subscriber's setup, a view per publisher and subscriber, each "
                  "process's <code>Io</code>, the models in plain C, and the reports. Every number is derived: "
                  "<code>kGrant</code> {{V:kGrant}} from the default hold; <code>kRing</code> {{V:kRing}}, the next power "
                  "of two; a pool of {{V:pool}} buffers, the isolation minimum.",
                  ["gen:channel", "gen:reader", "gen:log"], sub="Configs · setups · views · Io"),
            block("b_reports", "reports", 802, 334, 170, 56, "build",
                  "What reviewers read instead of computing it: sizing (Configs, pools, snapshot costs, placeholders), "
                  "layout (offsets and cache lines), cost (cache lines per subscriber and layout) and data flow (who "
                  "reads each field, at which integrity and how).", ["out:sizing_two_apps", "out:cost"],
                  sub="sizing · layout · cost · flow"),
            # generated
            block("b_dview", "ScanWriter", 20, 444, 180, 58, "build",
                  "A writable view of every field of a scan: the only way the driver's code touches a loan. That every "
                  "field is written is the driver's concern: <code>loan()</code> does not clear a buffer.",
                  ["gen:view.writers"], sub="lidar_driver's view"),
            block("b_dgen", "lidar_driver::Io", 210, 444, 180, 58, "build",
                  "The publisher's side: a <code>zc::idl::Writer</code> for <code>{{V:topic}}</code>, whose "
                  "<code>TopicServer</code> admits uid {{V:reader_uid}} and refuses every other uid. The channel to the "
                  "logger (<code>{{V:log_struct}}</code>) is a placeholder; <code>status_writer</code>, which two_apps "
                  "does not connect, is a member that does nothing.", ["gen:io.driver", "gen:log"],
                  sub="Writer · slot table · placeholders"),
            block("b_config", "{{V:struct}}", 410, 444, 180, 58, "build",
                  "The Config both applications compile: <code>kSubscribers</code> {{V:kSubscribers}}, "
                  "<code>kGrant</code> {{V:kGrant}}, <code>kRing</code> {{V:kRing}}, <code>kWorking</code> {{V:kWorking}}, "
                  "<code>kBufferSize</code> {{V:buffer}}, <code>kSealPublished</code> {{V:kSealPublished}}, "
                  "<code>kIntegrity</code> {{V:kIntegrity}}, and the layout id as the type id. It is zec_direct's Config: "
                  "the library checks it at compile time, and a pool of {{V:pool}} buffers is its isolation minimum.",
                  ["gen:channel"], sub="the channel's Config"),
            block("b_fgen", "ground_filter::Io", 610, 444, 180, 58, "build",
                  "The subscriber's side of <code>{{V:channel}}</code>: a <code>zc::idl::Reader</code> set up from "
                  "<code>{{V:reader_setup}}</code>: slot {{V:slot}}, latest delivery, wake-ups, and a {{V:take}} of "
                  "{{V:columns_read}} columns, because B is above QM and the filter states none; and the checks: an age "
                  "of at most {{V:max_age}}, and the model's limits.", ["gen:reader", "gen:io.filter"],
                  sub="Reader · partial snapshots · checks"),
>>>>>>> Stashed changes
            block("b_fview", "GroundInput", 800, 444, 180, 58, "build",
                  "A read-only view of the stamp, the heights and the valid flags. <code>estimate_ground()</code> takes "
                  "it as its parameter: code that touches another field does not compile, and a new layout does not "
                  "change the algorithm.", ["gen:view.ground"], sub="ground_filter's view"),
            # run time: lidar_driver
            block("b_scan", "scan assembler", 20, 556, 288, 52, "app",
                  "Writes stamp, frame and points into the loaned buffer through <code>ScanWriter</code>: the only "
                  "copy is the one that produces the data.", ["program:driver"], sub="ScanWriter: stamp, frame, points"),
            block("b_health", "health monitor", 20, 618, 288, 48, "app",
<<<<<<< Updated upstream
                  "Reads the laser numbers and valid flags of the same loan, and writes blocked and quality through "
                  "<code>HealthWriter</code>.", ["gen:view.writers"], sub="HealthWriter: blocked, quality"),
            block("b_pub", "Publisher · TopicServer", 20, 676, 288, 80, "lib",
                  "zec_direct's publisher and the generated server: it lends one of the {{V:pool}} buffers, publishes "
                  "the scan as the newest offer of slot {{V:slot}}, and at start-up admits uid {{V:reader_uid}} to its "
                  "slot.", ["gen:topics"], sub="loan · publish · admit by uid"),
=======
                  "Reads the laser numbers and valid flags of the same loan, and writes blocked and quality through the "
                  "same <code>ScanWriter</code>.", ["program:driver"], sub="ScanWriter: blocked, quality"),
            block("b_pub", "Writer: Publisher · TopicServer", 20, 676, 288, 80, "lib",
                  "zec_direct's publisher and server, in the generated Writer: it lends one of the {{V:pool}} buffers, "
                  "publishes the scan as the newest offer of slot {{V:slot}}, and at start-up admits uid "
                  "{{V:reader_uid}}. Nothing is encoded for the logger yet.", ["gen:channels", "gen:io.driver"],
                  sub="loan · publish · admit by uid"),
>>>>>>> Stashed changes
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
            block("b_logger", "data logger", 356, 758, 288, 54, "app",
                  "Outside the deployment, on another ECU at <code>{{V:log_to}}</code>: it would receive "
                  "<code>{{V:log_channel}}</code> over gRPC. The channel is a placeholder: zidl checks it and generates "
                  "no encoder yet.", ["gen:log"], sub="another ECU · gRPC · a placeholder"),
            # run time: ground_filter
            block("b_sub", "Reader: Subscriber · TopicClient", 692, 556, 288, 110, "lib",
                  "zec_direct's subscriber and client, in the generated Reader: joins slot {{V:slot}}, takes the newest "
                  "offer and, because the publisher is QM, copies the header and the two columns it reads "
                  "({{V:snapshot}} B) into private memory before anyone reads it.", ["gen:reader", "gen:view.ground"],
                  sub="latest · wake-ups · partial snapshots"),
            block("b_est", "estimate_ground", 692, 690, 140, 66, "app",
<<<<<<< Updated upstream
                  "<code>estimate_ground(const GroundInput &amp;)</code>: the algorithm knows its profile and nothing "
                  "else.", ["sketch:filter"], sub="takes a GroundInput"),
            block("b_mon", "age monitor", 840, 690, 140, 66, "app",
                  "Generated from <code>max_age</code> and the interface's rate: a scan older than {{V:max_age}}, or "
                  "skipped scans, are reported to the application.", ["sketch:filter"], sub="≤ {{V:max_age}} · gaps"),
=======
                  "<code>estimate_ground(const GroundInput &amp;)</code>: the algorithm knows its subscriber's view and "
                  "nothing else, and gets only scans that passed the validation.", ["program:estimate"],
                  sub="takes a GroundInput"),
            block("b_mon", "validation", 840, 690, 140, 66, "app",
                  "Generated from <code>validation</code> and the model: a scan older than {{V:max_age}}, or with a value "
                  "outside the model's limits, is counted and not given to the code.", ["gen:reader"],
                  sub="≤ {{V:max_age}} · limits"),
>>>>>>> Stashed changes
        ],
        "arrows": [
            arrow("a_repr_model", "b_repr", "b_model", "read", "checked against",
                  "Every encoding is checked against the model's limits and every capacity against its maximum. An "
<<<<<<< Updated upstream
                  "8-bit intensity would stop the build, naming both lines: <code>repr.lua:17</code> and "
                  "<code>model.lua:10</code>.", ["out:mistakes"]),
            arrow("a_iface_model", "b_iface", "b_model", "read", "carries",
                  "The interface carries the model's record: whoever uses <code>Lidar.points</code> gets a "
                  "<code>PointCloud</code>.", ["lua:lidar"]),
            arrow("a_ports_d", "b_deploy", "b_dprof", "flow", "ports",
                  "A port binds a profile to a process and an instance: <code>scan_writer</code> and "
                  "<code>health_writer</code> run in <code>lidar_driver</code>, on <code>lidar_front</code>.",
                  ["lua:two_apps"]),
            arrow("a_ports_f", "b_deploy", "b_fprof", "flow", "ports",
                  "<code>ground_input</code> runs in <code>ground_filter</code>, on <code>lidar_front</code>.",
                  ["lua:two_apps"]),
            arrow("a_files", "g_int", "b_eval", "flow", "every file",
                  "zidl reads every spec file of the three bands above, not only the ones a deployment names: a "
                  "mistake in any of them stops the build."),
            arrow("a_eval_ir", "b_eval", "b_ir", "flow", "", "The evaluator writes the IR.", t="writes the IR"),
            arrow("a_ir_check", "b_ir", "b_check", "flow", "", "The checker reads only the IR.", t="checks the IR"),
=======
                  "8-bit intensity would stop the build, naming both lines: <code>repr.lua:15</code> and "
                  "<code>model.lua:11</code>.", ["out:mistakes"]),
            arrow("a_derived_model", "b_derived", "b_model", "read", "made from",
                  "Every model has plain C, protobuf and SOME/IP, so nobody writes them: zidl generates the plain C struct, "
                  "with the model's limits as comments; the other two are placeholders.", ["gen:model.pointcloud"]),
            arrow("a_dio_deploy", "b_dio", "b_deploy", "read", "publishes to",
                  "The publisher names its channels, <code>{{V:channel}}</code> and <code>{{V:log_channel}}</code>; the "
                  "deployment declares them.", ["lua:driver", "lua:two_apps"]),
            arrow("a_fio_deploy", "b_fio", "b_deploy", "read", "subscribes to",
                  "The subscriber names its channel, <code>{{V:channel}}</code>; the deployment declares it. A name that "
                  "no deployment declares is an error.", ["lua:filter", "lua:two_apps"]),
            arrow("a_carries", "b_deploy", "b_model", "read", "PointCloud as columns",
                  "The channel <code>{{V:channel}}</code> carries the model PointCloud, laid out as <code>columns</code>; "
                  "without <code>repr</code> it would be plain C. The channel to the logger carries the same model as "
                  "protobuf.", ["lua:two_apps"]),
            arrow("a_uses", "b_deploy", "b_transp", "read", "uses",
                  "Each channel names its transport: <code>{{V:transport}}</code> and <code>{{V:log_transport}}</code>. "
                  "The transport decides what the channel may carry.", ["lua:two_apps", "lua:transports"]),
            arrow("a_files", "g_int", "b_eval", "flow", "every file",
                  "zidl reads every spec file under the root, not only those a deployment uses: a mistake in any of "
                  "them stops the build."),
            arrow("a_eval_check", "b_eval", "b_check", "flow", "",
                  "The checker works on what the evaluator collected, in memory: no file in between.",
                  t="in memory"),
>>>>>>> Stashed changes
            arrow("a_check_gen", "b_check", "b_gen", "flow", "",
                  "Nothing is generated while the checker has findings.", t="only without findings"),
            arrow("a_gen_reports", "b_gen", "b_reports", "flow", "", "The reports come from the same derivation as "
                  "the code.", t="reports"),
            arrow("a_gen_out", "b_gen", "g_out", "flow", "", "The generator writes the headers each application "
                  "compiles.", t="writes the headers"),
            arrow("a_dview", "b_dview", "g_pdrv", "flow", "", "The writer views are compiled into "
                  "<code>lidar_driver</code>.", t="compiled into lidar_driver"),
<<<<<<< Updated upstream
            arrow("a_dports", "b_dports", "g_pdrv", "flow", "", "The ports and the Config are compiled into "
                  "<code>lidar_driver</code>.", t="compiled into lidar_driver"),
            arrow("a_config", "b_config", "g_mem", "flow", "", "The Config sizes every shared object; both "
                  "applications compile the same one.", t="sizes the shared objects"),
            arrow("a_fports", "b_fports", "g_pflt", "flow", "", "The port, the monitor and the Config are compiled "
                  "into <code>ground_filter</code>.", t="compiled into ground_filter"),
=======
            arrow("a_dgen", "b_dgen", "g_pdrv", "flow", "", "The <code>Io</code> and the Config are compiled into "
                  "<code>lidar_driver</code>.", t="compiled into lidar_driver"),
            arrow("a_config", "b_config", "g_mem", "flow", "", "The Config sizes every shared object; both "
                  "applications compile the same one.", t="sizes the shared objects"),
            arrow("a_fgen", "b_fgen", "g_pflt", "flow", "", "The <code>Io</code>, the setup with its checks and the "
                  "Config are compiled into <code>ground_filter</code>.", t="compiled into ground_filter"),
>>>>>>> Stashed changes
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
            arrow("a_pub_logger", "b_pub", "b_logger", "flow", "protobuf: a placeholder",
                  "The same scan, as protobuf over gRPC to <code>{{V:log_to}}</code>, encoded in the driver's process: "
                  "a placeholder today.", ["gen:log"],
                  fs="b", fp=0.7, ts="l", tp=0.5),
            arrow("a_pool_sub", "b_pool", "b_sub", "read", "copies",
                  "The snapshot: the {{V:header}}-byte header, the heights ({{V:z_column}} B) and the valid flags "
                  "({{V:valid_column}} B): {{V:snapshot}} B, {{V:snapshot_share}} of the buffer, {{V:snapshot_rate}} "
                  "at {{V:rate}}.", ["gen:view.ground"], tp=0.24),
            arrow("a_pblock_sub", "b_pblock", "b_sub", "read", "checks",
                  "At join: the layout's fingerprint and the publisher's integrity.", tp=0.62),
            arrow("a_mbox_sub", "b_mbox", "b_sub", "read", "takes",
                  "Exchanges the word with 0: the offer is the filter's.", fp=0.5, tp=0.95),
<<<<<<< Updated upstream
            arrow("a_sub_est", "b_sub", "b_est", "call", "GroundInput",
                  "The validated snapshot, through the profile's view.", ["gen:view.ground"]),
=======
>>>>>>> Stashed changes
            arrow("a_sub_mon", "b_sub", "b_mon", "call", "every take",
                  "The stamp and every value read, against {{V:max_age}} and the model's limits.", ["gen:reader"]),
            arrow("a_sub_est", "b_sub", "b_est", "call", "GroundInput",
                  "A validated snapshot, through the subscriber's view.", ["gen:view.ground"]),
        ],
    }


def sequence():
    return {
        "parts": [part("owner", "interface owner"), part("perf", "performance team"), part("dteam", "driver team"),
                  part("fteam", "filter team"), part("integ", "integrator"), part("zidl", "zidl"),
                  part("drv", "lidar_driver"), part("flt", "ground_filter")],
        "steps": [
            note(["owner"], "model: what a scan is",
<<<<<<< Updated upstream
                 "<b>Design</b>, once per interface, by the interface owner. The model states what each field means and "
                 "its limits: at most {{V:capacity}} points; positions in metres within ±300 m to 1 mm; intensity in "
                 "0..1 to 1e-4. It gives the type id {{V:type_id}}. No bytes and no layout yet.",
                 ["lua:model.pointcloud", "lua:quantities"], ["b_model"]),
=======
                 "<b>Design</b>, once per model, by the interface owner. The model states what each field means and its "
                 "limits: at most {{V:capacity}} points; positions in metres within ±300 m to 1 mm; intensity in 0..1 to "
                 "1e-4. It gives the type id {{V:type_id}}, and with it, three representations nobody writes: plain C "
                 "({{V:plain_buffer}} B), which zidl generates, and protobuf and SOME/IP, placeholders for now.",
                 ["lua:model.pointcloud", "lua:quantities"], ["b_model", "b_derived", "a_derived_model"]),
>>>>>>> Stashed changes
            note(["perf"], "representation: the points as columns",
                 "<b>Design</b>, by the performance team, because plain C does not suit a point cloud: one encoding per "
                 "field, and the layout. The checker proves that each encoding meets the model: <code>unorm16</code> "
                 "steps by 1.5e-5, within the 1e-4 asked for. Result: {{V:buffer}} B per buffer instead of "
                 "{{V:plain_buffer}} B, a {{V:header}}-byte header, and the layout id {{V:layout_id}}.",
                 ["lua:repr.columns", "out:layout"], ["b_repr", "a_repr_model"]),
<<<<<<< Updated upstream
            note(["owner"], "interface Lidar: points at {{V:rate}}",
                 "<b>Design</b>, by the interface owner. <code>points</code> is an event at {{V:rate}}: a queue unless a "
                 "reader asks for the newest sample only; the rate is what the monitors check. Every lidar instance "
                 "offers it.", ["lua:lidar"], ["b_iface", "a_iface_model"]),
            note(["dteam"], "two write stages, working {{V:kWorking}}",
                 "<b>Development</b>, by the driver team, next to the driver's code. <code>scan_writer</code> holds up to "
                 "{{V:kWorking}} loans: <code>kWorking</code> = {{V:kWorking}}. <code>health_writer</code> fills blocked "
                 "and quality in the same loan. Together they write every field exactly once.",
                 ["lua:driver"], ["b_dprof"]),
            note(["fteam"], "latest, hold {{V:hold}}, {{V:reads}} fields",
                 "<b>Development</b>, by the filter team. Latest delivery with one scan held gives the grant: hold + 1 = "
                 "{{V:kGrant}}. <code>wake = \"on_data\"</code> turns on wake-ups, <code>max_age</code> becomes the age "
                 "monitor, and the read set becomes the view <code>GroundInput</code> and what a snapshot copies.",
                 ["lua:filter"], ["b_fprof"]),
            note(["integ"], "two processes: QM and ASIL B",
                 "<b>Integration</b>, per vehicle variant, by system integration. The instance <code>lidar_front</code> "
                 "makes the topic <code>{{V:topic}}</code>. The driver's QM becomes <code>kIntegrity</code>; the filter's "
                 "ASIL B is above it, so the filter will read snapshots. Uids decide slots and access: uid "
                 "{{V:reader_uid}} gets slot {{V:slot}}. One reader: <code>kSubscribers</code> = {{V:kSubscribers}}.",
                 ["lua:two_apps"], ["b_deploy", "a_ports_d", "a_ports_f"]),
            note(["zidl"], "evaluate every file into the IR",
                 "<b>Every build.</b> zidl runs each file in its own sandbox and writes the IR: canonical JSON in which "
                 "every node carries its file and line. Reviewers read the IR's diff, not the Lua.",
                 ["ir:ground_input", "ir:two_apps"], ["b_eval", "b_ir", "a_files", "a_eval_ir"]),
            note(["zidl"], "check all files together",
                 "<b>Every build.</b> Encodings against the model, capacities against maxima, every path of every "
                 "profile, one writer per field, one publisher per topic, uids and ports. Each finding names the line to "
                 "change; the example has none. Mistakes like these would stop the build:",
                 ["out:mistakes"], ["b_check", "a_ir_check"]),
            note(["zidl"], "derive: grant {{V:kGrant}}, ring {{V:kRing}}, pool {{V:pool}}",
                 "<b>Every build.</b> Nobody writes a Config. <code>kGrant</code> {{V:kGrant}} is hold + 1; "
                 "<code>kRing</code> {{V:kRing}} the next power of two; <code>kWorking</code> {{V:kWorking}} comes from "
                 "the driver; the pool of {{V:pool}} buffers ({{V:pool_bytes}}) is the isolation minimum, "
                 "<code>kSubscribers × kGrant + kWorking</code>. The sizing report shows it for review.",
                 ["out:sizing_two_apps", "gen:topic"], ["b_gen", "a_check_gen", "b_config", "b_reports", "a_gen_reports"]),
            step("zidl", "drv", "Config, ScanWriter, HealthWriter, ports",
                 "<b>Build.</b> <code>lidar_driver</code> compiles the Config, its two writer views and its port. "
                 "zec_direct's compile-time rules check the Config.",
                 ["gen:view.writers", "sketch:driver"],
                 ["a_gen_out", "b_dview", "b_dports", "b_config", "a_dview", "a_dports"]),
            step("zidl", "flt", "Config, GroundInput, port, monitor",
                 "<b>Build.</b> <code>ground_filter</code> compiles the same Config, the view <code>GroundInput</code>, "
                 "its port and the age monitor. Its algorithm depends on <code>GroundInput</code> only.",
                 ["gen:view.ground", "sketch:filter"],
                 ["a_gen_out", "b_fview", "b_fports", "b_config", "a_fview", "a_fports"]),
            note(["drv"], "start: objects sized by the Config",
                 "<b>Start-up.</b> The driver's port creates the topic's objects as sealed memfds: {{V:pool}} buffers of "
                 "{{V:buffer}} B ({{V:pool_bytes}}), and its block, whose header holds the integrity QM and the layout's "
                 "fingerprint.", ["gen:topic"], ["b_pub", "g_mem", "a_config", "b_pool", "b_pblock"]),
            step("flt", "drv", "connect as uid {{V:reader_uid}}",
                 "<b>Start-up.</b> The filter's port connects to the topic's socket and sends the layout's fingerprint "
                 "and the layout id. It asks for no slot.", [], ["b_sub", "b_pub"]),
            step("drv", "flt", "slot {{V:slot}}; a QM publisher: snapshots",
                 "<b>Start-up.</b> The server reads the peer's uid from the socket, finds {{V:reader_uid}} in the "
                 "generated slot table and admits it to slot {{V:slot}}; any other uid is refused. The client checks the "
                 "layout and reads the publisher's integrity: QM is below B, so zero copy is refused and it reads "
                 "snapshots.", ["gen:topics"], ["b_pub", "b_sub", "b_pblock", "a_pblock_sub"]),
            note(["drv"], "loan; scan_writer, then health_writer",
=======
            note(["dteam"], "publisher scan_writer: one write, two channels",
                 "<b>Development</b>, by the driver team, next to the driver's code. <code>scan_writer</code> writes each "
                 "scan once, at {{V:rate}}, to <code>{{V:channel}}</code> and to <code>{{V:log_channel}}</code>. It holds "
                 "one loan at a time, so it states no <code>working</code>: <code>kWorking</code> = {{V:kWorking}}.",
                 ["lua:driver"], ["b_dio"]),
            note(["fteam"], "subscriber: the defaults, and {{V:reads}} fields",
                 "<b>Development</b>, by the filter team. <code>ground_input</code> names its channel; the defaults give "
                 "the newest scan, one held at a time: grant = hold + 1 = {{V:kGrant}}. It adds <code>wake = true</code>, "
                 "its <code>read</code>, which becomes the view <code>GroundInput</code> and what a snapshot copies, and "
                 "<code>validation</code>: no scan older than {{V:max_age}}, no value outside the model's limits.",
                 ["lua:filter"], ["b_fio"]),
            note(["plat"], "transports: shm, shm_sealed, logger, someip",
                 "<b>Per platform</b>, by the platform team. <code>shm</code> carries channels in zec_direct's shared "
                 "memory; <code>shm_sealed</code> also makes a published buffer read-only for its publisher; "
                 "<code>{{V:log_transport}}</code> is gRPC to the data logger, for protobuf: a placeholder. A transport "
                 "knows no channel: room is stated on the channel.", ["lua:transports"], ["b_transp"]),
            note(["integ"], "two channels, two processes: QM and ASIL B",
                 "<b>Integration</b>, per vehicle variant. The integrator declares <code>{{V:channel}}</code>, a "
                 "PointCloud as columns on <code>{{V:transport}}</code>, and <code>{{V:log_channel}}</code>, as protobuf "
                 "on <code>{{V:log_transport}}</code>, and two processes. The driver's QM becomes "
                 "<code>kIntegrity</code>; the filter's ASIL B is above it and the filter states no "
                 "<code>snapshot</code>, so it will read snapshots. Uids decide slots and access: uid {{V:reader_uid}} "
                 "gets slot {{V:slot}}. One subscriber: <code>kSubscribers</code> = {{V:kSubscribers}}.",
                 ["lua:two_apps"], ["b_deploy", "a_dio_deploy", "a_fio_deploy", "a_carries", "a_uses"]),
            note(["zidl"], "evaluate every file",
                 "<b>Every build.</b> zidl runs each file in a sandbox of its own and keeps, for every declaration, the "
                 "file and line it came from. What the files declare stays in memory: there is no file in between.",
                 ["zidl:sandbox"], ["b_eval", "a_files"]),
            note(["zidl"], "check all files together",
                 "<b>Every build.</b> Encodings against the model, capacities against maxima, every path a subscriber "
                 "reads, every option name, each representation against its transport, one channel in shared memory per "
                 "publisher, the room of every channel, a seal for every subscriber in place above its publisher, uids "
                 "and names. Each finding names the line to change; the example has none. Mistakes like "
                 "these would stop the build:", ["out:mistakes"], ["b_check", "a_eval_check"]),
            note(["zidl"], "derive: grant {{V:kGrant}}, ring {{V:kRing}}, pool {{V:pool}}",
                 "<b>Every build.</b> Nobody writes a Config. <code>kGrant</code> {{V:kGrant}} is hold + 1; "
                 "<code>kRing</code> {{V:kRing}} the next power of two; <code>kWorking</code> {{V:kWorking}}, because the "
                 "driver states no <code>working</code>; the pool of {{V:pool}} buffers ({{V:pool_bytes}}) is the "
                 "isolation minimum, <code>kSubscribers × kGrant + kWorking</code>. The channel to the logger is listed as "
                 "a placeholder. The sizing report shows it all for review.",
                 ["out:sizing_two_apps", "gen:channel"], ["b_gen", "a_check_gen", "b_config", "b_reports", "a_gen_reports"]),
            step("zidl", "drv", "Config, ScanWriter, Io",
                 "<b>Build.</b> <code>lidar_driver</code> compiles the Config, its publisher's view and its "
                 "<code>Io</code>: a Writer with the slot table, and members for its placeholder and unconnected ends. "
                 "zec_direct's compile-time rules check the Config.", ["gen:view.writers", "gen:io.driver"],
                 ["a_gen_out", "b_dview", "b_dgen", "b_config", "a_dview", "a_dgen"]),
            step("zidl", "flt", "Config, setup, GroundInput, Io",
                 "<b>Build.</b> <code>ground_filter</code> compiles the same Config, its subscriber's setup "
                 "<code>{{V:reader_setup}}</code> with its checks, the view <code>GroundInput</code> and its "
                 "<code>Io</code>. Its algorithm depends on <code>GroundInput</code> only.",
                 ["gen:reader", "gen:view.ground", "program:filter"],
                 ["a_gen_out", "b_fview", "b_fgen", "b_config", "a_fview", "a_fgen"]),
            note(["drv"], "start: objects sized by the Config",
                 "<b>Start-up.</b> The driver's <code>Io</code> creates the topic's objects as memfds sealed against "
                 "resizing: {{V:pool}} buffers of {{V:buffer}} B ({{V:pool_bytes}}), and its block, whose header holds "
                 "the integrity QM and the layout's fingerprint.", ["gen:channel"],
                 ["b_pub", "g_mem", "a_config", "b_pool", "b_pblock"]),
            step("flt", "drv", "connect as uid {{V:reader_uid}}",
                 "<b>Start-up.</b> The filter's <code>Io</code> connects to the topic's socket and sends the layout's "
                 "fingerprint, the layout id, and the slot its setup names, {{V:slot}}.", ["gen:reader"],
                 ["b_sub", "b_pub"]),
            step("drv", "flt", "slot {{V:slot}}; partial snapshots",
                 "<b>Start-up.</b> The server reads the peer's uid from the socket and finds {{V:reader_uid}} in the "
                 "generated slot table: admitted, to the slot it asked for; any other uid is refused. The client checks "
                 "the layout. Its setup says partial snapshots, so its gate, <code>zero_copy_integrity</code>, is the "
                 "publisher's own level, {{V:zero_copy_integrity}}: the Reader copies through <code>take()</code>, and "
                 "the application never sees the shared buffer.", ["gen:channels", "gen:reader"],
                 ["b_pub", "b_sub", "b_pblock", "a_pblock_sub"]),
            note(["drv"], "loan; assemble, then check health",
>>>>>>> Stashed changes
                 "<b>Every scan</b>, at {{V:rate}}. The driver loans one of the {{V:pool}} buffers. The scan assembler "
                 "writes stamp, frame and points through <code>ScanWriter</code>; the health monitor reads the laser "
                 "numbers and valid flags and writes blocked and quality through <code>HealthWriter</code>.",
                 ["gen:view.writers"], ["b_scan", "b_health", "b_pool", "a_scan_pool", "a_health_pool"]),
            step("drv", "flt", "publish: the newest scan",
                 "<b>Every scan.</b> The descriptor goes into the publisher's block and the offer into the mailbox of "
                 "slot {{V:slot}}; an older offer the filter did not take is withdrawn. A sleeping filter is woken.",
                 [], ["b_pub", "b_mbox", "b_pblock", "a_pub_mbox", "a_pub_pblock"]),
            note(["drv"], "the logger's channel: a placeholder",
                 "<b>Every scan</b>, once encoders are generated: the <code>Io</code> would encode the scan it just "
                 "published, as protobuf over gRPC to <code>{{V:log_to}}</code>; the driver's code wrote it once. "
                 "Today zidl checks the channel and generates no encoder.",
                 ["gen:log", "program:driver"], ["b_pub", "b_logger", "a_pub_logger"]),
            note(["flt"], "snapshot of {{V:reads}} fields: {{V:snapshot}} B",
<<<<<<< Updated upstream
                 "<b>Every scan.</b> The filter takes the offer, copies the header and the two columns it declared into "
                 "private memory ({{V:snapshot}} B, {{V:snapshot_share}} of the buffer, {{V:snapshot_rate}}) and "
                 "validates the copy. Nothing the QM driver does afterwards can change what the filter reads. (Today "
                 "zec_direct copies the whole sample; copying only the declared fields is one of the changes the chain "
                 "needs.)", ["gen:view.ground"], ["b_sub", "b_mbox", "b_pool", "a_mbox_sub", "a_pool_sub"]),
            note(["flt"], "estimate; age at most {{V:max_age}}",
                 "<b>Every scan.</b> <code>estimate_ground()</code> gets the snapshot as a <code>GroundInput</code>. The "
                 "monitor compares the scan's stamp with the clock and counts skipped scans; a scan older than "
                 "{{V:max_age}} makes the port report the input as stale.", ["sketch:filter"],
                 ["b_est", "b_mon", "a_sub_est", "a_sub_mon"]),
=======
                 "<b>Every scan.</b> The filter takes the offer and copies the header and the two columns it reads into "
                 "private memory ({{V:snapshot}} B, {{V:snapshot_share}} of the buffer, {{V:snapshot_rate}}). Nothing "
                 "the QM driver does afterwards can change what the filter reads. The Reader copies the header first, "
                 "then per column as many elements as the copied header counts, at most the capacity.",
                 ["gen:view.ground"], ["b_sub", "b_mbox", "b_pool", "a_mbox_sub", "a_pool_sub"]),
            note(["flt"], "validate, then estimate",
                 "<b>Every scan.</b> The validation compares the scan's stamp with the clock and every value read with "
                 "the model's limits; a scan older than {{V:max_age}}, or with a value out of range, is counted and not "
                 "given to the code. <code>estimate_ground()</code> gets the rest as a <code>GroundInput</code>.",
                 ["gen:reader", "program:estimate"], ["b_mon", "b_est", "a_sub_mon", "a_sub_est"]),
>>>>>>> Stashed changes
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
