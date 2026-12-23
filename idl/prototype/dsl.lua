-- A stand-in for the IDL front end: evaluates spec files in a sandbox each, records what they
-- declare with its source line, and writes the IR as canonical JSON (sorted keys).
local M = {}

local ROOT = "."
local IR = { records = {}, reprs = {}, channels = {}, publishers = {}, subscribers = {}, transports = {},
             deployments = {} }
local loaded = {} -- file -> exports

local Kind, Enc, Record = {}, {}, {}

local function rel(src)
  return (src:gsub("^@", ""))
end

-- The source line of the caller `level` frames above the function that calls where().
local function where(level)
  local info = debug.getinfo(level + 1, "Sl")
  return rel(info.source) .. ":" .. info.currentline
end

local function copy(t, extra)
  local c = {}
  for k, v in pairs(t) do c[k] = v end
  for k, v in pairs(extra or {}) do c[k] = v end
  return setmetatable(c, getmetatable(t))
end

-- A value taken from the vocabulary or from a module is copied and tagged with where it is used.
local function tag(v, at)
  return copy(v, { at = at, def = v.at })
end

local function sorted_pairs(t)
  local keys = {}
  for k in next, t do keys[#keys + 1] = k end
  table.sort(keys, function(a, b) return tostring(a) < tostring(b) end)
  local i = 0
  return function()
    i = i + 1
    if keys[i] ~= nil then return keys[i], t[keys[i]] end
  end
end

local SAFE = {
  ipairs = ipairs, pairs = sorted_pairs, tostring = tostring, tonumber = tonumber, type = type,
  select = select, error = error, assert = assert,
  string = string, table = table,
  math = { abs = math.abs, ceil = math.ceil, floor = math.floor, max = math.max, min = math.min,
           huge = math.huge, maxinteger = math.maxinteger, mininteger = math.mininteger,
           tointeger = math.tointeger, type = math.type, log = math.log, sqrt = math.sqrt },
}

local function kind(name, opts, at)
  local n = { node = "kind", kind = name, at = at }
  for k, v in pairs(opts or {}) do n[k] = v end
  return setmetatable(n, Kind)
end

local function enc(name, opts, at)
  local n = { node = "encoding", encoding = name, at = at }
  for k, v in pairs(opts or {}) do n[k] = v end
  return setmetatable(n, Enc)
end
Enc.__call = function(self, opts) return copy(self, opts) end

local function layout(name, opts, at)
  local n = { node = "layout", layout = name, at = at }
  for k, v in pairs(opts) do n[k] = v end
  return n
end

local run_file

local function proxy(path, t)
  if type(t) ~= "table" then return t end
  return setmetatable({}, {
    __index = function(_, k)
      local v = t[k]
      if v == nil then error(string.format("'%s' has no '%s'", path, tostring(k)), 2) end
      if getmetatable(v) == Kind then return tag(v, where(2)) end
      return v
    end,
  })
end

local function import(path, at)
  for _, base in ipairs { "idl/", "" } do
    local file = base .. path .. ".lua"
    local f = io.open(ROOT .. "/" .. file)
    if f then
      f:close()
      return proxy(path, run_file(file))
    end
  end
  error(string.format("%s: cannot find '%s'", at, path), 0)
end

local function vocabulary(defs, state)
  local V = {}
  local function qualify(name) return state.ns and (state.ns .. "." .. name) or name end

  V.namespace = function(name) state.ns = name end
  V.import = function(path) return import(path, where(2)) end

  -- model
  V.integer = function(o) return kind("integer", o, where(2)) end
  V.real = function(o) return kind("real", o, where(2)) end
  V.time = function(o) return kind("time", o, where(2)) end
  V.text = function(o) return kind("text", o, where(2)) end
  V.enum = function(values) return kind("enum", { values = values }, where(2)) end
  V.bool = kind("bool")
  V.optional = function(of) return kind("optional", { of = of }, where(2)) end
  V.list = function(of)
    local at = where(2)
    return function(o) return kind("list", { of = of, max = o.max }, at) end
  end
  V.map = function(key, value)
    local at = where(2)
    return function(o) return kind("map", { key = key, value = value, max = o.max }, at) end
  end
  V.record = function(name)
    local at = where(2)
    return function(fields)
      local node = setmetatable({ node = "record", name = qualify(name), fields = fields, at = at }, Record)
      if IR.records[node.name] then error(string.format("record %s is defined twice", node.name), 2) end
      IR.records[node.name] = node
      defs[name] = node
      return node
    end
  end

  -- representation
  for _, e in ipairs { "u8", "u16", "u32", "u64", "i8", "i16", "i32", "i64", "f32", "f64",
                       "unorm8", "unorm16", "bit" } do
    V[e] = enc(e)
  end
  V.inline_text = function(n) return enc("inline_text", { capacity = n }, where(2)) end
  for _, l in ipairs { "columns", "chunks", "packed", "sorted_columns" } do
    V[l] = function(o) return layout(l, o, where(2)) end
  end
  V.repr = function(name)
    local at = where(2)
    return function(o)
      local node = copy(o, { node = "repr", name = qualify(name), at = at })
      IR.reprs[node.name] = node
      return node
    end
  end

  -- channels: what flows. A channel's name is used as written: no namespace.
  local function declare(section, kind_, what)
    return function(name)
      local at = where(2)
      return function(o)
        if section[name] then error(string.format("%s %s is defined twice", what, name), 2) end
        section[name] = copy(o, { node = kind_, name = name, at = at })
        return section[name]
      end
    end
  end
  V.channel = declare(IR.channels, "channel", "channel")
  V.transport = declare(IR.transports, "transport", "transport")

  -- publishers and subscribers: what the code does with a channel. One set of names, because a
  -- deployment connects them by name.
  for _, role in ipairs { "publisher", "subscriber" } do
    local section = IR[role .. "s"]
    V[role] = function(name)
      local at = where(2)
      return function(o)
        if IR.publishers[name] or IR.subscribers[name] then
          error(string.format("%s is defined twice: publishers and subscribers share one set of names", name), 2)
        end
        section[name] = copy(o, { node = role, name = name, at = at })
        return section[name]
      end
    end
  end

  -- deployment: topics (a channel at one place, on one transport) and processes
  for _, kind_ in ipairs { "topic", "process" } do
    V[kind_] = function(name)
      local at = where(2)
      return function(o) return copy(o, { node = kind_, name = name, at = at }) end
    end
  end
  V.deploy = function(name)
    local at = where(2)
    return function(o)
      local n = { node = "deployment", name = name, at = at, topics = {}, processes = {} }
      local function add(e)
        if e.node == nil then
          for _, x in ipairs(e) do add(x) end
        elseif e.node == "topic" or e.node == "process" then
          local set = e.node == "topic" and n.topics or n.processes
          if set[e.name] then error(string.format("%s %s is in the deployment twice", e.node, e.name), 3) end
          set[e.name] = e
        else
          error("a deployment holds topics and processes, not " .. e.node, 3)
        end
      end
      for _, e in ipairs(o) do add(e) end
      IR.deployments[name] = n
      return n
    end
  end
  return V
end

run_file = function(file)
  if loaded[file] ~= nil then return loaded[file] end
  local defs, state = {}, {}
  local V = vocabulary(defs, state)
  local env = setmetatable({}, {
    __index = function(_, k)
      local d = defs[k]
      if d ~= nil then return d end
      local v = V[k]
      if v ~= nil then
        local mt = getmetatable(v)
        if mt == Kind or mt == Enc then return tag(v, where(2)) end
        return v
      end
      if SAFE[k] ~= nil then return SAFE[k] end
      error(string.format("unknown name '%s'", tostring(k)), 2)
    end,
    __newindex = function(_, k, v) defs[k] = v end,
  })
  local f = assert(io.open(ROOT .. "/" .. file))
  local source = f:read("a")
  f:close()
  local chunk, err = load(source, "@" .. file, "t", env) -- "t": source text, never bytecode
  if not chunk then error(err, 0) end
  local ret = chunk()
  loaded[file] = ret ~= nil and ret or defs
  return loaded[file]
end

-- ------------------------------------------------------------------ canonical JSON

local function json(v, top)
  local t = type(v)
  if t == "nil" then return "null" end
  if t == "boolean" then return tostring(v) end
  if t == "number" then
    if math.type(v) == "integer" then return tostring(v) end
    assert(v == v and v ~= math.huge and v ~= -math.huge, "not a finite number")
    if v == math.floor(v) and math.abs(v) < 2 ^ 53 then return string.format("%d", v) end
    local s = string.format("%.15g", v)
    if tonumber(s) ~= v then s = string.format("%.17g", v) end
    return s
  end
  if t == "string" then
    return '"' .. v:gsub('[%c"\\]', function(c) return string.format("\\u%04x", c:byte()) end) .. '"'
  end
  if t == "function" then error("a function cannot go into the IR: call it in the spec", 0) end
  if getmetatable(v) == Record and not top then return json({ record = v.name }) end
  local n, count = #v, 0
  for _ in next, v do count = count + 1 end
  local parts = {}
  if n > 0 and count == n then
    for i = 1, n do parts[i] = json(v[i]) end
    return "[" .. table.concat(parts, ",") .. "]"
  end
  for k, x in sorted_pairs(v) do
    if type(k) ~= "string" then error("mixed list and keys: " .. tostring(k), 0) end
    parts[#parts + 1] = json(k) .. ":" .. json(x)
  end
  return "{" .. table.concat(parts, ",") .. "}"
end

function M.ir_json()
  local parts = {}
  for section, entries in sorted_pairs(IR) do
    local items = {}
    for name, node in sorted_pairs(entries) do items[#items + 1] = json(name) .. ":" .. json(node, true) end
    parts[#parts + 1] = json(section) .. ":{" .. table.concat(items, ",") .. "}"
  end
  return "{" .. table.concat(parts, ",") .. "}"
end

function M.set_root(root) ROOT = root end
M.run_file = run_file
return M
