-- apps/ground_filter/io.lua · owner: ground filter team (ASIL B)
subscriber "ground_input" {
  channel  = "lidar.points",
  delivery = "latest", hold = 1, wake = "on_data",            -- the newest scan; sleep until it comes
  max_age  = "150ms",                                         -- older scans are reported, not used
  read     = { "stamp", "points[].position.z", "points[].valid" },
}
