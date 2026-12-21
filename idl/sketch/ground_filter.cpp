// Sketch, not compiled: ground_filter's code against what zidl would generate from
// deploy/two_apps.lua. The ports, the runtime types of the views and partial snapshots do not
// exist yet.
#include "gen/two_apps/ground_filter.ports.hpp" // the Config, the TopicClient, the age monitor
#include "gen/two_apps/views.hpp"               // GroundInput

// The algorithm depends on its profile only: neither on the record, nor on the layout.
GroundEstimate estimate_ground(const perception::GroundInput &scan) {
  const auto z     = scan.points().position_z(); // contiguous floats in PointCloud.columns
  const auto valid = scan.points().valid();
  GroundEstimate ground;
  for (std::size_t i = 0; i < scan.points().size(); ++i)
    if (valid[i])
      ground.add(z[i]);
  ground.stamp_ns = scan.stamp();
  return ground;
}

int main() {
  auto ports = two_apps::ground_filter::open(); // joins as uid 1202; checks layout and integrity
  for (;;) {
    if (auto scan = ports.ground_input.wait_for(100ms)) // a validated snapshot of 3 fields
      publish(estimate_ground(*scan));
    else if (ports.ground_input.stale()) // older than 150 ms, or scans skipped
      degrade();
  }
}
