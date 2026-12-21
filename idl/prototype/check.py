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
LEVELS = ["QM", "A", "B", "C", "D"]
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


def covers(path, leaf):
    return path == "*" or leaf == path or leaf.startswith(path + ".") or leaf.startswith(path + "[]")


class Spec:
    def __init__(self, ir):
        self.records, self.reprs = ir["records"], ir["reprs"]
        self.interfaces, self.profiles = ir["interfaces"], ir["profiles"]
        self.deployments = ir["deployments"]
        self.errors = []

    def error(self, at, msg):
        self.errors.append(f"{at}: {msg}")

    @staticmethod
    def find(table, short):
        hits = [k for k in table if k == short or k.endswith("." + short)]
        return hits[0] if len(hits) == 1 else None

    def element(self, ref):
        iface, _, el = ref.rpartition(".")
        name = self.find(self.interfaces, iface)
        if name is None or el not in self.interfaces[name]["elements"]:
            return None, None
        return name, self.interfaces[name]["elements"][el]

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

    def check_paths(self, prof, rec, which):
        paths = prof.get(which)
        if paths is None or paths == "*":
            return
        valid = [p for p, _, _ in self.paths(rec)]
        for p in paths:
            if p not in valid:
                near = difflib.get_close_matches(p, valid, n=1)
                hint = f" (did you mean {near[0]}?)" if near else ""
                self.error(prof["at"], f"{prof['name']} {which}s \"{p}\": {rec} has no such field{hint}")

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

    # ------------------------------------------------------------------ deployments

    def topics(self, dname):
        d = self.deployments[dname]
        topics, uids = {}, {}
        for pname in sorted(d["processes"]):
            p = d["processes"][pname]
            if p["uid"] in uids:
                self.error(p["at"], f"{pname} and {uids[p['uid']]} share uid {p['uid']}: an allow rule cannot tell them apart")
            uids[p["uid"]] = pname
            for prof_name in sorted(p.get("ports", {})):
                binding = p["ports"][prof_name]
                prof = self.profiles.get(prof_name)
                if prof is None:
                    self.error(p["at"], f"{pname} has a port for {prof_name}, but no profile has that name")
                    continue
                iface, el = self.element(prof["on"])
                if el is None:
                    self.error(prof["at"], f"{prof_name} is on {prof['on']}, which no interface offers")
                    continue
                for inst_name in binding if isinstance(binding, list) else [binding]:
                    inst = d["instances"].get(inst_name)
                    if inst is None or self.find(self.interfaces, inst["of"]) != iface:
                        self.error(p["at"], f"{pname}: {prof_name} needs an instance of {iface}, and {inst_name} is not one")
                        continue
                    t = topics.setdefault((inst_name, el["name"]), {
                        "instance": inst, "element": el, "iface": iface, "writers": [], "readers": []})
                    t["writers" if "write" in prof else "readers"].append((pname, prof))
        for spare in d.get("spares", []):
            iface, el = self.element(spare["element"])
            for (inst_name, el_name), t in topics.items():
                if t["iface"] == iface and el_name == el["name"]:
                    t.setdefault("spares", []).append(spare)
        for (inst_name, el_name), t in sorted(topics.items()):
            self.size(dname, d, inst_name, el_name, t)
        return topics

    def size(self, dname, d, inst_name, el_name, t):
        el, inst = t["element"], t["instance"]
        t["name"] = f"/{inst_name}/{el_name}"
        if not TOPIC.match(t["name"]):
            self.error(inst["at"], f"{t['name']} is not a valid topic name")
        rec = el["data"]["record"]
        chosen = inst["elements"].get(el_name, {}).get("repr")
        t["repr"] = self.find(self.reprs, chosen) if chosen else None
        if chosen and (t["repr"] is None or self.reprs[t["repr"]]["of"]["record"] != rec):
            self.error(inst["at"], f"{inst_name}.{el_name}: {chosen} is not a representation of {rec}")
            t["repr"] = None
        t["record"], t["bytes"] = rec, self.buffer_bytes(t["repr"], rec)
        for _, prof in t["writers"] + t["readers"]:
            for which in ("read", "write"):
                self.check_paths(prof, rec, which)
        procs = sorted({p for p, _ in t["writers"]})
        if len(procs) != 1:
            self.error(inst["at"], f"{t['name']}: {len(procs)} processes write it; a topic has one publisher")
            return
        t["publisher"] = procs[0]
        # Stages run in the order their "after" gives.
        stages, left = [], {prof["name"]: prof for _, prof in t["writers"]}
        while left:
            ready = sorted(n for n, prof in left.items() if prof.get("after") not in left)
            for n in ready:
                after = left[n].get("after")
                if after and after not in [s["name"] for s in stages]:
                    self.error(left[n]["at"], f"{n} runs after {after}, which does not write {t['name']}")
                stages.append(left.pop(n))
        t["stages"] = stages
        written = {}
        for _, prof in t["writers"]:
            for leaf in self.leaves(rec):
                if any(covers(p, leaf) for p in ([prof["write"]] if prof["write"] == "*" else prof["write"])):
                    written.setdefault(leaf, []).append(prof["name"])
        for leaf in self.leaves(rec):
            who = written.get(leaf, [])
            if not who:
                at = min(prof["at"] for _, prof in t["writers"])
                self.error(at, f"no profile writes \"{leaf}\" of {t['name']}: subscribers would read what an earlier sample left there")
            elif len(who) > 1:
                self.error(t["writers"][0][1]["at"], f"\"{leaf}\" of {t['name']} is written by {' and '.join(who)}")
        t["working"] = max(prof.get("working", 1) for _, prof in t["writers"])
        pub_level = d["processes"][t["publisher"]]["integrity"]
        slots = []
        default = "latest" if el["element"] == "field" else "queue"
        for pname, prof in sorted(t["readers"], key=lambda r: r[0]):
            slots.append(self.slot(pname, d["processes"][pname]["integrity"], prof, default, pub_level, t))
        for spare in t.get("spares", []):
            for _ in range(spare["slots"]):
                slots.append(self.slot("spare", None, spare, default, pub_level, t))
        if len(slots) > 32:
            self.error(inst["at"], f"{t['name']} has {len(slots)} subscribers; a topic holds at most 32")
        t["slots"] = slots
        grants = [s["grant"] for s in slots] or [1]
        t["kGrant"] = max(grants)
        t["kRing"] = 1 << (t["kGrant"] - 1).bit_length()
        t["retained"] = 1 if el["element"] == "field" else 0
        t["pool_one"] = len(slots) * t["kGrant"] + t["working"] + t["retained"]
        t["pool_each"] = sum(grants) + t["working"] + t["retained"]

    def slot(self, pname, level, prof, default, pub_level, t):
        delivery = prof.get("delivery", default)
        hold = prof.get("hold", 1)
        backlog = prof.get("backlog", 1) if delivery == "queue" else 0
        grant = hold + 1 if delivery == "latest" else hold + backlog
        reads = prof.get("read", "*")
        snapshot = level is not None and LEVELS.index(level) > LEVELS.index(pub_level)
        return {"process": pname, "level": level, "profile": prof.get("name", "spare"), "delivery": delivery,
                "hold": hold, "backlog": backlog, "grant": grant, "reads": reads, "snapshot": snapshot,
                "snapshot_bytes": self.snapshot_bytes(t["repr"], t["record"], reads) if snapshot else 0}


# ---------------------------------------------------------------------- reports

def sizing(spec, dname):
    topics = spec.topics(dname)
    d = spec.deployments[dname]
    total_one = sum(t["pool_one"] * t["bytes"] for t in topics.values() if "slots" in t)
    total_each = sum(t["pool_each"] * t["bytes"] for t in topics.values() if "slots" in t)
    print(f"deploy {dname}: {len(topics)} topics, {len(d['processes'])} processes; "
          f"pools {mb(total_each)} with a grant per slot ({mb(total_one)} with one grant for all slots)")
    for _, t in sorted(topics.items(), key=lambda kv: kv[1]["name"]):
        if "slots" not in t:
            continue
        repr_name = t["repr"].split(".", 1)[1] if t["repr"] else f"{t['record'].split('.')[-1]} (natural)"
        kind = "field: the newest value is kept for late joiners" if t["retained"] else "event"
        print(f"\n{t['name']}  {repr_name}, {g(t['bytes'])} B per buffer; {kind}")
        writers = ", then ".join(prof["name"] for prof in t["stages"])
        pub_level = d["processes"][t["publisher"]]["integrity"]
        print(f"  publisher  {t['publisher']} ({pub_level}): {writers}; working {t['working']}")
        rate = t["element"].get("rate")
        hints = []
        for i, s in enumerate(t["slots"]):
            how = (f"{s['delivery']} hold {s['hold']}" + (f" backlog {s['backlog']}" if s["delivery"] == "queue" else ""))
            if s["level"] is None:
                read = f"in place up to {pub_level}, else snapshots"
            elif s["snapshot"]:
                n = "the whole sample" if s["reads"] == "*" or not t["repr"] else (
                    f"{len(s['reads'])} field" + ("s" if len(s["reads"]) != 1 else ""))
                read = f"snapshot of {n}: {g(s['snapshot_bytes'])} B per take"
                if t["repr"]:
                    share = s["snapshot_bytes"] / t["bytes"]
                    read += f" ({share:.0%})" + (f", {mb(s['snapshot_bytes'] * hz(rate))}/s at {rate}" if rate else "")
                    if share > 0.5:
                        hints.append(f"  hint       {s['process']} copies {share:.0%} of every sample: raise {t['publisher']} "
                                     f"to ASIL {s['level']}, or let {s['profile']} read fewer fields")
            else:
                read = "in place"
            print(f"  slot {i}  {s['process']:<15} {s['level'] or 'any':<3} {how:<27} grant {s['grant']:<3} {read}")
        print(f"  Config     kSubscribers {len(t['slots'])}, kGrant {t['kGrant']}, kRing {t['kRing']}, kWorking {t['working']}, "
              f"kBufferSize {t['bytes']}, kIntegrity k{d['processes'][t['publisher']]['integrity']}")
        print(f"  pool       {t['pool_one']} buffers, {mb(t['pool_one'] * t['bytes'])} with one grant for all slots; "
              f"{t['pool_each']} buffers, {mb(t['pool_each'] * t['bytes'])} with a grant per slot")
        print("\n".join(hints)) if hints else None
    return topics


def flow_report(spec, dname, topic_name):
    t = next(t for t in spec.topics(dname).values() if t["name"] == topic_name)
    print(f"{topic_name} in {dname}: who writes and who reads each field")
    readers = [s for s in t["slots"] if s["level"]]
    for leaf in sorted(spec.leaves(t["record"])):
        w = [p["name"] for p in t["stages"] if any(covers(x, leaf) for x in ([p["write"]] if p["write"] == "*" else p["write"]))]
        r = [p["name"] for p in t["stages"] if p.get("read") and any(covers(x, leaf) for x in p["read"])]
        r += [s["profile"] for s in readers if any(covers(x, leaf) for x in ([s["reads"]] if s["reads"] == "*" else s["reads"]))]
        print(f"  {leaf:<22} {', '.join(w):<14} {', '.join(r)}")
    hot = sorted({leaf.split("[")[0].split(".")[0] for s in readers if s["reads"] != "*" for x in s["reads"]
                  for leaf in [x]})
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
    print(f"  {'profile':<15} {'reads':<44} {'columns (chosen)':>17} {'chunks of 16':>14} {'packed (AoS)':>14}")
    for name in sorted(spec.profiles):
        prof = spec.profiles[name]
        if prof["on"] != "Lidar.points":
            continue
        reads = prof.get("read", "*")
        if reads == "*":
            continue
        c = spec.cost(rname, field, reads)
        if c is None:
            continue
        cols = ", ".join(p.replace(f"{field}[].", "") for p in reads if p.startswith(f"{field}[]."))
        cells = " ".join(f"{c[k][0]:>8} ({c[k][1]:>4.0%})" for k in ("columns", "chunks of 16", "packed"))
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


def config_header(spec, dname):
    topics = spec.topics(dname)
    d = spec.deployments[dname]
    out = [f"// Generated by the zidl prototype from deploy/{dname}.lua: do not edit.",
           "// The Config of each topic, in the contract zec_direct has today, and who may join it.",
           "#pragma once", "", "#include <cstddef>", "#include <cstdint>", "#include <string_view>", "",
           '#include "zc/direct/config/config.hpp"', "", f"namespace {dname} {{", "",
           "// Which uid may join a topic, and in which slot: for TopicServer::Options::allow.",
           "struct SlotByUid {", "  unsigned uid;", "  unsigned slot;", "};"]
    for _, t in sorted(topics.items(), key=lambda kv: kv[1]["name"]):
        name = camel(t["name"])
        pub = d["processes"][t["publisher"]]
        repr_name = t["repr"].split(".", 1)[1] if t["repr"] else f"{t['record'].split('.')[-1]}, natural layout"
        out += ["", f"// {t['name']}: {t['iface'].split('.')[-1]}.{t['element']['name']} of {t['instance']['name']}, {repr_name}",
                f"//   publisher {t['publisher']} ({pub['integrity']}, uid {pub['uid']}): "
                f"{', then '.join(p['name'] for p in t['stages'])}"]
        for i, s in enumerate(t["slots"]):
            who = f"{s['process']} ({s['level']}, uid {d['processes'][s['process']]['uid']})" if s["level"] else "spare (any)"
            how = f"{s['delivery']}, hold {s['hold']}" + (f", backlog {s['backlog']}" if s["delivery"] == "queue" else "")
            read = "; snapshots" if s["snapshot"] else ""
            out.append(f"//   slot {i}    {who}: {how} -> grant {s['grant']}{read}")
        fields = [("std::string_view", "kName", f'"{t["name"]}"', ""),
                  ("std::uint64_t", "kTypeId", f"0x{spec.layout_id(t['repr'], t['record']):016x}ull", "  // the layout id"),
                  ("unsigned", "kSubscribers", str(len(t["slots"])), ""),
                  ("unsigned", "kGrant", str(t["kGrant"]), ""),
                  ("unsigned", "kWorking", str(t["working"]), ""),
                  ("std::uint16_t", "kRing", str(t["kRing"]), ""),
                  ("std::size_t", "kBufferSize", str(t["bytes"]), ""),
                  ("zc::direct::Integrity", "kIntegrity", f"zc::direct::Integrity::k{pub['integrity']}", "")]
        width = max(len(f[0]) for f in fields)
        out.append(f"struct {name} {{")
        out += [f"  static constexpr {ty:<{width}} {n:<12} = {v};{c}" for ty, n, v, c in fields]
        out.append("};")
        seats = [(d["processes"][s["process"]]["uid"], i, s["process"]) for i, s in enumerate(t["slots"]) if s["level"]]
        out.append(f"inline constexpr SlotByUid k{name}Slots[] = {{")
        out += [f"    {{{uid}, {i}}},  // {p}" for uid, i, p in seats]
        out.append("};")
    out += ["", f"}} // namespace {dname}"]
    print("\n".join(out))


def view_class(spec, t, prof):
    """The view an access profile gets: exactly the fields it declared, read-only unless it writes them."""
    rec, rname = t["record"], t["repr"]
    r = spec.reprs[rname]
    model, enc = spec.leaves(rec), spec.encodings(rname)
    tops = {p: v for p, v, _ in spec.paths(rec)}

    def chosen(which):
        paths = prof.get(which) or []
        return {leaf for leaf in model if any(covers(p, leaf) for p in ([paths] if paths == "*" else paths))}

    reads, writes = chosen("read"), chosen("write")
    whole = lambda field: any(p in ("*", field) for p in ([prof["write"]] if prof.get("write") == "*" else prof.get("write") or []))
    layout = rname.split(".", 1)[1]
    what = (f"Writes {t['name']} ({layout})" + (f" after {prof['after']}, on the same loan" if prof.get("after") else "")
            if writes else f"Reads {t['name']} ({layout})")
    out = [f"// {prof['name']} · {prof['at']}", f"// {what}.", f"class {camel(prof['name'])} {{", "public:"]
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
    width = max(len(s) for s, n in members if n)
    out += [s.ljust(width) + f"  // {n}" if n else s for s, n in members]
    out.append("};")
    return out


def views_header(spec, dname):
    topics = spec.topics(dname)
    out = [f"// Generated by the zidl prototype from deploy/{dname}.lua: do not edit.",
           "// One class per access profile the deployment binds: the only way its code touches a sample.",
           "// Column<T>, Bit, Unorm16 and SortedMap<K, V> would come with the generated code; zec_direct",
           "// has no such types yet.",
           "#pragma once", "", "#include <cstddef>", "#include <cstdint>", "#include <optional>",
           "#include <string_view>", ""]
    namespaces = set()
    for _, t in sorted(topics.items(), key=lambda kv: kv[1]["name"]):
        if not t["repr"]:
            continue
        ns = t["record"].split(".")[0]
        if ns not in namespaces:
            out += [f"namespace {ns} {{", ""]
            namespaces.add(ns)
        profiles = t["stages"] + [s for s in (spec.profiles.get(x["profile"]) for x in t["slots"] if x["level"]) if s]
        for prof in profiles:
            out += view_class(spec, t, prof) + [""]
    out += [f"}} // namespace {ns}" for ns in sorted(namespaces)]
    print("\n".join(out))


def values(spec, dname):
    """The numbers idl.html quotes about the deployment's one topic and its one reader."""
    topics = spec.topics(dname)
    if len(topics) != 1:
        sys.exit(f"values: {dname} has {len(topics)} topics; the page describes a deployment with one")
    t = next(iter(topics.values()))
    readers = [s for s in t["slots"] if s["level"]]
    if len(readers) != 1 or len(t["slots"]) != 1:
        sys.exit(f"values: {t['name']} has {len(t['slots'])} slots; the page describes one reader")
    s, d = readers[0], spec.deployments[dname]
    pub, sub = d["processes"][t["publisher"]], d["processes"][s["process"]]
    prof = spec.profiles[s["profile"]]
    _, header_end, regions, _ = spec.layout(t["repr"])
    column = {label: size for label, _, size, _ in regions}
    rate = t["element"]["rate"]
    out = {
        "deployment": dname, "topic": t["name"], "struct": camel(t["name"]),
        "record": t["record"].split(".")[-1], "repr": t["repr"].split(".", 1)[1],
        "type_id": f"{spec.type_id(t['record']):016x}", "layout_id": f"{spec.layout_id(t['repr'], t['record']):016x}",
        "buffer": g(t["bytes"]), "header": g(header_end),
        "capacity": g(spec.reprs[t["repr"]]["fields"]["points"]["capacity"]),
        "kSubscribers": str(len(t["slots"])), "kGrant": str(t["kGrant"]), "kRing": str(t["kRing"]),
        "kWorking": str(t["working"]), "kIntegrity": f"k{pub['integrity']}",
        "pool": str(t["pool_each"]), "pool_bytes": mb(t["pool_each"] * t["bytes"]),
        "publisher": t["publisher"], "publisher_level": pub["integrity"], "publisher_uid": str(pub["uid"]),
        "stages": ", then ".join(p["name"] for p in t["stages"]),
        "reader": s["process"], "reader_level": s["level"], "reader_uid": str(sub["uid"]), "slot": "0",
        "profile": s["profile"], "delivery": s["delivery"], "hold": str(s["hold"]),
        "max_age": prof["max_age"].replace("ms", " ms"), "rate": rate.replace("Hz", " Hz"),
        "reads": str(len(s["reads"])),
        "snapshot": g(s["snapshot_bytes"]), "snapshot_share": f"{s['snapshot_bytes'] / t['bytes']:.0%}",
        "snapshot_rate": mb(s["snapshot_bytes"] * hz(rate)) + "/s",
        "z_column": g(column["points[].position.z"]), "valid_column": g(column["points[].valid"]),
    }
    print(json.dumps(out, indent=1, sort_keys=True))


def impact(base, new):
    print("impact of the change:")
    for dname in sorted(new.deployments):
        tb, tn = base.topics(dname), new.topics(dname)
        for key in sorted(tn):
            a, b = tb.get(key), tn[key]
            if a is None or "slots" not in b:
                continue
            ida, idb = base.layout_id(a["repr"], a["record"]), new.layout_id(b["repr"], b["record"])
            tya, tyb = base.type_id(a["record"]), new.type_id(b["record"])
            cfg = lambda t: (len(t["slots"]), t["kGrant"], t["kRing"], t["working"], t["bytes"])
            if ida == idb and cfg(a) == cfg(b):
                continue
            procs = sorted({b["publisher"]} | {s["process"] for s in b["slots"] if s["level"]})
            print(f"  {dname} {b['name']}:")
            if tya != tyb:
                print(f"    type id    {tya:016x} -> {tyb:016x}")
            if ida != idb:
                print(f"    layout id  {ida:016x} -> {idb:016x}")
            if cfg(a) != cfg(b):
                names = ("kSubscribers", "kGrant", "kRing", "kWorking", "kBufferSize")
                print("    Config     " + ", ".join(f"{n} {x} -> {y}" for n, x, y in zip(names, cfg(a), cfg(b)) if x != y))
            print(f"    pool       {mb(a['pool_each'] * a['bytes'])} -> {mb(b['pool_each'] * b['bytes'])} (a grant per slot)")
            print(f"    rebuild    {', '.join(procs)}")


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
    for dname in sorted(spec.deployments):
        spec.topics(dname)
    for name, prof in sorted(spec.profiles.items()):
        if prof.get("after") and prof["after"] not in spec.profiles:
            spec.error(prof["at"], f"{name} runs after {prof['after']}, which is not a profile")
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
