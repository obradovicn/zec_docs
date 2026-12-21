-- apps/object_tracker/profiles.lua · owner: tracking team
access "tracker_input" {
  on       = "Lidar.points",
  delivery = "latest", hold = 2,                              -- keeps the previous scan for motion
  max_age  = "150ms",
  read     = { "stamp", "points[].position", "points[].intensity", "points[].valid", "quality" },
}

access "ego_input" {
  on       = "Chassis.wheel_speeds",
  delivery = "queue", hold = 1, backlog = 10,                 -- integrates every sample: none may be lost
  read     = "*",
}

access "status_input" { on = "Lidar.status", read = { "mode" } }  -- a field: latest, hold 1
