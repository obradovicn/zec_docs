-- apps/ground_filter/profiles.lua · owner: ground filter team (ASIL B)
access "ground_input" {
  on       = "Lidar.points",
  delivery = "latest", hold = 1, wake = "on_data",            -- the newest scan; sleep until it comes
  max_age  = "150ms",                                         -- older scans are reported, not used
  read     = { "stamp", "points[].position.z", "points[].valid" },
}
