// Sketch, not compiled: ground_filter's code against what zidl would generate from
// deploy/two_apps.lua. The io object, the runtime types of the views and partial snapshots do not
// exist yet.
#include "gen/two_apps/ground_filter.io.hpp" // the Config, the subscriber's options, the client,
                                             // the age monitor
#include "gen/two_apps/views.hpp"            // GroundInput

// The algorithm depends on its subscriber's view only: not on the record, the layout, or whether
// the subscriber copies. It reads the count once and every value once: in place, a fault in the
// driver could make values wrong, but could not make the loop run past a column.
GroundEstimate estimate_ground(const perception::GroundInput &scan) {
  const auto        z     = scan.points().position_z(); // contiguous floats in PointCloud.columns
  const auto        valid = scan.points().valid();
  const std::size_t n     = scan.points().size();
  GroundEstimate    ground;
  for (std::size_t i = 0; i < n; ++i)
    if (valid[i])
      ground.add(z[i]);
  ground.stamp_ns = scan.stamp();
  return ground;
}

int main() {
  auto io = two_apps::ground_filter::open(); // joins as uid 1202; checks layout and integrity
  for (;;) {
    // A validated snapshot of 3 fields: the connection states no snapshot, and B is above QM. With
    // snapshot = false on the connection (and a transport that seals) the same call reads in place.
    if (auto scan = io.ground_input.wait_for(100ms))
      publish(estimate_ground(*scan));
    else if (io.ground_input.stale()) // older than 150 ms, or scans skipped
      degrade();
  }
}
