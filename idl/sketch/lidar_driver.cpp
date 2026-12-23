// Sketch, not compiled: lidar_driver's code against what zidl would generate from
// deploy/two_apps.lua. The io object and the runtime types of the views do not exist yet.
#include "gen/two_apps/lidar_driver.io.hpp" // the topic's Config, the TopicServer, the slot table
#include "gen/two_apps/views.hpp"           // ScanWriter

// Writes stamp, frame and points.
void assemble_scan(perception::ScanWriter &scan, const Firings &firings) {
  scan.stamp(firings.stamp_ns);
  scan.frame("lidar_front");
  auto points = scan.points();
  points.resize(firings.count); // at most 131072: the model's maximum
  auto z = points.position_z(); // a column of floats
  for (std::size_t i = 0; i < firings.count; ++i)
    z[i] = firings.range_m[i] * firings.elevation_sin[i];
  // ... position_x, position_y, intensity, ring and valid alike
}

// Reads ring and valid of the same scan, and writes blocked and quality.
void check_health(perception::ScanWriter &scan) {
  const auto ring  = scan.points().ring();
  const auto valid = scan.points().valid();
  scan.blocked() = blocked_share_per_laser(ring, valid);
  scan.quality(self_test_done() ? std::optional<float>(echo_ratio(valid)) : std::nullopt);
}

int main() {
  auto io = two_apps::lidar_driver::open(); // creates the topic's objects; admits uid 1202, slot 0
  for (;;) {
    const Firings firings = read_sensor(); // one scan: 128 lasers x 1024 azimuth steps
    auto          loan    = io.scan_writer.loan(); // one loan at a time: kWorking 1
    if (!loan)
      continue; // cannot happen: the pool is the isolation minimum
    perception::ScanWriter scan(loan);
    assemble_scan(scan, firings);
    check_health(scan); // now every field is written: loan() does not clear a buffer
    io.scan_writer.publish(std::move(loan)); // the newest offer for slot 0; wakes the filter
  }
}
