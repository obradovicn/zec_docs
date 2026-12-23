-- apps/object_tracker/io.lua · owner: tracking team
subscriber "tracker_input" {
  channel  = "lidar.points",
  delivery = "latest", hold = 2,                              -- keeps the previous scan for motion
  max_age  = "150ms",
  read     = { "stamp", "points[].position", "points[].intensity", "points[].valid", "quality" },
}

subscriber "ego_input" {
  channel  = "chassis.wheel_speeds",
  delivery = "queue", hold = 1, backlog = 10,                 -- integrates every sample: none may be lost
}

subscriber "status_input" { channel = "lidar.status", read = { "mode" } }  -- a field: latest, hold 1
