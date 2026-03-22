import 'package:flutter/material.dart';

import 'camera_feed_controller.dart';

class CameraFeedView extends StatelessWidget {
  const CameraFeedView({
    required this.controller,
    required this.streamUrl,
    required this.snapshotUrl,
    super.key,
  });

  final CameraFeedController controller;
  final String streamUrl;
  final String snapshotUrl;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Text(
          "Camera feed is not supported on this platform.",
          textAlign: TextAlign.center,
          style: Theme.of(context).textTheme.bodyMedium,
        ),
      ),
    );
  }
}
