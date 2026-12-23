-- apps/lidar_driver/io.lua · owner: lidar driver team
-- What the driver publishes. A publisher writes the whole sample: setting every field is its own concern.
publisher "scan_writer"   { channel = "lidar.points" }
publisher "status_writer" { channel = "lidar.status" }
