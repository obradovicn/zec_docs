#!/usr/bin/env python3
"""A stand-in for zidl's checker and generators: reads the IR that eval.lua writes, checks it, and
prints a report, a generated header or the values idl.html quotes. A prototype that computes what
the page shows, not the real tool: run.sh calls it."""
import argparse
import difflib
import json
import math
import re
import sys

LINE = 64
PAGE = 4096  # zec_direct's kPageSize: a sealed topic's buffers are whole pages
LEVELS = ["QM", "A", "B", "C", "D"]
NODE_KEYS = {"node", "name", "at"}  # what the front end adds to every declaration
CHANNEL_KEYS = {"event", "field", "repr", "rate"}
TRANSPORT_KEYS = {"kind", "seal"}
PUBLISHER_KEYS = {"channel", "working"}
SUBSCRIBER_KEYS = {"channel", "delivery", "hold", "backlog", "wake", "max_age", "read"}
TOPIC_KEYS = {"channel", "transport", "slots", "grant", "working", "history", "overcommit", "pool"}
PROCESS_KEYS = {"integrity", "uid", "connect"}
CONNECT_KEYS = {"to", "snapshot"}
RATE = re.compile(r"^[0-9]+(\.[0-9]+)?Hz$")
ENC = {  # name: (bytes, family, bits)
    "u8": (1, "uint", 8), "u16": (2, "uint", 16), "u32": (4, "uint", 32), "u64": (8, "uint", 64),
    "i8": (1, "int", 8), "i16": (2, "int", 16), "i32": (4, "int", 32), "i64": (8, "int", 64),
    "f32": (4, "float", 24), "f64": (8, "float", 53),
    "unorm8": (1, "unorm", 8), "unorm16": (2, "unorm", 16),
}
TOPIC = re.compile(r"^(/[a-z][a-z0-9_]{0,31}){2,8}$")


def up(x, a):
    return (x + a - 1) // a * a


def fnv1a64(text):
    h = 0xCBF29CE484222325
    for b in text.encode():
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def canonical(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"))


def g(n):
    return f"{n:,}".replace(",", " ")


def mb(n):
    return f"{n / 1e6:.1f} MB" if n >= 100_000 else f"{g(n)} B"


def hz(rate):
    return float(rate[:-2] if rate.endswith("Hz") else rate)


def num(value, default):
    """A whole number from a declaration, or the default when it is missing or wrong (check_specs reports it)."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 1 else default


def covers(path, leaf):
    return path == "*" or leaf == path or leaf.startswith(path + ".") or leaf.startswith(path + "[]")


class Spec:
    def __init__(self, ir):
        self.records, self.reprs = ir["records"], ir["reprs"]
        self.channels, self.transports = ir["channels"], ir["transports"]
        self.publishers, self.subscribers = ir["publishers"], ir["subscribers"]
        self.deployments = ir["deployments"]
        self.errors = []

    def error(self, at, msg):
        self.errors.append(f"{at}: {msg}")

    @staticmethod
    def find(table, short):
        hits = [k for k in table if k == short or k.endswith("." + short)]
        return hits[0] if len(hits) == 1 else None

    @staticmethod
    def carries(channel):
        """("event" or "field", the record) of a channel, or (None, None) when it does not say."""
        kinds = [k for k in ("event", "field") if k in channel]
        data = channel[kinds[0]] if len(kinds) == 1 else None
        return (kinds[0], data["record"]) if isinstance(data, dict) and "record" in data else (None, None)

    # ------------------------------------------------------------------ model

    def paths(self, rec, prefix=""):
        out = []
        for name in sorted(self.records[rec]["fields"]):
            v = self.records[rec]["fields"][name]
            p = prefix + name
            if "record" in v:
                out += [(p, v, False)] + self.paths(v["record"], p + ".")
            elif v["kind"] == "list" and "record" in v["of"]:
                out += [(p, v, False)] + self.paths(v["of"]["record"], p + "[].")
            else:
                out.append((p, v, True))
        return out

    def leaves(self, rec):
        return {p: v for p, v, leaf in self.paths(rec) if leaf}

    def type_id(self, rec):
        def strip(v):
            if isinstance(v, dict):
                if set(v) == {"record"}:
                    return resolve(v["record"])
                return {k: strip(x) for k, x in v.items() if k not in ("at", "def", "node")}
            return [strip(x) for x in v] if isinstance(v, list) else v

        def resolve(r):
            return {"record": r, "fields": {k: strip(v) for k, v in self.records[r]["fields"].items()}}

        return fnv1a64(canonical(resolve(rec)))

    def check_paths(self, e, rec, which):
        paths = e.get(which)
        if paths is None or paths == "*":
            return
        valid = [p for p, _, _ in self.paths(rec)]
        for p in paths:
            if p not in valid:
                near = difflib.get_close_matches(p, valid, n=1)
                hint = f" (did you mean {near[0]}?)" if near else ""
                self.error(e["at"], f"{e['name']} {which}s \"{p}\": {rec} has no such field{hint}")

    # ------------------------------------------------------------------ representations

    @staticmethod
    def dig(fields, path):
        for part in path.split("."):
            fields = fields[part]
        return fields

    def encodings(self, rname):
        out = {}
        for name, v in self.reprs[rname].get("fields", {}).items():
            if v.get("node") == "layout" and v["layout"] in ("columns", "chunks", "packed"):
                def walk(d, prefix, layout=v):
                    for k, x in d.items():
                        if x.get("node") == "encoding":
                            out[prefix + k] = x
                        else:
                            walk(x, prefix + k + ".")
                walk(v["fields"], name + "[].")
            else:
                out[name] = v
        return out

    def check_encoding(self, path, kind, e):
        at, model_at = e.get("at", "?"), kind.get("at", "?")

        def want(ok, msg):
            if not ok:
                self.error(at, f"{path}: {msg} (model: {model_at})")

        k = kind["kind"]
        if k == "optional":
            fam = ENC.get(e.get("encoding"), (0, None, 0))[1]
            want("absent" in e, "optional, but the encoding does not say how absence is stored")
            want(e.get("absent") != "nan" or fam == "float", "only a floating-point encoding can store absence as NaN")
            kind = kind["of"]
            k, model_at = kind["kind"], kind.get("at", model_at)
        if e.get("node") == "layout":
            if e["layout"] == "sorted_columns" and k == "map":
                want(e.get("capacity", 0) >= kind["max"], f"capacity {e.get('capacity')} is below the model's maximum {kind['max']}")
                self.check_encoding(path + ".key", kind["key"], e["key"])
                self.check_encoding(path + ".value", kind["value"], e["value"])
            else:
                want(False, f"a {e['layout']} layout cannot hold a {k}")
            return
        name = e["encoding"]
        size, family, bits = ENC.get(name, (0, None, 0))
        if k == "integer":
            lo, hi = kind["range"]
            if family in ("uint", "int"):
                emin, emax = (0, 2**bits - 1) if family == "uint" else (-(2 ** (bits - 1)), 2 ** (bits - 1) - 1)
                want(emin <= lo and hi <= emax, f"{name} holds {emin}..{emax}; the model allows {lo}..{hi}")
            else:
                want(False, f"{name} cannot hold an integer")
        elif k == "real":
            lo, hi = kind["range"]
            prec = kind.get("precision")
            if family == "float":
                m = max(abs(lo), abs(hi))
                step = 2.0 ** (math.floor(math.log2(m)) - (bits - 1)) if m else 0.0
                want(prec is None or step <= prec, f"{name} has a step of {step:.2g} at {m:g}; the model requires a precision of {prec:g}")
            elif family == "unorm":
                step = 1 / (2**bits - 1)
                want(lo >= 0 and hi <= 1, f"{name} holds 0..1; the model allows {lo:g}..{hi:g}")
                want(prec is not None and step <= prec, f"{name} has a step of {step:.2g}; the model requires a precision of {prec:g}")
            else:
                want(False, f"{name} cannot hold a real without a scale")
        elif k == "bool":
            want(name in ("bit", "u8"), f"{name} cannot hold a bool")
        elif k == "time":
            want(name == "u64", f"{name} cannot hold a time stamp")
        elif k == "enum":
            top = max(kind["values"].values())
            want(family == "uint" and top <= 2**bits - 1, f"{name} cannot hold the code {top}")
        elif k == "text":
            want(name == "inline_text" and e.get("capacity", 0) >= kind["max"],
                 f"capacity {e.get('capacity')} is below the model's maximum {kind['max']}")
        else:
            want(False, f"{name} cannot hold a {k}")

    def check_repr(self, rname):
        r = self.reprs[rname]
        if "encoding" in r:  # a standard encoding of the whole record: nothing to place
            return
        rec = r["of"]["record"]
        model, enc = self.leaves(rec), self.encodings(rname)
        tops = {p: v for p, v, _ in self.paths(rec)}
        for p in sorted(set(enc) - set(model)):
            self.error(enc[p].get("at", r["at"]), f"{rname} encodes {p}, which {rec} does not have")
        for p in sorted(model):
            if p in enc:
                self.check_encoding(p, model[p], enc[p])
            else:
                self.error(r["at"], f"{rname}: {p} has no encoding")
        for name, v in r["fields"].items():
            k = tops.get(name)
            if v.get("node") == "layout" and v["layout"] != "sorted_columns" and k and v.get("capacity", 0) < k["max"]:
                self.error(v["at"], f"{name}: capacity {v.get('capacity')} is below the model's maximum {k['max']} ({k['at']})")
        if sorted(r.get("hot", []) + r.get("cold", [])) != sorted(r["fields"]):
            self.error(r["at"], f"{rname}: hot and cold together must name every field once")

    def layout(self, rname):
        """Columns representation: (header fields, header bytes, variable regions, buffer bytes)."""
        r = self.reprs[rname]
        header, regions, off = [], [], 0
        for group_no, group in enumerate((r["hot"], r["cold"])):
            if group_no:
                off = up(off, LINE)  # the cold group starts on a cache line of its own
            for name in group:
                v = r["fields"][name]
                if v.get("node") == "encoding":
                    size, align = (1 + v["capacity"], 1) if v["encoding"] == "inline_text" else (ENC[v["encoding"]][0],) * 2
                    detail = v["encoding"] + (f"({v['capacity']})" if "capacity" in v else "")
                elif v["layout"] == "columns":
                    size, align, detail = 4 * (1 + len(v["order"])), 4, f"count + {len(v['order'])} column offsets"
                else:
                    size, align, detail = 12, 4, "count + key and value offsets"
                off = up(off, align)
                header.append((name, off, size, detail, group_no == 0))
                off += size
        header_end = off = up(off, LINE)
        for name in r["hot"] + r["cold"]:
            v = r["fields"][name]
            if v.get("node") != "layout":
                continue
            parts = ([(f"{name}[].{c}", self.dig(v["fields"], c)["encoding"]) for c in v["order"]]
                     if v["layout"] == "columns" else [(f"{name}.{p}", v[p]["encoding"]) for p in ("key", "value")])
            for label, e in parts:
                size = -(-v["capacity"] // 8) if e == "bit" else v["capacity"] * ENC[e][0]
                off = up(off, LINE)
                regions.append((label, off, size, e))
                off += size
        return header, header_end, regions, up(off, LINE)

    def natural(self, rec):
        def choose(kind):
            k = kind["kind"]
            if k == "integer":
                lo, hi = kind["range"]
                for n in (("u8", "u16", "u32", "u64") if lo >= 0 else ("i8", "i16", "i32", "i64")):
                    bits = ENC[n][2]
                    lim = (0, 2**bits - 1) if lo >= 0 else (-(2 ** (bits - 1)), 2 ** (bits - 1) - 1)
                    if lim[0] <= lo and hi <= lim[1]:
                        return n
            if k == "real":
                m = max(abs(x) for x in kind["range"])
                return "f32" if 2.0 ** (math.floor(math.log2(m)) - 23) <= kind.get("precision", 0) else "f64"
            if k == "time":
                return "u64"
            if k in ("bool", "enum"):
                return "u8"
            raise ValueError(f"{kind.get('at')}: a {k} needs a representation")

        def struct(r):
            members = []
            for name, v in self.records[r]["fields"].items():
                if "record" in v:
                    size, align, sub = struct(v["record"])
                    members.append((name, size, align, sub))
                else:
                    e = choose(v)
                    members.append((name, ENC[e][0], ENC[e][0], e))
            members.sort(key=lambda m: (-m[2], m[0]))
            off, align, out = 0, 1, []
            for name, size, al, what in members:
                off = up(off, al)
                out.append((name, off, size, what))
                off += size
                align = max(align, al)
            return up(off, align), align, out

        return struct(rec)

    def layout_id(self, rname, rec):
        lay = self.layout(rname) if rname else self.natural(rec)
        return fnv1a64(f"{self.type_id(rec):016x}" + canonical(lay))

    def buffer_bytes(self, rname, rec):
        return self.layout(rname)[3] if rname else up(self.natural(rec)[0], LINE)

    def snapshot_bytes(self, rname, rec, reads):
        if not rname:
            return self.natural(rec)[0]  # a small record is copied whole
        _, header_end, regions, total = self.layout(rname)
        if reads == "*":
            return total
        size = header_end
        for label, _, s, _ in regions:
            base = label.rsplit(".", 1)[0] if label.endswith((".key", ".value")) else label
            if any(covers(p, label) or covers(p, base) for p in reads):
                size += up(s, LINE)
        return size

    def cost(self, rname, field, reads, n=1024):
        v = self.reprs[rname]["fields"][field]
        cols = [(c, self.dig(v["fields"], c)["encoding"]) for c in v["order"]]
        read = [c for c, _ in cols if any(covers(p, f"{field}[].{c}") for p in reads)]
        if not read:
            return None

        def nbytes(e, count):
            return count / 8 if e == "bit" else count * ENC[e][0]

        out = {}
        lines = sum(math.ceil(nbytes(e, n) / LINE) for c, e in cols if c in read)
        out["columns"] = (lines, sum(nbytes(e, n) for c, e in cols if c in read) / (lines * LINE))
        k, off, spans = 16, 0, {}
        for c, e in cols:
            spans[c] = (off, off + nbytes(e, k))
            off += nbytes(e, k)
        touched = set()
        for c in read:
            touched.update(range(int(spans[c][0] // LINE), math.ceil(spans[c][1] / LINE)))
        lines = n // k * len(touched)
        out["chunks of 16"] = (lines, n // k * sum(spans[c][1] - spans[c][0] for c in read) / (lines * LINE))
        off, offs, align = 0, {}, 1
        for c, e in cols:
            s = 1 if e == "bit" else ENC[e][0]  # in an array of structures a bool takes a byte
            off = up(off, s)
            offs[c] = (off, s)
            off += s
            align = max(align, s)
        elem, touched = up(off, align), set()
        for i in range(n):
            for c in read:
                a = i * elem + offs[c][0]
                touched.update(range(a // LINE, (a + offs[c][1] - 1) // LINE + 1))
        out["packed"] = (len(touched), n * sum(offs[c][1] for c in read) / (len(touched) * LINE))
        return out

    # ------------------------------------------------------------------ channels, transports, publishers, subscribers

    def unknown(self, at, what, keys, allowed):
        for k in sorted(set(keys) - allowed - NODE_KEYS):
            near = difflib.get_close_matches(k, sorted(allowed), n=1)
            self.error(at, f"{what} has no option '{k}'" + (f" (did you mean {near[0]}?)" if near else ""))

    def whole(self, at, what, value, least=1):
        """True when value is a whole number of at least `least`; else reports it."""
        if isinstance(value, int) and not isinstance(value, bool) and value >= least:
            return True
        self.error(at, f"{what} is a whole number of at least {least}, not {value!r}")
        return False

    def check_specs(self):
        """Every declaration on its own; topics() checks how a deployment puts them together."""
        for name, c in sorted(self.channels.items()):
            self.unknown(c["at"], f"channel {name}", c, CHANNEL_KEYS)
            _, rec = self.carries(c)
            if rec is None:
                self.error(c["at"], f"channel {name} carries one record: event = <record> or field = <record>")
                continue
            if "repr" in c:
                r = self.find(self.reprs, c["repr"])
                if r is None or self.reprs[r]["of"]["record"] != rec:
                    self.error(c["at"], f"channel {name}: {c['repr']} is not a representation of {rec}")
            if "rate" in c and not RATE.match(str(c["rate"])):
                self.error(c["at"], f'channel {name}: a rate is written like "10Hz", not {c["rate"]!r}')
        for name, tr in sorted(self.transports.items()):
            self.unknown(tr["at"], f"transport {name}", tr, TRANSPORT_KEYS)
            if tr.get("kind") != "zec_direct":
                self.error(tr["at"], f'transport {name}: kind = "zec_direct" is the only kind so far')
            if not isinstance(tr.get("seal", False), bool):
                self.error(tr["at"], f"transport {name}: seal is true or false")
        for role, table, keys in (("publisher", self.publishers, PUBLISHER_KEYS),
                                  ("subscriber", self.subscribers, SUBSCRIBER_KEYS)):
            for name, e in sorted(table.items()):
                self.unknown(e["at"], f"{role} {name}", e, keys)
                c = self.channels.get(e.get("channel"))
                if c is None:
                    near = difflib.get_close_matches(str(e.get("channel")), sorted(self.channels), n=1)
                    self.error(e["at"], f"{role} {name}: no channel is called {e.get('channel')!r}"
                               + (f" (did you mean {near[0]}?)" if near else ""))
                    continue
                for k in ("working", "hold", "backlog"):
                    if k in e:
                        self.whole(e["at"], f"{role} {name}: {k}", e[k])
                if role == "subscriber":
                    rec = self.carries(c)[1]
                    if rec:
                        self.check_paths(e, rec, "read")
                    if e.get("delivery", "latest") not in ("latest", "queue"):
                        self.error(e["at"], f'subscriber {name}: delivery is "latest" or "queue"')
                    if e.get("wake", "on_data") != "on_data":
                        self.error(e["at"], f'subscriber {name}: wake takes "on_data"')

    # ------------------------------------------------------------------ deployments

    def topics(self, dname):
        """The topics of a deployment, each with its publisher, its subscribers' slots and its Config."""
        d = self.deployments[dname]
        topics, uids = {}, {}
        for tname, tp in sorted(d["topics"].items()):
            self.unknown(tp["at"], f"topic {tname}", tp, TOPIC_KEYS)
            if not TOPIC.match(tname):
                self.error(tp["at"], f"{tname} is not a valid topic name")
            c, tr = self.channels.get(tp.get("channel")), self.transports.get(tp.get("transport"))
            if c is None or tr is None:
                missing = "channel" if c is None else "transport"
                self.error(tp["at"], f"topic {tname}: no {missing} is called {tp.get(missing)!r}")
                continue
            topics[tname] = {"name": tname, "spec": tp, "channel": c, "transport": tr, "writers": [], "readers": []}
        for pname in sorted(d["processes"]):
            p = d["processes"][pname]
            self.unknown(p["at"], f"process {pname}", p, PROCESS_KEYS)
            if p.get("integrity") not in LEVELS:
                self.error(p["at"], f"{pname}: integrity is one of {', '.join(LEVELS)}")
                continue
            if p.get("uid") in uids:
                self.error(p["at"], f"{pname} and {uids[p['uid']]} share uid {p['uid']}: an allow rule cannot tell them apart")
            uids[p.get("uid")] = pname
            for ename in sorted(p.get("connect", {})):
                self.connect(dname, topics, pname, p, ename, p["connect"][ename])
        for _, t in sorted(topics.items()):
            self.size(d, t)
        return topics

    def connect(self, dname, topics, pname, p, ename, binding):
        opts = {}
        if isinstance(binding, dict):  # { to = <topic or list>, snapshot = <bool> }
            self.unknown(p["at"], f"{pname}: the connection of {ename}", binding, CONNECT_KEYS)
            opts = {k: v for k, v in binding.items() if k == "snapshot"}
            binding = binding.get("to")
            if binding is None:
                self.error(p["at"], f"{pname}: the connection of {ename} names no topic: to = ...")
                return
        pub, sub = self.publishers.get(ename), self.subscribers.get(ename)
        e = pub or sub
        if e is None:
            self.error(p["at"], f"{pname} connects {ename}, but no publisher or subscriber has that name")
            return
        if "snapshot" in opts and (pub or not isinstance(opts["snapshot"], bool)):
            self.error(p["at"], f"{pname}: snapshot is true or false, on the connection of a subscriber")
            opts = {}
        role = "publisher" if pub else "subscriber"
        for tname in binding if isinstance(binding, list) else [binding]:
            t = topics.get(tname)
            if t is None:
                self.error(p["at"], f"{pname}: {ename} is connected to {tname}, which is not a topic of {dname}")
            elif e.get("channel") not in self.channels:
                pass  # check_specs() reported the unknown channel
            elif t["channel"]["name"] != e.get("channel"):
                self.error(p["at"], f"{pname}: {ename} is a {role} of {e.get('channel')}, and {tname} carries "
                           f"{t['channel']['name']}")
            else:
                t["writers" if pub else "readers"].append((pname, e, opts))

    def size(self, d, t):
        c, tr, tp, tname = t["channel"], t["transport"], t["spec"], t["name"]
        kind, rec = self.carries(c)
        if rec is None:
            return  # check_specs() reported the channel
        t["kind"], t["record"], t["rate"] = kind, rec, c.get("rate")
        t["repr"] = self.find(self.reprs, c["repr"]) if c.get("repr") else None
        if t["repr"] and self.reprs[t["repr"]]["of"]["record"] != rec:
            t["repr"] = None  # check_specs() reported it
        t["layout_bytes"] = self.buffer_bytes(t["repr"], rec)
        procs = sorted({p for p, _, _ in t["writers"]})
        if len(procs) != 1:
            self.error(tp["at"], f"{tname}: {len(procs)} processes publish it; a topic has one publisher")
            return
        if len(t["writers"]) != 1:
            names = " and ".join(e["name"] for _, e, _ in t["writers"])
            self.error(d["processes"][procs[0]]["at"], f"{tname}: {names} publish it; a process publishes a topic once")
            return
        t["publisher"], t["writer"] = procs[0], t["writers"][0][1]
        t["seal"] = tr.get("seal") is True
        t["bytes"] = up(t["layout_bytes"], PAGE) if t["seal"] else t["layout_bytes"]
        pub_level = d["processes"][t["publisher"]]["integrity"]
        default = "latest" if kind == "field" else "queue"
        slots = []
        for pname, e, opts in sorted(t["readers"], key=lambda r: (r[0], r[1]["name"])):
            s = self.slot(pname, d["processes"][pname], e, default, pub_level, t, opts)
            if s["below"] and not s["snapshot"] and not t["seal"]:
                self.error(d["processes"][pname]["at"], f"{pname} ({s['level']}) reads {tname} in place from "
                           f"{t['publisher']} ({pub_level}): the topic needs a transport that seals, such as shm_sealed")
            slots.append(s)
        t["slots"] = slots
        # Room. The publisher and the subscribers give what the topic needs; the topic may state more, so that
        # subscribers can join later without a change to the Config.
        widest = max(slots, key=lambda s: s["grant"], default=None)
        working = num(t["writer"].get("working"), 1)
        needs = {"slots": (len(slots), f"{len(slots)} subscriber{'' if len(slots) == 1 else 's'} connect to it"),
                 "grant": (widest["grant"] if widest else 1,
                           f"{widest['sub']} holds up to {widest['grant']}" if widest else "a grant is at least 1"),
                 "working": (working, f"{t['writer']['name']} holds up to {working} loans at once"),
                 "history": (1 if kind == "field" else 0, "a field keeps its current value for late subscribers")}
        t["needs"], room = {k: n for k, (n, _) in needs.items()}, {}
        for k, (need, why) in needs.items():
            room[k] = need
            if k in tp and self.whole(tp["at"], f"topic {tname}: {k}", tp[k], least=0 if k == "history" else 1):
                if tp[k] < need:
                    self.error(tp["at"], f"topic {tname}: {k} = {tp[k]} is too small: {why}")
                else:
                    room[k] = tp[k]
        if room["slots"] > 32:
            self.error(tp["at"], f"{tname} has {room['slots']} slots; a topic holds at most 32")
        t["kSubscribers"], t["kGrant"], t["working"], t["retained"] = room["slots"], room["grant"], room["working"], room["history"]
        t["free"] = room["slots"] - len(slots)
        t["kRing"] = 1 << (t["kGrant"] - 1).bit_length()
        # The isolation minimum, with one grant for all slots (zec_direct today) and with a grant per slot. A free slot
        # keeps the whole grant: any subscriber up to it may join.
        t["pool_one"] = t["kSubscribers"] * t["kGrant"] + t["working"] + t["retained"]
        t["pool_each"] = sum(s["grant"] for s in slots) + t["free"] * t["kGrant"] + t["working"] + t["retained"]
        t["overcommit"] = None
        if "pool" in tp and tp.get("overcommit") is not True:
            self.error(tp["at"], f"topic {tname}: the pool is derived ({t['pool_one']} buffers); state it only "
                       f"together with overcommit = true")
        elif tp.get("overcommit") is True and "pool" not in tp:
            self.error(tp["at"], f"topic {tname}: overcommit = true needs a pool size")
        elif "pool" in tp and self.whole(tp["at"], f"topic {tname}: pool", tp["pool"]):
            t["overcommit"] = t["pool_one"] = t["pool_each"] = tp["pool"]

    def slot(self, pname, proc, e, default, pub_level, t, opts):
        delivery = e.get("delivery", default)
        hold = num(e.get("hold"), 1)
        backlog = num(e.get("backlog"), 1) if delivery == "queue" else 0
        grant = hold + 1 if delivery == "latest" else hold + backlog
        reads = e.get("read", "*")  # optional: every field
        level = proc["integrity"]
        below = LEVELS.index(level) > LEVELS.index(pub_level)
        snapshot = opts.get("snapshot", below)  # stated on the connection, or derived from the two levels
        return {"process": pname, "uid": proc.get("uid"), "level": level, "sub": e["name"], "delivery": delivery,
                "hold": hold, "backlog": backlog, "grant": grant, "reads": reads, "below": below,
                "snapshot": snapshot, "stated": "snapshot" in opts, "wake": e.get("wake") == "on_data",
                # Subscriber::Options::zero_copy_integrity: take() is refused from a publisher below it
                "zero_copy": pub_level if below and not snapshot else level,
                "snapshot_bytes": self.snapshot_bytes(t["repr"], t["record"], reads) if snapshot else 0}


# ---------------------------------------------------------------------- reports

def sizing(spec, dname):
    topics = spec.topics(dname)
    d = spec.deployments[dname]
    sized = sorted((t for t in topics.values() if "slots" in t), key=lambda t: t["name"])
    total_one = sum(t["pool_one"] * t["bytes"] for t in sized)
    total_each = sum(t["pool_each"] * t["bytes"] for t in sized)
    print(f"deploy {dname}: {len(topics)} topics, {len(d['processes'])} processes; "
          f"pools {mb(total_each)} with a grant per slot ({mb(total_one)} with one grant for all slots)")
    for t in sized:
        repr_name = t["repr"].split(".", 1)[1] if t["repr"] else f"{t['record'].split('.')[-1]} (natural)"
        kind = "field: the current value is kept for late subscribers" if t["kind"] == "field" else "event"
        sealed = f" (sealed: {g(t['layout_bytes'])} B rounded up to pages)" if t["seal"] else ""
        print(f"\n{t['name']}  {t['channel']['name']}, {repr_name}, {g(t['bytes'])} B per buffer{sealed}; {kind}")
        pub_level = d["processes"][t["publisher"]]["integrity"]
        print(f"  publisher  {t['publisher']} ({pub_level}): {t['writer']['name']}; working {t['working']}; "
              f"transport {t['transport']['name']}")
        rate = t["rate"]
        hints = []
        for i, s in enumerate(t["slots"]):
            how = (f"{s['delivery']} hold {s['hold']}" + (f" backlog {s['backlog']}" if s["delivery"] == "queue" else ""))
            if s["snapshot"]:
                n = "the whole sample" if s["reads"] == "*" or not t["repr"] else (
                    f"{len(s['reads'])} field" + ("s" if len(s["reads"]) != 1 else ""))
                read = f"snapshot of {n}: {g(s['snapshot_bytes'])} B per take"
                if t["repr"]:
                    share = s["snapshot_bytes"] / t["bytes"]
                    read += f" ({share:.0%})" + (f", {mb(s['snapshot_bytes'] * hz(rate))}/s at {rate}" if rate else "")
                    if share > 0.5 and s["below"]:
                        hints.append(f"  hint       {s['process']} copies {share:.0%} of every sample: raise {t['publisher']} "
                                     f"to ASIL {s['level']}, let {s['sub']} read fewer fields, or read in place "
                                     f"(snapshot = false, on a transport that seals)")
            elif s["below"]:
                read = f"in place from {pub_level}: snapshot = false, sealed"
            else:
                read = "in place"
            print(f"  slot {i}  {s['process']:<15} {s['level']:<3} {how:<27} grant {s['grant']:<3} {read}")
        for i in range(len(t["slots"]), t["kSubscribers"]):
            print(f"  slot {i}  {'free':<15} {'':<3} {'':<27} grant {t['kGrant']:<3} "
                  f"for a later subscriber: in place up to {pub_level}, else snapshots")
        stated = [f"{k} = {t['spec'][k]} (needed: {t['needs'][k]})" for k in ("slots", "grant", "working", "history")
                  if k in t["spec"]]
        if stated:
            print(f"  room       stated on the topic: {', '.join(stated)}")
        print(f"  Config     kSubscribers {t['kSubscribers']}, kGrant {t['kGrant']}, kRing {t['kRing']}, kWorking {t['working']}, "
              f"kBufferSize {t['bytes']}, kIntegrity k{pub_level}" + (", kSealPublished true" if t["seal"] else ""))
        if t["overcommit"] is not None:
            print(f"  pool       {t['overcommit']} buffers, {mb(t['overcommit'] * t['bytes'])}: overcommitted, stated on the topic")
        else:
            print(f"  pool       {t['pool_one']} buffers, {mb(t['pool_one'] * t['bytes'])} with one grant for all slots; "
                  f"{t['pool_each']} buffers, {mb(t['pool_each'] * t['bytes'])} with a grant per slot")
        print("\n".join(hints)) if hints else None
    return topics


def flow_report(spec, dname, topic_name):
    t = next(t for t in spec.topics(dname).values() if t["name"] == topic_name)
    pub_level = spec.deployments[dname]["processes"][t["publisher"]]["integrity"]
    print(f"{topic_name} in {dname}: {t['publisher']} ({pub_level}) writes every field through {t['writer']['name']}; "
          f"who reads each field, at which integrity")
    for leaf in sorted(spec.leaves(t["record"])):
        r = [f"{s['sub']} ({s['level']}{', snapshots' if s['snapshot'] else ''})" for s in t["slots"]
             if any(covers(x, leaf) for x in ([s["reads"]] if s["reads"] == "*" else s["reads"]))]
        print(f"  {leaf:<22} {', '.join(r)}")
    hot = sorted({x.split("[")[0].split(".")[0] for s in t["slots"] if s["reads"] != "*" for x in s["reads"]})
    print(f"  read by the algorithms (not the recorder): {', '.join(hot)}; the representation's hot group: "
          f"{', '.join(spec.reprs[t['repr']]['hot'])}")


def layout_report(spec, rname):
    r = spec.reprs[rname]
    rec = r["of"]["record"]
    header, header_end, regions, total = spec.layout(rname)
    print(f"{rname}: {g(total)} B at most; type id {spec.type_id(rec):016x}, layout id {spec.layout_id(rname, rec):016x}")
    for name, off, size, detail, hot in header:
        print(f"  {off:>9} {size:>8}  {name:<22} {detail:<34} line {off // LINE}{' (hot)' if hot else ''}")
    for label, off, size, e in regions:
        print(f"  {off:>9} {size:>8}  {label:<22} {e} column")
    print(f"  header {header_end} B; padding {total - sum(s for _, _, s, _, _ in header) - sum(s for _, _, s, _ in regions)} B in all")


def cost_report(spec, rname, field):
    print(f"cache lines loaded per 1024 points of {rname.split('.', 1)[1]}.{field}, and the share of their bytes used")
    print(f"  {'subscriber':<15} {'reads':<44} {'columns (chosen)':>17} {'chunks of 16':>14} {'packed (AoS)':>14}")
    of = spec.reprs[rname]["of"]["record"]
    for name, e in sorted(spec.subscribers.items()):
        c = spec.channels.get(e.get("channel"))
        reads = e.get("read")
        if c is None or spec.carries(c)[1] != of or not isinstance(reads, list):
            continue  # another record, or every field
        cost = spec.cost(rname, field, reads)
        if cost is None:
            continue
        cols = ", ".join(x.replace(f"{field}[].", "") for x in reads if x.startswith(f"{field}[]."))
        cells = " ".join(f"{cost[k][0]:>8} ({cost[k][1]:>4.0%})" for k in ("columns", "chunks of 16", "packed"))
        print(f"  {name:<15} {cols:<44} {cells}")


def camel(name):
    return "".join(part.capitalize() for part in re.split(r"[^a-zA-Z0-9]+", name) if part)


def number(x):
    return f"{x:g}" if isinstance(x, float) else str(x)


def describe(kind):
    """What the model says about a value, for a comment in generated code."""
    parts = []
    if kind["kind"] == "optional":
        parts.append("optional")
        kind = kind["of"]
    k = kind["kind"]
    if k == "time":
        unit = kind["resolution"][1:] if kind["resolution"].startswith("1") else kind["resolution"]
        parts.append(f"time in {unit}, {kind['clock']} clock")
    if "unit" in kind:
        parts.append(kind["unit"])
    if "range" in kind:
        parts.append(f"{number(kind['range'][0])}..{number(kind['range'][1])}")
    if "precision" in kind:
        parts.append(f"precision {number(kind['precision'])}")
    if k == "text":
        parts.append(f"{kind.get('charset', 'utf8')}, at most {kind['max']}")
    if k == "map":
        parts = [f"{describe(kind['key'])} -> {describe(kind['value'])}, at most {kind['max']}"]
    return ", ".join(parts)


CXX = {"u8": "std::uint8_t", "u16": "std::uint16_t", "u32": "std::uint32_t", "u64": "std::uint64_t",
       "i8": "std::int8_t", "i16": "std::int16_t", "i32": "std::int32_t", "i64": "std::int64_t",
       "f32": "float", "f64": "double", "unorm8": "Unorm8", "unorm16": "Unorm16", "bit": "Bit"}


def cxx_struct(name, fields):
    """A struct of static constexpr members, aligned: fields are (type, name, value, comment)."""
    tw, nw = max(len(f[0]) for f in fields), max(len(f[1]) for f in fields)
    return [f"struct {name} {{"] + [f"  static constexpr {ty:<{tw}} {n:<{nw}} = {v};{c}" for ty, n, v, c in fields] + ["};"]


def config_header(spec, dname):
    topics = spec.topics(dname)
    d = spec.deployments[dname]
    out = [f"// Generated by the zidl prototype from deploy/{dname}.lua: do not edit.",
           "// The Config of each topic, in the contract zec_direct has today, who may join it, and how each",
           "// subscriber is set up.",
           "#pragma once", "", "#include <cstddef>", "#include <cstdint>", "#include <string_view>", "",
           '#include "zc/direct/config/config.hpp"', "", f"namespace {dname} {{", "",
           "// Which uid may join a topic, and in which slot: for TopicServer::Options::allow.",
           "struct SlotByUid {", "  unsigned uid;", "  unsigned slot;", "};"]
    for t in sorted((t for t in topics.values() if "slots" in t), key=lambda t: t["name"]):
        name = camel(t["name"])
        pub = d["processes"][t["publisher"]]
        repr_name = t["repr"].split(".", 1)[1] if t["repr"] else f"{t['record'].split('.')[-1]}, natural layout"
        out += ["", f"// {t['name']}: channel {t['channel']['name']}, {repr_name}, transport {t['transport']['name']}",
                f"//   publisher {t['publisher']} ({pub['integrity']}, uid {pub['uid']}): {t['writer']['name']}"]
        for i, s in enumerate(t["slots"]):
            how = f"{s['delivery']}, hold {s['hold']}" + (f", backlog {s['backlog']}" if s["delivery"] == "queue" else "")
            read = "; snapshots" if s["snapshot"] else f"; in place from {pub['integrity']}, sealed" if s["below"] else ""
            out.append(f"//   slot {i}    {s['process']} ({s['level']}, uid {s['uid']}): {how} -> grant {s['grant']}{read}")
        for i in range(len(t["slots"]), t["kSubscribers"]):
            out.append(f"//   slot {i}    free: for a subscriber that joins later, grant up to {t['kGrant']}")
        fields = [("std::string_view", "kName", f'"{t["name"]}"', ""),
                  ("std::uint64_t", "kTypeId", f"0x{spec.layout_id(t['repr'], t['record']):016x}ull", "  // the layout id"),
                  ("unsigned", "kSubscribers", str(t["kSubscribers"]), ""),
                  ("unsigned", "kGrant", str(t["kGrant"]), ""),
                  ("unsigned", "kWorking", str(t["working"]), ""),
                  ("std::uint16_t", "kRing", str(t["kRing"]), ""),
                  ("std::size_t", "kBufferSize", str(t["bytes"]), ""),
                  ("bool", "kSealPublished", "true" if t["seal"] else "false", ""),
                  ("zc::direct::Integrity", "kIntegrity", f"zc::direct::Integrity::k{pub['integrity']}", "")]
        if t["overcommit"] is not None:
            fields += [("unsigned", "kPool", str(t["overcommit"]), ""), ("bool", "kOvercommit", "true", "")]
        out += cxx_struct(name, fields)
        out.append(f"inline constexpr SlotByUid k{name}Slots[] = {{")
        out += [f"    {{{s['uid']}, {i}}},  // {s['process']}" for i, s in enumerate(t["slots"])]
        out.append("};")
        for s in t["slots"]:
            if s["snapshot"]:
                why = f"{pub['integrity']} is below {s['level']}" if s["below"] and not s["stated"] else "stated on the connection"
                note = f"  // take_snapshot(): {why}"
            else:
                note = "  // take(): stated on the connection; the transport seals" if s["below"] else ""
            out += ["", f"// {s['process']} reads {t['name']} through {s['sub']}: how its subscriber is set up."]
            out += cxx_struct(name + camel(s["sub"]), [
                ("zc::direct::Delivery", "kDelivery", f"zc::direct::Delivery::k{s['delivery'].capitalize()}", ""),
                ("bool", "kWakeups", "true" if s["wake"] else "false", ""),
                ("zc::direct::Integrity", "kZeroCopyIntegrity", f"zc::direct::Integrity::k{s['zero_copy']}", ""),
                ("bool", "kSnapshot", "true" if s["snapshot"] else "false", note)])
    out += ["", f"}} // namespace {dname}"]
    print("\n".join(out))


def view_class(spec, t, e, role):
    """The view of a publisher: every field, writable. Of a subscriber: the fields it reads, read-only; every field
    when it states no read."""
    rec, rname = t["record"], t["repr"]
    r = spec.reprs[rname]
    model, enc = spec.leaves(rec), spec.encodings(rname)
    tops = {p: v for p, v, _ in spec.paths(rec)}
    if role == "publisher":
        reads, writes = set(), set(model)
    else:
        paths = e.get("read", "*")
        reads, writes = {leaf for leaf in model if any(covers(p, leaf) for p in ([paths] if paths == "*" else paths))}, set()
    whole = lambda field: role == "publisher"
    layout = rname.split(".", 1)[1]
    what = f"Writes {t['name']} ({layout})" if writes else f"Reads {t['name']} ({layout})"
    out = [f"// {e['name']} · {e['at']}", f"// {what}.", f"class {camel(e['name'])} {{", "public:"]
    members = []
    for field in r["hot"] + r["cold"]:
        mine = sorted(l for l in reads | writes if l == field or l.startswith(field + "[]") or l.startswith(field + "."))
        if not mine:
            continue
        v = r["fields"][field]
        if v.get("node") == "layout" and v["layout"] == "columns":
            inner = ["  public:", "    std::size_t size() const;"]
            notes = [f"at most {tops[field]['max']} {field}"]
            if whole(field):
                inner.append("    void resize(std::size_t n);")
                notes.append("")
            for col in v["order"]:
                leaf = f"{field}[].{col}"
                if leaf not in mine:
                    continue
                e = enc[leaf]["encoding"]
                const = leaf not in writes
                ty = f"Column<{'const ' if const else ''}{CXX[e]}>"
                inner.append(f"    {ty} {col.replace('.', '_')}(){' const' if const else ''};")
                notes.append(", ".join(x for x in (describe(model[leaf]), f"{e} column") if x))
            width = max(len(s) for s in inner[1:])
            inner = [inner[0]] + [s.ljust(width) + f"  // {n}" if n else s for s, n in zip(inner[1:], notes)]
            name = camel(field)
            const = not any(l in writes for l in mine)
            members.append((f"  class {name} {{", None))
            members += [(s, None) for s in inner]
            members.append(("  };", None))
            members.append((f"  {name} {field}(){' const' if const else ''};", None))
            continue
        e = v.get("encoding")
        kind = model[field]
        if v.get("node") == "layout":  # a map in sorted columns
            k, val = CXX[v["key"]["encoding"]], CXX[v["value"]["encoding"]]
            if field in writes:
                members.append((f"  SortedMap<{k}, {val}> {field}();", f"{describe(kind)}, sorted columns"))
            if field in reads:
                members.append((f"  SortedMap<const {k}, const {val}> {field}() const;", f"{describe(kind)}, sorted columns"))
            continue
        ty = "std::string_view" if e == "inline_text" else CXX[e]
        if kind["kind"] == "optional":
            ty = f"std::optional<{ty}>"
        note = ", ".join(x for x in (describe(kind), e + (f", absent: {v['absent']}" if "absent" in v else "")) if x)
        if field in writes:
            members.append((f"  void {field}({ty} value);", note))
        if field in reads:
            members.append((f"  {ty} {field}() const;", note))
    width = max([len(s) for s, n in members if n] or [0])
    out += [s.ljust(width) + f"  // {n}" if n else s for s, n in members]
    out.append("};")
    return out


def views_header(spec, dname):
    topics = spec.topics(dname)
    out = [f"// Generated by the zidl prototype from deploy/{dname}.lua: do not edit.",
           "// One class per publisher and subscriber the deployment connects: the only way its code touches a sample.",
           "// Column<T>, Bit, Unorm16 and SortedMap<K, V> would come with the generated code; zec_direct",
           "// has no such types yet.",
           "#pragma once", "", "#include <cstddef>", "#include <cstdint>", "#include <optional>",
           "#include <string_view>", ""]
    namespaces = set()
    for _, t in sorted(topics.items(), key=lambda kv: kv[1]["name"]):
        if "slots" not in t or not t["repr"]:
            continue
        ns = t["record"].split(".")[0]
        if ns not in namespaces:
            out += [f"namespace {ns} {{", ""]
            namespaces.add(ns)
        seen = set()
        for e, role in [(t["writer"], "publisher")] + [(spec.subscribers[s["sub"]], "subscriber") for s in t["slots"]]:
            if e["name"] not in seen:
                seen.add(e["name"])
                out += view_class(spec, t, e, role) + [""]
    out += [f"}} // namespace {ns}" for ns in sorted(namespaces)]
    print("\n".join(out))


def values(spec, dname):
    """The numbers idl.html quotes about the deployment's one topic and its one subscriber."""
    topics = spec.topics(dname)
    if len(topics) != 1:
        sys.exit(f"values: {dname} has {len(topics)} topics; the page describes a deployment with one")
    t = next(iter(topics.values()))
    if len(t["slots"]) != 1 or t["kSubscribers"] != 1:
        sys.exit(f"values: {t['name']} has {t['kSubscribers']} slots; the page describes one subscriber")
    s, d = t["slots"][0], spec.deployments[dname]
    pub, sub = d["processes"][t["publisher"]], d["processes"][s["process"]]
    e = spec.subscribers[s["sub"]]
    _, header_end, regions, _ = spec.layout(t["repr"])
    column = {label: size for label, _, size, _ in regions}
    rate = t["rate"]
    out = {
        "deployment": dname, "topic": t["name"], "struct": camel(t["name"]), "channel": t["channel"]["name"],
        "transport": t["transport"]["name"],
        "record": t["record"].split(".")[-1], "repr": t["repr"].split(".", 1)[1],
        "type_id": f"{spec.type_id(t['record']):016x}", "layout_id": f"{spec.layout_id(t['repr'], t['record']):016x}",
        "buffer": g(t["bytes"]), "header": g(header_end),
        "sealed_buffer": g(up(t["layout_bytes"], PAGE)), "kSealPublished": "true" if t["seal"] else "false",
        "capacity": g(spec.reprs[t["repr"]]["fields"]["points"]["capacity"]),
        "kSubscribers": str(t["kSubscribers"]), "kGrant": str(t["kGrant"]), "kRing": str(t["kRing"]),
        "kWorking": str(t["working"]), "kIntegrity": f"k{pub['integrity']}",
        "pool": str(t["pool_each"]), "pool_bytes": mb(t["pool_each"] * t["bytes"]),
        "publisher": t["publisher"], "publisher_level": pub["integrity"], "publisher_uid": str(pub["uid"]),
        "writer": t["writer"]["name"],
        "reader": s["process"], "reader_level": s["level"], "reader_uid": str(sub["uid"]), "slot": "0",
        "subscriber": s["sub"], "delivery": s["delivery"], "hold": str(s["hold"]),
        "reader_struct": camel(t["name"]) + camel(s["sub"]), "zero_copy_integrity": f"k{s['zero_copy']}",
        "max_age": e["max_age"].replace("ms", " ms"), "rate": rate.replace("Hz", " Hz"),
        "reads": "every" if s["reads"] == "*" else str(len(s["reads"])),
        "snapshot": g(s["snapshot_bytes"]), "snapshot_share": f"{s['snapshot_bytes'] / t['bytes']:.0%}",
        "snapshot_rate": mb(s["snapshot_bytes"] * hz(rate)) + "/s", "whole_rate": mb(t["bytes"] * hz(rate)) + "/s",
        "z_column": g(column["points[].position.z"]), "valid_column": g(column["points[].valid"]),
    }
    print(json.dumps(out, indent=1, sort_keys=True))


def impact(base, new):
    print("impact of the change:")
    word = lambda x: str(x).lower() if isinstance(x, bool) else str(x)
    how = lambda snapshot: "snapshots" if snapshot else "in place"
    for dname in sorted(new.deployments):
        tb = base.topics(dname) if dname in base.deployments else {}
        for key, b in sorted(new.topics(dname).items()):
            a = tb.get(key)
            if a is None or "slots" not in a or "slots" not in b:
                continue
            ida, idb = base.layout_id(a["repr"], a["record"]), new.layout_id(b["repr"], b["record"])
            tya, tyb = base.type_id(a["record"]), new.type_id(b["record"])
            cfg = lambda t: (t["kSubscribers"], t["kGrant"], t["kRing"], t["working"], t["bytes"], t["seal"])
            subs = lambda t: {(s["process"], s["sub"]): s for s in t["slots"]}
            sa, sb = subs(a), subs(b)
            joined, left = sorted(set(sb) - set(sa)), sorted(set(sa) - set(sb))
            moved = sorted(k for k in sb if k in sa and sa[k]["snapshot"] != sb[k]["snapshot"])
            shared = ida != idb or cfg(a) != cfg(b) or a["overcommit"] != b["overcommit"]  # what every party compiles
            if not (shared or joined or left or moved):
                continue
            print(f"  {dname} {b['name']}:")
            if tya != tyb:
                print(f"    type id    {tya:016x} -> {tyb:016x}")
            if ida != idb:
                print(f"    layout id  {ida:016x} -> {idb:016x}")
            if cfg(a) != cfg(b):
                names = ("kSubscribers", "kGrant", "kRing", "kWorking", "kBufferSize", "kSealPublished")
                print("    Config     " + ", ".join(f"{n} {word(x)} -> {word(y)}"
                                                    for n, x, y in zip(names, cfg(a), cfg(b)) if x != y))
            for label, keys, src in (("joins", joined, sb), ("leaves", left, sa)):
                if keys:
                    who = ", ".join(f"{p} ({src[(p, e)]['sub']}, uid {src[(p, e)]['uid']})" for p, e in keys)
                    print(f"    {label:<10} {who}: {len(b['slots'])} of {b['kSubscribers']} slots used")
            if moved:
                print("    reading    " + ", ".join(f"{p} {how(sa[(p, e)]['snapshot'])} -> {how(sb[(p, e)]['snapshot'])}"
                                                    for p, e in moved))
            if shared:
                pa, pb = a["pool_each"] * a["bytes"], b["pool_each"] * b["bytes"]
                small = f"{'+' if pb > pa else '-'}{g(abs(pb - pa))} B; " if pa != pb and mb(pa) == mb(pb) else ""
                print(f"    pool       {mb(pa)} -> {mb(pb)} ({small}a grant per slot)")
                print(f"    rebuild    {', '.join(sorted({b['publisher']} | {s['process'] for s in b['slots']}))}")
            else:
                own = sorted({p for p, _ in joined} | {p for p, _ in moved})
                table = f"{b['publisher']} for its slot table" if joined or left else ""
                print(f"    rebuild    {', '.join(own + ([table] if table else []))}; the Config is unchanged")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ir")
    ap.add_argument("--report", default="check",
                    choices=["check", "sizing", "layout", "cost", "flow", "ids", "config", "views", "values"])
    ap.add_argument("--deploy", default="l2")
    ap.add_argument("--topic", default="/lidar_front/points", help="the topic of the flow report")
    ap.add_argument("--impact", help="the IR before the change")
    args = ap.parse_args()
    spec = Spec(json.load(open(args.ir)))
    for rname in sorted(spec.reprs):
        spec.check_repr(rname)
    spec.check_specs()
    for dname in sorted(spec.deployments):
        spec.topics(dname)
    if spec.errors:
        print("\n".join(sorted(set(spec.errors))), file=sys.stderr)
        sys.exit(1)
    if args.impact:
        base = Spec(json.load(open(args.impact)))
        impact(base, spec)
    elif args.report == "sizing":
        spec.errors = []
        sizing(spec, args.deploy)
    elif args.report == "layout":
        layout_report(spec, "perception.PointCloud.columns")
    elif args.report == "cost":
        cost_report(spec, "perception.PointCloud.columns", "points")
    elif args.report == "flow":
        spec.errors = []
        flow_report(spec, args.deploy, args.topic)
    elif args.report in ("config", "views", "values"):
        spec.errors = []
        {"config": config_header, "views": views_header, "values": values}[args.report](spec, args.deploy)
    elif args.report == "ids":
        for rec in sorted(spec.records):
            print(f"type id {spec.type_id(rec):016x}  {rec}")
    else:
        print("no findings")


if __name__ == "__main__":
    main()
