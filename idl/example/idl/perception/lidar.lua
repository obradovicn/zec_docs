-- idl/perception/lidar.lua · owner: perception interface owner
-- What a lidar offers, whoever listens and wherever it is mounted.
namespace "perception"
local m = import "perception/model"

interface "Lidar" {
  version = "1.2",
  event "points" { data = m.PointCloud, rate = "10Hz" },      -- every scan counts: a queue by default
  field "status" { data = m.LidarStatus },                    -- only the current value counts: latest,
}                                                             -- and kept for subscribers that join late
