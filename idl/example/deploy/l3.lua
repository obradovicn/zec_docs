-- deploy/l3.lua · owner: system integration
-- A second lidar at the rear, and the tracker developed to ASIL B.
local vehicle = import "deploy/vehicle"
vehicle { name = "l3", lidars = { "lidar_front", "lidar_rear" }, tracker = "B" }
