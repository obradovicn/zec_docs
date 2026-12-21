-- idl/chassis/chassis.lua · owner: chassis team
-- The short path: a small fixed-size record, no representation, model and interface in one file.
namespace "chassis"
local q = import "common/quantities"

local function per_wheel(kind)                                -- Lua as a macro language
  local fields = {}
  for _, wheel in ipairs { "fl", "fr", "rl", "rr" } do fields[wheel] = kind end
  return fields
end

record "WheelSpeeds" {
  stamp = q.Timestamp,
  speed = record "PerWheel" (per_wheel(q.Speed)),
}

interface "Chassis" {
  version = "3.0",
  event "wheel_speeds" { data = WheelSpeeds, rate = "100Hz" },
}
