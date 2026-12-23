-- deploy/vehicle.lua · owner: system integration
-- The topics and processes of every variant, built by one function; a variant file states only what differs.
return function(v)
  local topics, points, status = {}, {}, {}
  for _, lidar in ipairs(v.lidars) do
    points[#points + 1] = "/" .. lidar .. "/points"
    status[#status + 1] = "/" .. lidar .. "/status"
    topics[#topics + 1] = topic(points[#points]) { channel = "lidar.points", transport = "shm",
                                                  slots = 4 }  -- 3 readers, and room for a viewer
    topics[#topics + 1] = topic(status[#status]) { channel = "lidar.status", transport = "shm" }
  end

  return deploy(v.name) {
    topic "/chassis/wheel_speeds" { channel = "chassis.wheel_speeds", transport = "shm" },
    topics,
    process "chassis_gateway" { integrity = "B",  uid = 1101, connect = { wheel_writer = "/chassis/wheel_speeds" } },
    process "lidar_driver"    { integrity = "QM", uid = 1201, connect = { scan_writer = points, status_writer = status } },
    process "ground_filter"   { integrity = "B",  uid = 1202, connect = { ground_input = points } },
    process "object_tracker"  { integrity = v.tracker, uid = 1203,
                                connect = { tracker_input = points, status_input = status,
                                            ego_input = "/chassis/wheel_speeds" } },
    process "recorder"        { integrity = "QM", uid = 1204, connect = { record_points = points } },
  }
end
