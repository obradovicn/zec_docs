-- deploy/two_apps.lua · owner: system integration
-- The smallest deployment: one lidar driver and one ground filter, nothing else.
deploy "two_apps" {
  instance "lidar_front" { of = "Lidar", points = { repr = "PointCloud.columns" } },
  process "lidar_driver"  { integrity = "QM", uid = 1201,
                            ports = { scan_writer = "lidar_front", health_writer = "lidar_front" } },
  process "ground_filter" { integrity = "B",  uid = 1202, ports = { ground_input = "lidar_front" } },
}
