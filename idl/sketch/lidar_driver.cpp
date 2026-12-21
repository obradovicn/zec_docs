// Sketch, not compiled: lidar_driver's code against what zidl would generate from
// deploy/two_apps.lua. The ports and the runtime types of the views do not exist yet.
#include "gen/two_apps/lidar_driver.ports.hpp" // the topic's Config, the TopicServer, the slot table
#include "gen/two_apps/views.hpp"              // ScanWriter, HealthWriter

// Stage 1: writes stamp, frame and points, and cannot touch anything else.
void assemble_scan(perception::ScanWriter scan, const Firings &firings) {
  scan.stamp(firings.stamp_ns);
  scan.frame("lidar_front");
  auto points = scan.points();
  points.resize(firings.count); // at most 131072: the model's maximum
  auto z = points.position_z(); // a column of floats
  for (std::size_t i = 0; i < firings.count; ++i)
    z[i] = firings.range_m[i] * firings.elevation_sin[i];
  // ... position_x, position_y, intensity, ring and valid alike
}

// Stage 2, on the same loan: reads ring and valid, writes blocked and quality.
void check_health(perception::HealthWriter health) {
  const auto ring  = health.points().ring();
  const auto valid = health.points().valid();
  health.blocked() = blocked_share_per_laser(ring, valid);
  health.quality(self_test_done() ? std::optional<float>(echo_ratio(valid)) : std::nullopt);
}

int main() {
  auto ports = two_apps::lidar_driver::open(); // creates the topic's objects; admits uid 1202 to slot 0
  for (;;) {
    const Firings firings = read_sensor(); // one scan: 128 lasers x 1024 azimuth steps
    auto          loan    = ports.scan_writer.loan();
    if (!loan)
      continue; // cannot happen: the pool is the isolation minimum
    assemble_scan(perception::ScanWriter(loan), firings);
    check_health(perception::HealthWriter(loan));
    ports.scan_writer.publish(std::move(loan)); // the newest offer for slot 0; wakes the filter
  }
}
