Race condition issue
====================

The simulator publishes every lidar scan under the same Redis knowledge
key. If it sends a second scan before Control reads the first, the
second scan overwrites the first. In a test, a clear scan followed by
an occluded scan produced two notifications that both returned the
occluded scan. The bridge also reuses one key.

Give each scan its own key and include that key in its notification.

* **rpclpy** should store each scan separately, expire old records,
  and report when a referenced record has expired.
* **RoboTransform** should generate publishers that send the unique key
  and receivers that read the key from the notification.
* **TurtleBot Validation** should update the native simulator publisher
  and bridge, pin the updated packages, and regenerate the app.

Test by sending a clear scan and an occluded scan back to back. After
both are sent, verify that each notification still returns its own
scan. The RoboChart model stays read-only and the scan data stays
unchanged.
