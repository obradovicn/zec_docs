/* index.html and idl.html: diagrams, code snippets, search. No dependencies; the data comes from gen.py. */
(function () {
  "use strict";

  const DATA = JSON.parse(document.getElementById("guide-data").textContent);
  const SNIP = DATA.snippets;
  const DIAG = DATA.diagrams;
  const SVGNS = "http://www.w3.org/2000/svg";

  // ---------------------------------------------------------------- DOM helpers

  function el(tag, attrs, parent) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === "text") e.textContent = v;
      else if (k === "html") e.innerHTML = v;
      else e.setAttribute(k, v);
    }
    if (parent) parent.appendChild(e);
    return e;
  }

  function svg(tag, attrs, parent) {
    const e = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === "text") e.textContent = v;
      else e.setAttribute(k, v);
    }
    if (parent) parent.appendChild(e);
    return e;
  }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  }

  // Text is measured on a canvas: no layout of the page while hundreds of labels are fitted.
  const measureCtx = document.createElement("canvas").getContext("2d");
  const FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';

  function textWidth(text, size, weight) {
    measureCtx.font = `${weight || 400} ${size}px ${FONT}`;
    return measureCtx.measureText(text).width;
  }

  // The largest size down to `min` at which `text` fits `maxW`; truncated with an ellipsis if even that is too wide.
  function fitText(text, maxW, size, weight, min) {
    let fs = size;
    while (fs > (min || 9) && textWidth(text, fs, weight) > maxW) fs -= 0.5;
    let t = text;
    while (t.length > 2 && textWidth(t, fs, weight) > maxW) t = t.slice(0, -2) + "…";
    return { text: t, size: fs, width: textWidth(t, fs, weight) };
  }

  function label(parent, cls, text, x, y, maxW, size, weight, anchor) {
    const f = fitText(text, maxW, size, weight);
    const t = svg("text", { class: cls, x, y, "text-anchor": anchor || "middle", text: f.text }, parent);
    if (f.size !== size) t.style.fontSize = f.size + "px";
    return f;
  }

  // ---------------------------------------------------------------- syntax highlighting

  const CPP_KW = ("alignas alignof auto bool break case catch char class const constexpr const_cast continue " +
    "decltype default delete do double else enum explicit extern false final float for friend goto if inline int " +
    "long mutable namespace new noexcept nullptr operator override private protected public reinterpret_cast " +
    "return short signed sizeof static static_assert static_cast struct switch template this thread_local throw " +
    "true try typedef typename union unsigned using virtual void volatile while").split(" ");
  const ZIDL_KW = "package enum struct topic sequence string u8 u16 u32 u64 i8 i16 i32 i64 f32 f64 char".split(" ");
  const HASH_KW = ("def return if elif else for in while import from as class not and or None True False with " +
    "set option foreach endforeach add_test add_executable add_library target_link_libraries " +
    "target_compile_options function endfunction").split(" ");
  const LUA_KW = ("and break do else elseif end false for function goto if in local nil not or repeat return then " +
    "true until while").split(" ");
  // The vocabulary of the spec files (zidl's tools/zidl/dsl.lua): highlighted like types.
  const LUA_DSL = ("namespace import model repr transport app publisher subscriber deploy channel process " +
    "integer real time text enum bool optional list map columns sorted_columns inline_text " +
    "u8 u16 u32 u64 i8 i16 i32 i64 f32 f64 unorm8 unorm16 bit").split(" ");

  function cLike(keywords) {
    return {
      rx: new RegExp([
        "(\\/\\/[^\\n]*|\\/\\*[\\s\\S]*?\\*\\/)",
        "(\"(?:\\\\.|[^\"\\\\\\n])*\"|'(?:\\\\.|[^'\\\\\\n])')",
        "(^[ \\t]*#[ \\t]*[a-z]+[^\\n]*)",
        "(\\b(?:0[xX][0-9A-Fa-f']+|\\d[\\d']*(?:\\.\\d+)?(?:[eE][+-]?\\d+)?)[uUlLfF]*|\\bk[A-Z]\\w*)",
        "\\b(" + keywords.join("|") + ")\\b",
        "(\\b(?:std|zc|zd|zp|posix|direct|detail|demo|virtio)(?=::)|\\b(?:u?int(?:8|16|32|64)_t|size_t|ssize_t|pid_t|" +
          "ucred|off_t|socklen_t)\\b|\\b[A-Z][A-Za-z0-9_]*[a-z][A-Za-z0-9_]*\\b)",
        "(\\b[a-z_][A-Za-z0-9_]*(?=\\())",
      ].join("|"), "gm"),
      cls: ["tk-c", "tk-s", "tk-p", "tk-n", "tk-k", "tk-t", "tk-f"],
    };
  }
  const LANGS = {
    c: cLike(CPP_KW),
    zidl: cLike(ZIDL_KW),
    hash: {
      rx: new RegExp([
        "(#[^\\n]*)",
        "(\"(?:\\\\.|[^\"\\\\\\n])*\"|'(?:\\\\.|[^'\\\\\\n])*')",
        "(\\b\\d+(?:\\.\\d+)?\\b)",
        "\\b(" + HASH_KW.join("|") + ")\\b",
        "(\\b[A-Za-z_]\\w*(?=\\())",
      ].join("|"), "gm"),
      cls: ["tk-c", "tk-s", "tk-n", "tk-k", "tk-f"],
    },
    lua: {
      rx: new RegExp([
        "(--\\[\\[[\\s\\S]*?\\]\\]|--[^\\n]*)",
        "(\"(?:\\\\.|[^\"\\\\\\n])*\"|'(?:\\\\.|[^'\\\\\\n])*'|\\[\\[[\\s\\S]*?\\]\\])",
        "(\\b0[xX][0-9A-Fa-f]+\\b|\\b\\d+(?:\\.\\d+)?(?:[eE][+-]?\\d+)?\\b)",
        "\\b(" + LUA_KW.join("|") + ")\\b",
        "\\b(" + LUA_DSL.join("|") + ")\\b",
        "(\\b[A-Za-z_]\\w*(?=\\s*\\())",
      ].join("|"), "gm"),
      cls: ["tk-c", "tk-s", "tk-n", "tk-k", "tk-t", "tk-f"],
    },
    // The output of a tool: headings, file:line, quoted text, 64-bit ids, numbers.
    out: {
      rx: new RegExp([
        "(^[ \\t]*==[^\\n]*)",
        "([\\w./-]+\\.(?:lua|hpp|cpp):\\d+)",
        "(\"[^\"\\n]*\")",
        "(\\b[0-9a-f]{16}\\b)",
        "(\\b\\d+(?:\\.\\d+)?%?)",
      ].join("|"), "gm"),
      cls: ["tk-k", "tk-t", "tk-s", "tk-p", "tk-n"],
    },
  };

  function langOf(path) {
    if (/\.zidl$/.test(path)) return "zidl";
    if (/\.lua$/.test(path)) return "lua";
    if (/\.out$/.test(path)) return "out";
    if (/\.(py|sh|txt|json5?)$/.test(path) || /CMakeLists/.test(path)) return "hash";
    return "c";
  }

  // [[text, class or null], ...]
  function tokens(code, lang) {
    const { rx, cls } = LANGS[lang];
    const out = [];
    let last = 0;
    let m;
    rx.lastIndex = 0;
    while ((m = rx.exec(code)) !== null) {
      if (m[0].length === 0) { rx.lastIndex++; continue; }
      if (m.index > last) out.push([code.slice(last, m.index), null]);
      let c = null;
      for (let g = 1; g < m.length; g++) if (m[g] !== undefined) { c = cls[g - 1]; break; }
      out.push([m[0], c]);
      last = m.index + m[0].length;
    }
    if (last < code.length) out.push([code.slice(last), null]);
    return out;
  }

  // Highlighted lines with source line numbers, starting at `first`.
  function codeRows(code, first, lang) {
    const lines = [""];
    for (const [text, c] of tokens(code, lang)) {
      const parts = text.split("\n");
      parts.forEach((p, i) => {
        if (i > 0) lines.push("");
        if (p) lines[lines.length - 1] += c ? `<span class="${c}">${esc(p)}</span>` : esc(p);
      });
    }
    return lines.map((l, i) => `<span class="row"><span class="ln" data-n="${first + i}"></span>${l}</span>`).join("\n");
  }

  function copyText(text, button) {
    const done = () => {
      const old = button.textContent;
      button.textContent = "copied";
      setTimeout(() => { button.textContent = old; }, 1200);
    };
    const fallback = () => {
      const ta = el("textarea", {}, document.body);
      ta.value = text;
      ta.select();
      try { document.execCommand("copy"); done(); } catch (e) { /* nothing to do */ }
      ta.remove();
    };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  }

  function snipBlock(sid) {
    const s = SNIP[sid];
    const box = el("div", { class: "snip" });
    if (!s) {
      el("div", { class: "snip-h", text: "missing snippet " + sid }, box);
      return box;
    }
    const head = el("div", { class: "snip-h" }, box);
    el("span", { class: "snip-t", text: s.t }, head);
    if (s.r) el("a", { href: "#" + s.r, text: "reference", title: "the entry in the API reference" }, head);
    el("a", { class: "snip-src", href: s.u, target: "_blank", rel: "noopener",
      text: `${s.p.split("/").pop()}:${s.s}–${s.e}`, title: `${s.p}, lines ${s.s} to ${s.e}: open the source` }, head);
    const copy = el("button", { class: "copy", text: "copy", title: "copy the code" }, head);
    copy.addEventListener("click", () => copyText(s.c, copy));
    const pre = el("pre", {}, box);
    pre.innerHTML = codeRows(s.c, s.s, langOf(s.p));
    return box;
  }

  // ---------------------------------------------------------------- details panel

  const KIND_NAME = {
    app: "application code", lib: "library object", pubmem: "written by the publisher",
    submem: "written by one subscriber", mail: "written by both sides", kernel: "kernel object",
    private: "private memory", build: "build time", state: "state", final: "final state", spare: "not connected, or a placeholder",
    process: "process", thread: "thread", memory: "memory", spec: "written by people", tool: "the tool, every build",
  };
  const ARROW_NAME = { call: "call", write: "writes", read: "reads", signal: "socket, futex or signal", flow: "transition" };

  function showDetails(panel, title, kind, route, html, codes) {
    panel.innerHTML = "";
    const head = el("div", { class: "d-head" }, panel);
    el("h4", { text: title }, head);
    if (kind) el("span", { class: "d-kind", text: kind }, head);
    if (route) el("div", { class: "d-route", text: route }, panel);
    if (html) el("div", { class: "d-body", html: `<p>${html}</p>` }, panel);
    for (const sid of codes || []) panel.appendChild(snipBlock(sid));
    panel.scrollTop = 0;
  }

  // ---------------------------------------------------------------- block diagrams

  function markers(root, prefix) {
    const defs = svg("defs", {}, root);
    for (const k of ["call", "write", "read", "signal", "flow", "hl"]) {
      const m = svg("marker", { id: `${prefix}-${k}`, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 10,
        markerHeight: 10, markerUnits: "userSpaceOnUse", orient: "auto-start-reverse" }, defs);
      svg("path", { d: "M0,0 L10,5 L0,10 z", class: `m-${k}` }, m);
    }
  }

  function autoSides(a, b) {
    const dx = Math.max(b.x - (a.x + a.w), a.x - (b.x + b.w));
    const dy = Math.max(b.y - (a.y + a.h), a.y - (b.y + b.h));
    if (dx >= dy) return b.x + b.w / 2 >= a.x + a.w / 2 ? ["r", "l"] : ["l", "r"];
    return b.y + b.h / 2 >= a.y + a.h / 2 ? ["b", "t"] : ["t", "b"];
  }

  function along(start, len, p, target) {
    if (p !== undefined && p !== null) return start + p * len;
    const margin = Math.min(12, len / 4);
    return Math.max(start + margin, Math.min(start + len - margin, target));
  }

  function anchorOn(r, s, p, toward) {
    switch (s) {
      case "l": return { x: r.x, y: along(r.y, r.h, p, toward.y), nx: -1, ny: 0 };
      case "r": return { x: r.x + r.w, y: along(r.y, r.h, p, toward.y), nx: 1, ny: 0 };
      case "t": return { x: along(r.x, r.w, p, toward.x), y: r.y, nx: 0, ny: -1 };
      default: return { x: along(r.x, r.w, p, toward.x), y: r.y + r.h, nx: 0, ny: 1 };
    }
  }

  function renderBlocks(host, model, prefix, onPick) {
    const root = svg("svg", { viewBox: `0 0 ${model.w} ${model.h}`, role: "img" }, host);
    markers(root, prefix);
    const layerG = svg("g", {}, root);
    const layerB = svg("g", {}, root);
    const layerA = svg("g", {}, root);
    const items = new Map();
    const rects = new Map();

    for (const g of model.groups || []) {
      const node = svg("g", { class: `grp k-${g.kind} clickable` }, layerG);
      svg("rect", { x: g.x, y: g.y, width: g.w, height: g.h, rx: 12 }, node);
      label(node, "", g.label, g.x + 10, g.lb ? g.y + g.h - 7 : g.y + 17, g.w - 20, 12.5, 600, "start");
      svg("title", { text: g.label }, node);
      items.set(g.id, { node, item: g, type: "group" });
      rects.set(g.id, g);
    }

    for (const b of model.blocks) {
      const node = svg("g", { class: `blk k-${b.kind} clickable` }, layerB);
      const round = b.kind === "state" || b.kind === "final" ? 22 : 8;
      svg("rect", { class: "box", x: b.x, y: b.y, width: b.w, height: b.h, rx: round }, node);
      const cx = b.x + b.w / 2;
      const cy = b.y + b.h / 2;
      const sub = b.sub && b.h >= 44;
      label(node, "lbl", b.label, cx, sub ? cy - 3 : cy + 5, b.w - 14, 14, 600);
      if (sub) label(node, "sub", b.sub, cx, cy + 14, b.w - 12, 11.5, 400);
      svg("title", { text: b.sub ? `${b.label}: ${b.sub}` : b.label }, node);
      items.set(b.id, { node, item: b, type: "block" });
      rects.set(b.id, b);
    }

    for (const a of model.arrows || []) {
      const A = rects.get(a.from);
      const B = rects.get(a.to);
      let [fs, ts] = autoSides(A, B);
      if (a.fs) fs = a.fs;
      if (a.ts) ts = a.ts;
      const p1 = anchorOn(A, fs, a.fp, { x: B.x + B.w / 2, y: B.y + B.h / 2 });
      const p2 = anchorOn(B, ts, a.tp, { x: A.x + A.w / 2, y: A.y + A.h / 2 });
      const dist = Math.hypot(p2.x - p1.x, p2.y - p1.y);
      // Same side at both ends (a loop around other blocks): a fixed bow, else the curve leaves the canvas.
      const sameSide = p1.nx === p2.nx && p1.ny === p2.ny;
      const k = (sameSide ? 36 : Math.max(22, Math.min(110, dist * 0.42))) + Math.abs(a.bend || 0);
      const c1 = { x: p1.x + p1.nx * k, y: p1.y + p1.ny * k };
      const c2 = { x: p2.x + p2.nx * k, y: p2.y + p2.ny * k };
      const d = `M${p1.x},${p1.y} C${c1.x},${c1.y} ${c2.x},${c2.y} ${p2.x},${p2.y}`;
      const node = svg("g", { class: `arr a-${a.kind} clickable` }, layerA);
      const line = svg("path", { class: "line", d, "marker-end": `url(#${prefix}-${a.kind})` }, node);
      if (a.both) line.setAttribute("marker-start", `url(#${prefix}-${a.kind})`);
      svg("path", { class: "hit", d }, node);
      if (a.label) {
        const mx = (p1.x + 3 * c1.x + 3 * c2.x + p2.x) / 8;
        const my = (p1.y + 3 * c1.y + 3 * c2.y + p2.y) / 8;
        const lab = svg("g", { class: "alab" }, node);
        const box = svg("rect", { rx: 4 }, lab);
        const f = label(lab, "", a.label, mx, my + 4, 170, 11.5, 400);
        box.setAttribute("x", mx - f.width / 2 - 4);
        box.setAttribute("y", my - 9);
        box.setAttribute("width", f.width + 8);
        box.setAttribute("height", 18);
      }
      svg("title", { text: a.label || a.t || "" }, node);
      items.set(a.id, { node, item: a, type: "arrow", line });
    }

    const api = {
      items,
      highlight(ids, selected) {
        const on = new Set(ids || []);
        for (const [id, it] of items) {
          const hl = on.has(id);
          it.node.classList.toggle("hl", hl);
          it.node.classList.toggle("sel", id === selected);
          it.node.classList.toggle("dim", on.size > 0 && !hl && it.type !== "group");
          if (it.line) {
            const k = hl ? "hl" : it.item.kind;
            it.line.setAttribute("marker-end", `url(#${prefix}-${k})`);
            if (it.item.both) it.line.setAttribute("marker-start", `url(#${prefix}-${k})`);
          }
        }
      },
    };

    for (const [id, it] of items) {
      it.node.addEventListener("click", (ev) => {
        ev.stopPropagation();
        api.highlight([id], id);
        onPick(id, it);
      });
    }
    root.addEventListener("click", () => { api.highlight([]); onPick(null, null); });
    return api;
  }

  function describeItem(model, it) {
    const name = (id) => {
      for (const x of model.blocks.concat(model.groups || [])) if (x.id === id) return x.label;
      return id;
    };
    if (it.type === "arrow") {
      // An arrow without a drawn label (in a narrow gap) names itself with `t`.
      return { title: it.item.label || it.item.t || "", kind: ARROW_NAME[it.item.kind] || it.item.kind,
        route: `${name(it.item.from)} → ${name(it.item.to)}` };
    }
    return { title: it.item.label, kind: KIND_NAME[it.item.kind] || it.item.kind, route: it.item.sub || "" };
  }

  // ---------------------------------------------------------------- sequence diagrams

  function renderSeq(host, model, prefix, onStep) {
    const parts = model.parts;
    const steps = model.steps;
    const n = parts.length;
    const W = Math.max(900, n * 158);
    const X0 = 90;
    const X1 = W - 90;
    const xs = {};
    parts.forEach((p, i) => { xs[p.id] = n === 1 ? W / 2 : X0 + (i * (X1 - X0)) / (n - 1); });
    const TOP = 62;
    const ROW = 40;
    const H = TOP + steps.length * ROW + 14;
    const lane = n > 1 ? (X1 - X0) / (n - 1) : W;

    const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" }, host);
    markers(root, prefix);
    for (const p of parts) {
      svg("line", { class: "life", x1: xs[p.id], y1: 40, x2: xs[p.id], y2: H - 4 }, root);
      const g = svg("g", { class: "part" }, root);
      svg("rect", { x: xs[p.id] - Math.min(70, lane / 2 - 4), y: 6, width: Math.min(140, lane - 8), height: 32, rx: 7 }, g);
      label(g, "", p.label, xs[p.id], 27, Math.min(130, lane - 16), 13, 600);
    }

    const rows = [];
    steps.forEach((st, k) => {
      const y = TOP + k * ROW + ROW / 2;
      const g = svg("g", { class: "stp" }, root);
      svg("rect", { class: "row", x: 0, y: y - ROW / 2, width: W, height: ROW }, g);
      label(g, "n", String(k + 1), 14, y + 4, 24, 10.5, 600, "start");
      if (st.over) {
        const xo = st.over.map((o) => xs[o]);
        const half = textWidth(st.t, 12.5, 400) / 2 + 14;
        const mid = (Math.min(...xo) + Math.max(...xo)) / 2;
        let x0 = Math.min(Math.min(...xo) - 66, mid - half);
        let x1 = Math.max(Math.max(...xo) + 66, mid + half);
        if (x0 < 30) { x1 += 30 - x0; x0 = 30; }
        if (x1 > W - 4) { x0 = Math.max(30, x0 - (x1 - W + 4)); x1 = W - 4; }
        const note = svg("g", { class: "note" }, g);
        svg("rect", { x: x0, y: y - 13, width: x1 - x0, height: 26, rx: 4 }, note);
        label(g, "t", st.t, (x0 + x1) / 2, y + 4, x1 - x0 - 12, 12.5, 400);
      } else if (st.from === st.to) {
        const x = xs[st.from];
        const dir = x > W - 230 ? -1 : 1;
        const d = `M${x},${y - 9} C${x + dir * 48},${y - 9} ${x + dir * 48},${y + 9} ${x + dir * 3},${y + 9}`;
        svg("path", { class: "line", d, "marker-end": `url(#${prefix}-flow)` }, g);
        label(g, "t", st.t, x + dir * 56, y + 4, Math.max(120, dir > 0 ? W - x - 64 : x - 64), 12.5, 400,
          dir > 0 ? "start" : "end");
      } else {
        const x1 = xs[st.from];
        const x2 = xs[st.to];
        const dir = x2 > x1 ? 1 : -1;
        svg("path", { class: "line", d: `M${x1},${y + 7} L${x2 - dir * 2},${y + 7}`, "marker-end": `url(#${prefix}-flow)` }, g);
        label(g, "t", st.t, (x1 + x2) / 2, y - 1, Math.abs(x2 - x1) + lane * 0.8, 12.5, 400);
      }
      svg("title", { text: `${k + 1}. ${st.t}` }, g);
      g.addEventListener("click", () => api.go(k));
      rows.push(g);
    });

    const api = {
      cur: -1,
      count: steps.length,
      go(k) {
        api.cur = k;
        rows.forEach((g, i) => {
          g.classList.toggle("cur", i === k);
          g.classList.toggle("done", k >= 0 && i < k);
          const line = g.querySelector("path.line");
          if (line) line.setAttribute("marker-end", `url(#${prefix}-${i === k ? "hl" : "flow"})`);
        });
        onStep(k);
      },
    };
    return api;
  }

  // ---------------------------------------------------------------- wiring diagrams to panels

  let activeSeq = null;

  function partName(seq, id) {
    for (const p of seq.parts) if (p.id === id) return p.label;
    return id;
  }

  function setupPair(pair) {
    const id = pair.dataset.uc;
    const model = DIAG[id];
    const panel = pair.querySelector("aside.details");
    const ctl = pair.querySelector(".seq-ctl");
    const pos = ctl.querySelector(".pos");
    const play = ctl.querySelector(".play");
    let timer = null;

    const blocks = renderBlocks(pair.querySelector(".block .svg-host"), model.blocks, `b-${id}`, (bid, it) => {
      if (seq.cur >= 0) { seq.cur = -1; seq.go(-1); }
      if (!it) return;
      const t = describeItem(model.blocks, it);
      showDetails(panel, t.title, t.kind, t.route, it.item.d, it.item.code);
    });

    const seq = renderSeq(pair.querySelector(".seq .svg-host"), model.seq, `s-${id}`, (k) => {
      pos.textContent = k >= 0 ? `${k + 1} / ${seq.count}` : `– / ${seq.count}`;
      if (k < 0) return;
      const st = model.seq.steps[k];
      blocks.highlight(st.hl || []);
      const route = st.over ? `note over ${st.over.map((o) => partName(model.seq, o)).join(", ")}`
        : `${partName(model.seq, st.from)} → ${partName(model.seq, st.to)}`;
      showDetails(panel, `${k + 1}. ${st.t}`, "step", route, st.d, st.code);
      activeSeq = control;
    });
    pos.textContent = `– / ${seq.count}`;

    const stop = () => { if (timer) { clearInterval(timer); timer = null; play.classList.remove("on"); play.textContent = "▷"; } };
    const control = {
      next() { if (seq.cur < seq.count - 1) seq.go(seq.cur + 1); else stop(); },
      prev() { if (seq.cur > 0) seq.go(seq.cur - 1); },
    };
    ctl.querySelector(".next").addEventListener("click", () => { stop(); control.next(); activeSeq = control; });
    ctl.querySelector(".prev").addEventListener("click", () => { stop(); control.prev(); activeSeq = control; });
    play.addEventListener("click", () => {
      if (timer) { stop(); return; }
      if (seq.cur >= seq.count - 1) seq.go(-1);
      play.classList.add("on");
      play.textContent = "❚❚";
      control.next();
      timer = setInterval(control.next, 2600);
    });
  }

  function setupSolo(solo) {
    const model = DIAG[solo.dataset.diagram].blocks;
    const panel = solo.querySelector("aside.details");
    renderBlocks(solo.querySelector(".svg-host"), model, `x-${solo.dataset.diagram}`, (bid, it) => {
      if (!it) return;
      const t = describeItem(model, it);
      showDetails(panel, t.title, t.kind, t.route, it.item.d, it.item.code);
    });
  }

  // ---------------------------------------------------------------- popover (tests, snippets)

  const pop = document.getElementById("pop");
  const popBody = pop.querySelector(".pop-body");

  function openPop(title, sid) {
    popBody.innerHTML = "";
    el("h4", { text: title }, popBody);
    popBody.appendChild(snipBlock(sid));
    pop.hidden = false;
  }
  function closePop() { pop.hidden = true; }
  pop.addEventListener("click", (e) => { if (e.target === pop) closePop(); });
  pop.querySelector(".pop-close").addEventListener("click", closePop);

  document.addEventListener("click", (e) => {
    const a = e.target.closest && e.target.closest("a.test[data-snip], a.snip[data-snip]");
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return;
    e.preventDefault();
    openPop(a.classList.contains("test") ? "Test: " + a.textContent : a.dataset.title || a.textContent, a.dataset.snip);
  });

  // ---------------------------------------------------------------- API search (index.html only)

  const search = document.getElementById("search");
  const apiSection = document.getElementById("api");
  const entries = Array.from(document.querySelectorAll(".api-entry"));
  const units = Array.from(document.querySelectorAll(".api-unit"));
  const counter = apiSection ? el("div", { class: "search-count" }) : null;
  if (counter) apiSection.insertBefore(counter, apiSection.querySelector(".unit-index"));

  function applySearch() {
    const terms = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const e of entries) {
      const own = e.dataset.search || "";
      const rows = Array.from(e.querySelectorAll("tr[data-search]"));
      if (!terms.length) {
        e.classList.remove("search-hidden");
        rows.forEach((r) => r.classList.remove("search-hidden"));
        continue;
      }
      const ownHit = terms.every((t) => own.includes(t));
      let rowHits = 0;
      for (const r of rows) {
        const hay = own + " " + r.dataset.search;
        const hit = ownHit || terms.every((t) => hay.includes(t));
        r.classList.toggle("search-hidden", !hit);
        if (hit) rowHits++;
      }
      const visible = ownHit || rowHits > 0;
      e.classList.toggle("search-hidden", !visible);
      if (visible) shown++;
    }
    for (const u of units) {
      if (!u.querySelector(".api-entry")) continue;
      u.classList.toggle("search-hidden", terms.length > 0 && !u.querySelector(".api-entry:not(.search-hidden)"));
    }
    if (counter) counter.textContent = terms.length ? `${shown} of ${entries.length} entries match “${search.value.trim()}”` : "";
  }

  let wasEmpty = true;
  if (search) {
    search.addEventListener("input", () => {
      applySearch();
      const empty = !search.value.trim();
      if (wasEmpty && !empty && apiSection) apiSection.scrollIntoView();
      wasEmpty = empty;
    });
  }

  document.addEventListener("keydown", (e) => {
    const typing = /^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName);
    if (e.key === "Escape") {
      if (!pop.hidden) closePop();
      else if (typing && search) { search.value = ""; applySearch(); search.blur(); wasEmpty = true; }
      return;
    }
    if (typing) return;
    if (e.key === "/" && search) { e.preventDefault(); search.focus(); search.select(); }
    else if (activeSeq && e.key === "ArrowRight") { e.preventDefault(); activeSeq.next(); }
    else if (activeSeq && e.key === "ArrowLeft") { e.preventDefault(); activeSeq.prev(); }
  });

  // ---------------------------------------------------------------- navigation, theme

  const navLinks = new Map();
  document.querySelectorAll("nav.side a[href^='#']").forEach((a) => navLinks.set(a.getAttribute("href").slice(1), a));
  const spyTargets = Array.from(navLinks.keys()).map((id) => document.getElementById(id)).filter(Boolean);
  let activeLink = null;
  let spyQueued = false;

  function spy() {
    spyQueued = false;
    let best = null;
    for (const t of spyTargets) {
      if (t.getBoundingClientRect().top <= 90) best = t;
      else break;
    }
    const a = best ? navLinks.get(best.id) : null;
    if (a === activeLink) return;
    if (activeLink) activeLink.classList.remove("active");
    activeLink = a;
    if (!a) return;
    a.classList.add("active");
    const nav = document.getElementById("nav");
    const r = a.getBoundingClientRect();
    const nr = nav.getBoundingClientRect();
    if (r.top < nr.top + 20 || r.bottom > nr.bottom - 20) nav.scrollTop += r.top - nr.top - nr.height / 3;
  }
  spyTargets.sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
  window.addEventListener("scroll", () => { if (!spyQueued) { spyQueued = true; requestAnimationFrame(spy); } }, { passive: true });

  document.getElementById("navtoggle").addEventListener("click", () => document.body.classList.toggle("nav-open"));
  document.getElementById("nav").addEventListener("click", (e) => {
    if (e.target.closest("a")) document.body.classList.remove("nav-open");
  });

  const root = document.documentElement;
  try {
    const saved = localStorage.getItem("zec-guide-theme");
    if (saved) root.dataset.theme = saved;
    else if (window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches) root.dataset.theme = "dark";
  } catch (e) { /* storage may be unavailable for file:// pages */ }
  document.getElementById("theme").addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("zec-guide-theme", root.dataset.theme); } catch (e) { /* ignore */ }
  });

  // ---------------------------------------------------------------- start

  document.querySelectorAll(".codeblock[data-snip]").forEach((div) => div.appendChild(snipBlock(div.dataset.snip)));
  document.querySelectorAll(".diagram-pair[data-uc]").forEach(setupPair);
  document.querySelectorAll(".diagram-solo[data-diagram]").forEach(setupSolo);
  spy();
})();
