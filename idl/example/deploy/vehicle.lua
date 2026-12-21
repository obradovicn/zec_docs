-- deploy/vehicle.lua · owner: system integration
-- The processes of every variant, built by one function; a variant file states only what differs.
return function(v)
  local lidars = {}
  for _, name in ipairs(v.lidars) do
    lidars[#lidars + 1] = instance(name) { of = "Lidar", points = { repr = "PointCloud.columns" } }
  end

  return deploy(v.name) {
    instance "chassis" { of = "Chassis" },
    lidars,
    process "chassis_gateway" { integrity = "B",  uid = 1101, ports = { wheel_writer = "chassis" } },
    process "lidar_driver"    { integrity = "QM", uid = 1201,
                                ports = { scan_writer = v.lidars, health_writer = v.lidars,
                                          status_writer = v.lidars } },
    process "ground_filter"   { integrity = "B",  uid = 1202, ports = { ground_input = v.lidars } },
    process "object_tracker"  { integrity = v.tracker, uid = 1203,
                                ports = { tracker_input = v.lidars, status_input = v.lidars,
                                          ego_input = "chassis" } },
    process "recorder"        { integrity = "QM", uid = 1204, ports = { record_points = v.lidars } },
    spare "Lidar.points" { slots = 1, delivery = "latest", hold = 1 },  -- a viewer, any free slot
  }
end
