"""Reads the public declarations of C++ headers written in this project's style.

Not a C++ parser: it tokenizes one header, tracks namespaces, classes and access specifiers, skips
function bodies, and reports every declaration it meets at namespace or class scope. That is
enough for clang-formatted headers like ours, and lets the documentation prove that it covers
every public symbol.
"""
import re
from dataclasses import dataclass, field

TOKEN = re.compile(r"""
    (?P<ws>\s+)
  | (?P<ident>[A-Za-z_]\w*)
  | (?P<num>\d[\w.']*)
  | (?P<str>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])+')
  | (?P<op>::|->|\[\[|\]\]|[{}()\[\];:,<>=*&~!+\-/%^|.?#])
""", re.X)


@dataclass
class Symbol:
    scope: str          # "zc::direct::Publisher"
    name: str           # "publish", "operator bool", "~Publisher", "Loan"
    kind: str           # namespace class struct enum enumerator function constructor destructor
                        # variable alias
    path: str
    line: int           # line of the name
    first: int          # first line of the declaration (template<> included)
    last: int           # line of the '{' or ';' that ends the declaration head
    access: str
    internal: bool      # inside a detail or anonymous namespace
    params: str = ""
    flags: set = field(default_factory=set)  # deleted defaulted pure body
    visible: bool = True  # every enclosing class was entered from a public section

    @property
    def qualname(self):
        return f"{self.scope}::{self.name}" if self.scope else self.name

    @property
    def public(self):
        return self.visible and self.access == "public" and not self.internal


@dataclass
class Scope:
    kind: str
    name: str
    access: str
    internal: bool
    visible: bool = True


def strip_comments(text):
    """Blanks comments and preprocessor lines, keeping every newline in place."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
        elif c.isalnum() or c == "_":  # whole words, so that 0x5A44'5632 is no char literal
            m = re.compile(r"\d[\w.']*|\w+").match(text, i)
            out.append(m.group())
            i = m.end()
        elif c in "\"'":
            m = TOKEN.match(text, i)
            j = m.end() if m and m.lastgroup == "str" else i + 1
            out.append(text[i:j])
            i = j
        else:
            out.append(c)
            i += 1
    lines = "".join(out).split("\n")
    cont = False
    for k, line in enumerate(lines):
        if cont or line.lstrip().startswith("#"):
            cont = line.rstrip().endswith("\\")
            lines[k] = ""
    return lines


def tokenize(lines):
    toks = []
    for number, line in enumerate(lines, 1):
        pos = 0
        while pos < len(line):
            m = TOKEN.match(line, pos)
            if not m:
                raise ValueError(f"cannot tokenize line {number}: {line[pos:pos + 20]!r}")
            if m.lastgroup != "ws":
                toks.append((m.group(), number))
            pos = m.end()
    return toks


def skip_balanced(toks, i, open_, close):
    """Index after the token that closes toks[i] (which is `open_`)."""
    depth = 0
    while i < len(toks):
        t = toks[i][0]
        if t == open_:
            depth += 1
        elif t == close:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError(f"unbalanced {open_}")


def strip_noise(stmt):
    """Removes attributes, alignas(...) and template<...> prefixes."""
    out, i = [], 0
    while i < len(stmt):
        t = stmt[i][0]
        if t == "[[":
            while i < len(stmt) and stmt[i][0] != "]]":
                i += 1
            i += 1
        elif t == "alignas" and i + 1 < len(stmt) and stmt[i + 1][0] == "(":
            i = skip_balanced(stmt, i + 1, "(", ")")
        elif t == "template" and i + 1 < len(stmt) and stmt[i + 1][0] == "<":
            i = skip_balanced(stmt, i + 1, "<", ">")
        else:
            out.append(stmt[i])
            i += 1
    return out


def first_at_depth0(stmt, wanted):
    """Index of the first token in `wanted` outside (), <> and {}; -1 when none.

    Angle brackets count only before the first top-level '=': after it, '<' is an operator."""
    paren = angle = brace = 0
    initializer = False
    for k, (t, _) in enumerate(stmt):
        if paren == 0 and angle == 0 and brace == 0 and t in wanted:
            if t == "=" and k > 0 and stmt[k - 1][0] == "operator":
                continue
            return k
        if t == "(":
            paren += 1
        elif t == ")":
            paren -= 1
        elif t == "{":
            brace += 1
        elif t == "}":
            brace -= 1
        elif t == "=" and paren == 0 and brace == 0 and angle == 0 and \
                not (k > 0 and stmt[k - 1][0] == "operator"):
            initializer = True
        elif t == "<" and paren == 0 and not initializer:
            angle += 1
        elif t == ">" and paren == 0 and angle > 0 and not initializer:
            angle -= 1
    return -1


def function_name(stmt):
    """Name and parameter text of a function declaration."""
    toks = [t for t, _ in stmt]
    if "operator" in toks:
        k = toks.index("operator")
        rest = toks[k + 1:]
        if rest[:2] == ["(", ")"]:
            name, after = "operator()", k + 3
        else:
            j = rest.index("(")
            name, after = "operator" + ("" if rest[0] in "[]-*=&~!<>+" or rest[0] == "->" else " ") + "".join(rest[:j]), k + 1 + j
        line = stmt[k][1]
    else:
        after = first_at_depth0(stmt, {"("})
        k = after - 1
        name, line = toks[k], stmt[k][1]
        if k > 0 and toks[k - 1] == "~":
            name = "~" + name
    close = skip_balanced(stmt, after, "(", ")")
    params = " ".join(toks[after + 1:close - 1])
    return name, line, params


def scan(path, text):
    lines = strip_comments(text)
    toks = tokenize(lines)
    symbols = []
    stack = [Scope("file", "", "public", False)]
    stmt = []
    i = 0

    def scope_name():
        return "::".join(s.name for s in stack if s.kind != "file" and s.name)

    def internal():
        return any(s.internal for s in stack)

    def add(name, kind, line, first, last, params="", flags=()):
        symbols.append(Symbol(scope_name(), name, kind, path, line, first, last, stack[-1].access,
                              internal(), params, set(flags), stack[-1].visible))

    while i < len(toks):
        t, line = toks[i]
        top = stack[-1]

        if top.kind == "enum":
            # enumerators: the first identifier of every comma-separated item
            item = []
            while toks[i][0] not in ",}":
                item.append(toks[i])
                i += 1
            if item:
                add(item[0][0], "enumerator", item[0][1], item[0][1], item[-1][1])
            if toks[i][0] == ",":
                i += 1
                continue
            stack.pop()  # '}'
            i += 1
            if i < len(toks) and toks[i][0] == ";":
                i += 1
            continue

        if not stmt and t in ("public", "private", "protected") and toks[i + 1][0] == ":":
            top.access = t
            i += 2
            continue

        if t == "}":
            stack.pop()
            stmt = []
            i += 1
            if i < len(toks) and toks[i][0] == ";":
                i += 1
            continue

        if t == "{" and first_at_depth0(stmt + [(t, line)], {"{"}) != len(stmt):
            j = skip_balanced(toks, i, "{", "}")  # inside (): part of an expression
            stmt.extend(toks[i:j])
            i = j
            continue

        if t == "{":
            head = strip_noise(stmt)
            words = [w for w, _ in head]
            first = stmt[0][1] if stmt else line
            eq = first_at_depth0(head, {"="})
            paren = first_at_depth0(head, {"("})
            if words[:1] == ["namespace"]:
                name = "".join(words[1:])
                stack.append(Scope("namespace", name, "public", name in ("", "detail")))
                stmt = []
                i += 1
                continue
            if words[:1] in (["class"], ["struct"], ["union"], ["enum"]):
                k = 2 if words[:2] in (["enum", "class"], ["enum", "struct"]) else 1
                name, name_line = head[k]
                kind = "enum" if words[0] == "enum" else words[0]
                add(name, kind, name_line, first, line)
                default = "private" if kind == "class" else "public"
                visible = stack[-1].visible and stack[-1].access == "public"
                stack.append(Scope(kind, name, default, False, visible))
                stmt = []
                i += 1
                continue
            if paren >= 0 and (eq < 0 or paren < eq):
                name, name_line, params = function_name(head)
                cls = stack[-1].name if stack[-1].kind in ("class", "struct", "union") else None
                kind = ("destructor" if name.startswith("~") else
                        "constructor" if name == cls else "function")
                add(name, kind, name_line, first, line, params, {"body"})
                i = skip_balanced(toks, i, "{", "}")
                stmt = []
                continue
            # a brace initializer: part of the statement
            j = skip_balanced(toks, i, "{", "}")
            stmt.extend(toks[i:j])
            i = j
            continue

        if t == ";" and first_at_depth0(stmt + [(t, line)], {";"}) == len(stmt):
            head = strip_noise(stmt)
            words = [w for w, _ in head]
            first = stmt[0][1] if stmt else line
            stmt = []
            i += 1
            if not words or words[0] in ("friend", "static_assert"):
                continue
            if words[0] == "using":
                if len(words) > 2 and words[2] == "=":
                    add(words[1], "alias", head[1][1], first, line)
                continue
            if words[0] in ("class", "struct", "union", "enum") and "=" not in words and "(" not in words:
                continue  # forward declaration
            fp = re.search(r"\( \* (\w+) \)", " ".join(words))
            eq = first_at_depth0(head, {"="})
            paren = first_at_depth0(head, {"("})
            if not fp and paren >= 0 and (eq < 0 or paren < eq):
                name, name_line, params = function_name(head)
                cls = stack[-1].name if stack[-1].kind in ("class", "struct", "union") else None
                kind = ("destructor" if name.startswith("~") else
                        "constructor" if name == cls else "function")
                tail = words[skip_balanced(head, paren, "(", ")"):]
                flags = {"deleted"} if tail[-2:] == ["=", "delete"] else \
                        {"defaulted"} if tail[-2:] == ["=", "default"] else \
                        {"pure"} if tail[-2:] == ["=", "0"] else set()
                add(name, kind, name_line, first, line, params, flags)
                continue
            if fp:
                name = fp.group(1)
                name_line = next(l for w, l in head if w == name)
            else:
                end = first_at_depth0(head, {"=", "[", "{"})
                upto = head[:end] if end >= 0 else head
                ident = [x for x in upto if re.match(r"[A-Za-z_]\w*$", x[0])]
                name, name_line = ident[-1]
            add(name, "variable", name_line, first, line)
            continue

        stmt.append((t, line))
        i += 1

    return symbols
