-- apps/recorder/profiles.lua · owner: tooling team
access "record_points" {
  on = "Lidar.points", delivery = "queue", hold = 1, backlog = 4,  -- rides out 0.4 s of disk stalls
  read = "*",
}
