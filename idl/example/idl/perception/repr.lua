-- idl/perception/repr.lua · owner: platform performance team
-- How PointCloud is laid out, in shared memory and in recordings. Every choice is checked against
-- the model. LidarStatus has no entry: a small record gets the natural C layout.
namespace "perception"
local m = import "perception/model"

repr "PointCloud.columns" {                                   -- shared memory, chosen for the readers
  of     = m.PointCloud,
  fields = {
    stamp   = u64,                                            -- ns since the vehicle clock's epoch
    frame   = inline_text(32),
    points  = columns {                                       -- structure of arrays: a column per field
      capacity = 128 * 1024,
      order    = { "position.x", "position.y", "position.z", "intensity", "ring", "valid" },
      fields   = {
        position  = { x = f32, y = f32, z = f32 },
        intensity = unorm16,                                  -- step 1.5e-5 meets the precision 1e-4
        ring      = u8,
        valid     = bit,                                      -- one bit per point
      },
    },
    blocked = sorted_columns { capacity = 128, key = u8, value = unorm16 },
    quality = f32 { absent = "nan" },                         -- NaN stands for "no value"
  },
  hot    = { "stamp", "points", "quality" },                  -- the first cache line
  cold   = { "blocked", "frame" },                            -- from the second line on
}

repr "PointCloud.log" { of = m.PointCloud, encoding = "xcdr2" } -- recordings; MCAP calls it "omgidl"
