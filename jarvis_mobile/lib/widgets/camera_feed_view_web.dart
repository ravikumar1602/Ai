import 'dart:async';

import 'package:flutter/material.dart';

import 'camera_feed_controller.dart';

class CameraFeedView extends StatefulWidget {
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
  State<CameraFeedView> createState() => _CameraFeedViewState();
}

class _CameraFeedViewState extends State<CameraFeedView> {
  Timer? _refreshTimer;
  int _refreshTick = 0;

  @override
  void initState() {
    super.initState();
    _refreshTimer = Timer.periodic(const Duration(milliseconds: 250), (_) {
      if (!mounted) {
        return;
      }

      setState(() {
        _refreshTick++;
      });
    });
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final imageUrl = "${widget.snapshotUrl}?ts=$_refreshTick";

    return Image.network(
      imageUrl,
      fit: BoxFit.cover,
      gaplessPlayback: true,
      frameBuilder: (context, child, frame, wasSynchronouslyLoaded) {
        if (frame != null || wasSynchronouslyLoaded) {
          widget.controller.setError(null);
        }
        return child;
      },
      errorBuilder: (_, __, ___) {
        widget.controller.setError("Live feed unavailable");
        return Center(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Text(
              "Live feed unavailable.\nCheck camera, server, or network path.",
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ),
        );
      },
    );
  }
}
