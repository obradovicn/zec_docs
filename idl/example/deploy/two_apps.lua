-- deploy/two_apps.lua · owner: system integration
-- The smallest deployment: one lidar driver and one ground filter, nothing else.
deploy "two_apps" {
  topic "/lidar_front/points" { channel = "lidar.points", transport = "shm" },
  process "lidar_driver"  { integrity = "QM", uid = 1201, connect = { scan_writer = "/lidar_front/points" } },
  process "ground_filter" { integrity = "B",  uid = 1202, connect = { ground_input = "/lidar_front/points" } },
}
