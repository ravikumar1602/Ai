import 'package:flutter/material.dart';

import '../websocket_service.dart';
import '../widgets/camera_feed_controller.dart';
import '../widgets/camera_feed_view.dart';
import 'camera_viewer_screen.dart';

class CameraScreen extends StatefulWidget {
  const CameraScreen(this.socket, {super.key});

  final JarvisSocket socket;

  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen> {
  late final List<CameraFeedController> _controllers;

  @override
  void initState() {
    super.initState();
    _controllers = List<CameraFeedController>.generate(
      widget.socket.cameraUrls.length,
      (_) => CameraFeedController(),
    );
  }

  @override
  void dispose() {
    for (final controller in _controllers) {
      controller.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final streamUrls = widget.socket.cameraUrls;
    final snapshotUrls = widget.socket.cameraSnapshotUrls;

    return Scaffold(
      appBar: AppBar(title: const Text("Cameras")),
      body: ListView.separated(
        padding: const EdgeInsets.all(16),
        itemCount: streamUrls.length,
        separatorBuilder: (_, __) => const SizedBox(height: 16),
        itemBuilder: (_, i) {
          return Card(
            clipBehavior: Clip.antiAlias,
            child: InkWell(
              onTap: () {
                Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (_) => CameraViewerScreen(
                      controllers: _controllers,
                      initialIndex: i,
                    ),
                  ),
                );
              },
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
                    child: Text(
                      "Camera ${i + 1}",
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  ),
                  AspectRatio(
                    aspectRatio: 16 / 9,
                    child: CameraFeedView(
                      controller: _controllers[i],
                      streamUrl: streamUrls[i],
                      snapshotUrl: snapshotUrls[i],
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 8, 16, 4),
                    child: Text(
                      "Tap to open controls",
                      style: Theme.of(context).textTheme.labelLarge,
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                    child: Text(
                      streamUrls[i],
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}
