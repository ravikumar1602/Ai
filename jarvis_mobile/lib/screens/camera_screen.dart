import 'package:flutter/material.dart';

import '../websocket_service.dart';
import '../widgets/camera_feed_view.dart';

class CameraScreen extends StatelessWidget {
  const CameraScreen(this.socket, {super.key});

  final JarvisSocket socket;

  @override
  Widget build(BuildContext context) {
    final streamUrls = socket.cameraUrls;
    final snapshotUrls = socket.cameraSnapshotUrls;

    return Scaffold(
      appBar: AppBar(title: const Text("Cameras")),
      body: ListView.separated(
        padding: const EdgeInsets.all(16),
        itemCount: streamUrls.length,
        separatorBuilder: (_, __) => const SizedBox(height: 16),
        itemBuilder: (_, i) {
          return Card(
            clipBehavior: Clip.antiAlias,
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
                    streamUrl: streamUrls[i],
                    snapshotUrl: snapshotUrls[i],
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
                  child: Text(
                    streamUrls[i],
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }
}
