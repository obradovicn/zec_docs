"""Building blocks for the diagram models of the use cases (usecases.py and uc_*.py).

A block diagram is {w, h, groups, blocks, arrows}; coordinates are pixels of the SVG viewBox.
A sequence diagram is {parts, steps}. Every element has a title, a description `d` (HTML; may use
{{API:qualname}}) and `code`, a list of snippet references that gen.py resolves:

    mvp:name        a snippet of the use case's own program (its `snippets`)
    lib:name        a library snippet (usecases.LIB_SNIPPETS)
    api:qualname    the declaration of a documented symbol ("zd::" is zc::direct::)
    test:name       the body of a ZT_TEST

Block kinds: app (application code), lib (a library object in a thread), pubmem (shared, written by
the publisher), submem (shared, written by one subscriber), mail (written by both), kernel, private
(memory of one party only), build (build-time artefacts), state (a state of a state machine); in
idl.html also spec (a file written by people) and tool (a step of the tool).
Group kinds: process, thread, memory, kernel, build; in idl.html also spec.
Arrow kinds: call, write, read, signal, flow. An arrow without a drawn label (in a narrow gap)
names itself with `t`.
"""
import copy
import re


def lit(text):
    """A pattern that matches `text` literally; gen.py lets a space match any run of spaces."""
    return re.escape(text).replace("\\ ", " ")


def group(id, label, x, y, w, h, kind, d="", code=(), lb=False):
    """lb: the label at the bottom, where arrows leave the top."""
    g = {"id": id, "label": label, "x": x, "y": y, "w": w, "h": h, "kind": kind, "d": d, "code": list(code)}
    if lb:
        g["lb"] = True
    return g


def block(id, label, x, y, w, h, kind, d, code=(), sub=""):
    return {"id": id, "label": label, "sub": sub, "x": x, "y": y, "w": w, "h": h, "kind": kind,
            "d": d, "code": list(code)}


def arrow(id, frm, to, kind, label, d, code=(), **geometry):
    """geometry: fs/ts force the side (l, r, t, b) at the start/end, fp/tp the position along it
    (0..1), bend bows the curve (pixels; negative bows the other way)."""
    a = {"id": id, "from": frm, "to": to, "kind": kind, "label": label, "d": d, "code": list(code)}
    a.update(geometry)
    return a


def step(frm, to, t, d, code=(), hl=()):
    return {"from": frm, "to": to, "t": t, "d": d, "code": list(code), "hl": list(hl)}


def note(over, t, d, code=(), hl=()):
    return {"over": list(over), "t": t, "d": d, "code": list(code), "hl": list(hl)}


def part(id, label):
    return {"id": id, "label": label}


# ------------------------------------------------------------------ editing a model

def _find(model, id):
    for key in ("groups", "blocks", "arrows"):
        for item in model.get(key, []):
            if item["id"] == id:
                return item
    raise KeyError(id)


def patch(model, id, **fields):
    _find(model, id).update(fields)
    return model


def drop(model, *ids):
    """Removes elements, and the arrows that touch a removed block."""
    gone = set(ids)
    for key in ("groups", "blocks"):
        model[key] = [i for i in model.get(key, []) if i["id"] not in gone]
    model["arrows"] = [a for a in model.get("arrows", [])
                       if a["id"] not in gone and a["from"] not in gone and a["to"] not in gone]
    return model


def add(model, *items):
    for item in items:
        model["arrows" if "from" in item else "blocks"].append(item)
    return model


# ------------------------------------------------------------------ shared descriptions

D_POOL = ("<b>Pool</b>: <code>kPool</code> buffers of <code>kBufferSize</code> bytes. Only the publisher's "
          "application writes here, through loans; subscribers read samples in place. Between processes "
          "subscribers map it read-only.")
D_PBLOCK = ("<b>PublisherBlock</b>: the header (state, incarnation, integrity, type id, topic name) and, per "
            "slot, a <code>Channel</code>: the status word, the wake word, the loss counters and the descriptor "
            "table with its avail ring. Written by the publisher only.")
D_SBLOCK = ("<b>SubscriberBlock</b>: written by one subscriber incarnation only: the epoch it joins and leaves "
            "with, the delivery it asks for, whether it may sleep, and the <i>used ring</i> through which it gives "
            "buffers back. The publisher checks everything it reads here against its own records.")
D_MAILBOX = ("<b>Mailbox</b>: one 64-bit word per channel, the only object both sides write. With latest delivery "
             "the publisher offers its newest sample here and the subscriber takes the offer by exchanging the "
             "word with 0. Unused with queue delivery.")
D_PUB = ("<b>Publisher</b>: owns the pool and decides who gets which buffer. Its bookkeeping lives in its own "
         "memory, out of every subscriber's reach: the <code>BufferLedger</code> (free list, loans, holders of each "
         "buffer), the <code>Membership</code> (phase and epoch of each slot) and one <code>ChannelTx</code> per slot "
         "(ring, grant in use, sample numbers).")
D_SUB = ("<b>Subscriber</b>: one incarnation in one slot. Its <code>RxRing</code> checks every descriptor before "
         "use, its <code>Subscription</code> follows the channel's status word, and the samples it handed out are "
         "kept in a list, so that leaving waits until all are released.")

MEMORY_CODE = ["lib:layout.objects", "api:zd::Layout"]


def _arrows_data_path():
    return [
        arrow("a_call", "papp", "pub", "call", "loan() · publish()",
              "The application asks the publisher for a buffer, and hands it back as a sample.",
              ["api:zd::Publisher::loan", "api:zd::Publisher::publish"]),
        arrow("a_write", "papp", "pool", "write", "write in place",
              "The application writes the sample straight into the loaned buffer: the only copy is the one "
              "that produces the data.", ["lib:publisher.loan"]),
        arrow("a_post", "pub", "pblock", "write", "post descriptor",
              "<code>publish()</code> fills a descriptor <code>{offset, length, flags, tag}</code> in the channel's "
              "table and advances the avail ring with a release store. The tag is the number of samples this "
              "subscriber missed before; the buffer's id stays in the publisher's own memory.",
              ["lib:channel.deliver"]),
        arrow("a_reap", "sblock", "pub", "read", "take returns",
              "<code>collect()</code> and <code>loan()</code> read the subscriber's used ring and check each "
              "returned descriptor against what this channel holds. Garbage cuts off this channel only.",
              ["lib:channel.collect_returns", "lib:tx.reap"]),
        arrow("a_desc", "pblock", "sub", "read", "next descriptor",
              "<code>take()</code> reads the avail index (acquire), then the descriptor, and accepts it only if "
              "it names one whole buffer of the pool.", ["lib:subscriber.take_raw", "lib:rx.take"]),
        arrow("a_read", "pool", "sapp", "read", "read in place",
              "The application reads the sample where the publisher wrote it.", ["api:zd::Subscriber::Sample"]),
        arrow("a_ret", "sub", "sblock", "write", "give back",
              "Releasing a sample writes its descriptor to the used ring, in the subscriber's own block.",
              ["lib:subscriber.release", "lib:rx.give_back"]),
        arrow("a_take", "sapp", "sub", "call", "take()",
              "The application asks for the next sample; destroying the <code>Sample</code> gives it back.",
              ["api:zd::Subscriber::take"]),
    ]


def threads(pub_label="publisher thread", sub_label="subscriber thread", memory="topic objects (LocalDomain)"):
    """One process: a publisher thread, a subscriber thread and the topic's four objects between them."""
    return {
        "w": 940, "h": 390,
        "groups": [
            group("proc", "one process", 4, 4, 932, 382, "process",
                  "One process. The <code>LocalDomain</code> constructed the topic's objects in its own pages; "
                  "both threads use the same addresses.", ["api:zd::LocalDomain"]),
            group("tp", pub_label, 14, 30, 220, 346, "thread",
                  "The publisher and its loans belong to this one thread."),
            group("mem", memory, 360, 30, 220, 346, "memory",
                  "The four objects of one topic. Each is written by one party only, except the mailbox, and "
                  "none contains a pointer: descriptors carry offsets into the pool.", MEMORY_CODE),
            group("ts", sub_label, 706, 30, 220, 346, "thread",
                  "A subscriber and its samples belong to one thread."),
        ],
        "blocks": [
            block("papp", "application", 30, 60, 188, 60, "app",
                  "The application's publishing code: it borrows a buffer with <code>loan()</code>, writes the "
                  "sample into it and hands it over with <code>publish()</code>.", sub="loan · write · publish"),
            block("pub", "Publisher<Cfg>", 30, 200, 188, 160, "lib", D_PUB, ["api:zd::Publisher"],
                  sub="ledger · membership · channels"),
            block("pool", "Pool", 374, 58, 192, 64, "pubmem", D_POOL, ["api:zd::Layout::Pool"],
                  sub="kPool × kBufferSize bytes"),
            block("pblock", "PublisherBlock", 374, 140, 192, 64, "pubmem", D_PBLOCK, ["api:zd::Layout::Channel"],
                  sub="header · status · descriptors"),
            block("sblock", "SubscriberBlock", 374, 222, 192, 64, "submem", D_SBLOCK,
                  ["api:zd::Layout::SubscriberBlock"], sub="epochs · sleeping · used ring"),
            block("mailbox", "Mailbox", 374, 304, 192, 56, "mail", D_MAILBOX, ["api:zd::Layout::Mailbox"],
                  sub="one offer word"),
            block("sub", "Subscriber<Cfg>", 722, 200, 188, 160, "lib", D_SUB, ["api:zd::Subscriber"],
                  sub="ring · subscription · samples"),
            block("sapp", "application", 722, 60, 188, 60, "app",
                  "The application's reading code: <code>take()</code> returns a <code>Sample</code> that points "
                  "into the publisher's buffer; destroying it gives the buffer back.", sub="take · read · release"),
        ],
        "arrows": _arrows_data_path(),
    }


def processes():
    """Two processes; the objects are sealed memfds; the rendezvous runs over an abstract UNIX socket."""
    m = threads()
    m["h"] = 480
    m["groups"] = [
        group("pp", "publisher process", 4, 4, 250, 472, "process",
              "The process that publishes. Its <code>TopicServer</code> created the publisher's objects as sealed "
              "memfds and serves the topic's socket.", ["api:zp::TopicServer"]),
        group("mem", "sealed memfds", 344, 12, 252, 356, "memory",
              "Each object is a memfd whose size is sealed: nobody can shrink it under a reader. The publisher "
              "maps its block and pool read-write, and sends subscribers read-only descriptors of them. The objects "
              "are not sealed against writing yet: a process holding a descriptor could open the object anew, "
              "writable (see Limits).",
              ["lib:memfd.create_sealed", "lib:memfd.reopen_read_only"]),
        group("sp", "subscriber process", 686, 4, 250, 472, "process",
              "A process that subscribes. Its <code>TopicClient</code> connected to the topic's socket and mapped "
              "what the server sent.", ["api:zp::TopicClient"]),
    ]
    for b in m["blocks"]:
        if b["id"] in ("pool", "pblock", "sblock", "mailbox"):
            b["x"], b["y"] = 374, {"pool": 40, "pblock": 124, "sblock": 208, "mailbox": 292}[b["id"]]
        elif b["id"] in ("papp", "pub"):
            b["x"], b["w"] = 24, 210
            b["y"] = {"papp": 40, "pub": 190}[b["id"]]
            b["h"] = {"papp": 60, "pub": 150}[b["id"]]
        else:
            b["x"], b["w"] = 706, 210
            b["y"] = {"sapp": 40, "sub": 190}[b["id"]]
            b["h"] = {"sapp": 60, "sub": 150}[b["id"]]
    patch(m, "pool", d=D_POOL + " Mapped read-write by the publisher, read-only by every subscriber.")
    patch(m, "pblock", d=D_PBLOCK + " Mapped read-only by every subscriber.")
    patch(m, "sblock", d=D_SBLOCK + " Created by the subscriber process; the publisher maps it read-only.")
    patch(m, "mailbox", d=D_MAILBOX + " Created by the server for this one channel, mapped read-write by both.")
    add(m,
        block("server", "TopicServer<Cfg>", 24, 370, 210, 86, "lib",
              "The publisher side of the rendezvous: the sealed memfds, the listening socket, and per slot the "
              "client's socket and a pidfd of its process. The publisher asks it on every <code>loan()</code> and "
              "<code>collect()</code>; it does its work on the first call and then every "
              "<code>poll_every</code>-th.", ["api:zp::TopicServer", "lib:server.serve"],
              sub="memfds · socket · pidfds"),
        block("sock", "abstract UNIX socket", 374, 392, 192, 64, "kernel",
              "<code>SOCK_SEQPACKET</code>, named after the topic in the abstract namespace. Only file descriptors "
              "and two small messages cross it; never a sample.", ["lib:server.ctor"],
              sub="@zc + topic name"),
        block("client", "TopicClient<Cfg>", 706, 370, 210, 86, "lib",
              "The subscriber side of the rendezvous: creates the subscriber's own block as a sealed memfd, "
              "connects, sends <code>Hello</code>, and maps what <code>Welcome</code> brings.",
              ["api:zp::TopicClient", "lib:client.connect"], sub="own block · handshake"),
        arrow("a_serve", "pub", "server", "call", "serve()",
              "<code>loan()</code> and <code>collect()</code> ask the rendezvous; when it has work, the server "
              "accepts connections, answers handshakes and checks the pidfds of its clients.",
              ["lib:publisher.tend", "lib:server.pending"]),
        arrow("a_hello", "client", "sock", "signal", "Hello + own block",
              "The client sends <code>Hello</code> (magic, version, layout fingerprint, type id, wanted slot) and "
              "a read-only descriptor of its own block.", ["lib:client.connect"], fp=0.3, tp=0.3),
        arrow("a_accept", "sock", "server", "signal", "SO_PEERCRED · pidfd",
              "The server reads the client's credentials from the socket, applies its access rule, and takes a "
              "pidfd of the client process from the socket itself.", ["lib:server.welcome", "lib:unix.peer_pidfd"],
              fp=0.3, tp=0.3),
        arrow("a_welcome", "server", "sock", "signal", "Welcome + 3 fds",
              "<code>Welcome</code> carries the slot and the epoch, and three descriptors: the publisher's block and "
              "pool, read-only, and the channel's mailbox, read-write.", ["lib:server.welcome"], fp=0.75, tp=0.75),
        arrow("a_fds", "sock", "client", "signal", "map block · pool · mailbox",
              "The client maps the three objects (checking that they are sealed and large enough) and constructs "
              "the <code>Subscriber</code> with the slot and epoch of the <code>Welcome</code>.",
              ["lib:client.connect", "api:zp::Mapping::map"], fp=0.75, tp=0.75),
        arrow("a_open", "client", "sub", "call", "constructs",
              "The client owns the subscriber: <code>client.subscriber()</code>.", ["api:zp::TopicClient::subscriber"]),
        )
    return m


def copy_model(model):
    return copy.deepcopy(model)
