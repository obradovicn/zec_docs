-- lua eval.lua <root> <spec files...>  >  ir.json
package.path = arg[0]:gsub("[^/]+$", "") .. "?.lua;" .. package.path
local dsl = require "dsl"

dsl.set_root(arg[1])
-- A spec only declares: anything that runs this long is a mistake.
debug.sethook(function() error("the spec runs too long", 2) end, "", 10000000)
local ok, err = xpcall(function()
  for i = 2, #arg do dsl.run_file(arg[i]) end
end, function(e) return tostring(e) end)
debug.sethook()
if not ok then
  io.stderr:write(err, "\n")
  os.exit(1)
end
io.write(dsl.ir_json(), "\n")
