-- apps/recorder/io.lua · owner: tooling team
subscriber "record_points" {
  channel = "lidar.points", delivery = "queue", hold = 1, backlog = 4,  -- rides out 0.4 s of disk stalls
}
