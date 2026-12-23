-- idl/perception/lidar.lua · owner: perception interface owner
-- What flows from a lidar, wherever it is mounted: one channel per stream.
local m = import "perception/model"

channel "lidar.points" {                                      -- an event: every scan counts
  event = m.PointCloud, repr = "PointCloud.columns", rate = "10Hz",
}
channel "lidar.status" { field = m.LidarStatus }              -- a field: only the current value counts
