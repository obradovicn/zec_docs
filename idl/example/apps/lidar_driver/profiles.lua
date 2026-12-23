-- apps/lidar_driver/profiles.lua · owner: lidar driver team
-- Two stages fill one loan: the scan assembler, then the health monitor.
access "scan_writer" {
  on      = "Lidar.points",
  working = 2,                                                -- the next scan is assembled while the
  write   = { "stamp", "frame", "points" },                   -- last one is checked
}

access "health_writer" {
  on    = "Lidar.points",
  after = "scan_writer",                                      -- the same loan, once the scan is in it
  read  = { "points[].ring", "points[].valid" },
  write = { "blocked", "quality" },
}

access "status_writer" { on = "Lidar.status", write = "*" }
