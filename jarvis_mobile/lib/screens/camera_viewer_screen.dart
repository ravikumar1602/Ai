import 'package:flutter/material.dart';

import '../widgets/camera_feed_controller.dart';

class CameraViewerScreen extends StatefulWidget {
  const CameraViewerScreen({
    required this.controllers,
    required this.initialIndex,
    super.key,
  });

  final List<CameraFeedController> controllers;
  final int initialIndex;

  @override
  State<CameraViewerScreen> createState() => _CameraViewerScreenState();
}

class _CameraViewerScreenState extends State<CameraViewerScreen> {
  late int _currentIndex;
  late final TransformationController _transformationController;

  CameraFeedController get _activeController => widget.controllers[_currentIndex];

  @override
  void initState() {
    super.initState();
    _currentIndex = widget.initialIndex;
    _transformationController = TransformationController();
  }

  @override
  void dispose() {
    for (final controller in widget.controllers) {
      controller.playLive();
    }
    _transformationController.dispose();
    super.dispose();
  }

  void _switchCamera(int nextIndex) {
    if (nextIndex < 0 || nextIndex >= widget.controllers.length) {
      return;
    }

    _resetZoom();
    setState(() {
      _currentIndex = nextIndex;
    });
  }

  void _zoomBy(double scaleDelta) {
    final currentScale = _transformationController.value.getMaxScaleOnAxis();
    final targetScale = (currentScale * scaleDelta).clamp(1.0, 4.0);
    _transformationController.value = Matrix4.identity()..scale(targetScale);
  }

  void _resetZoom() {
    _transformationController.value = Matrix4.identity();
  }

  String _frameStatus() {
    final capturedAt = _activeController.displayedFrameAt;
    if (capturedAt == null) {
      return _activeController.isLive
          ? "Live feed connecting..."
          : "Paused frame unavailable";
    }

    final timeLabel =
        "${capturedAt.hour.toString().padLeft(2, "0")}:${capturedAt.minute.toString().padLeft(2, "0")}:${capturedAt.second.toString().padLeft(2, "0")}";

    return _activeController.isLive
        ? "Live | $timeLabel"
        : "Paused | $timeLabel";
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _activeController,
      builder: (context, _) {
        final frameBytes = _activeController.displayedFrame;

        return Scaffold(
          appBar: AppBar(
            title: Text("Camera ${_currentIndex + 1} Controls"),
          ),
          body: Column(
            children: [
              Expanded(
                child: Container(
                  color: Colors.black,
                  width: double.infinity,
                  child: frameBytes == null
                      ? Center(
                          child: Padding(
                            padding: const EdgeInsets.all(24),
                            child: Text(
                              _activeController.errorMessage ??
                                  "Waiting for camera frames...",
                              textAlign: TextAlign.center,
                              style: Theme.of(context)
                                  .textTheme
                                  .bodyLarge
                                  ?.copyWith(color: Colors.white),
                            ),
                          ),
                        )
                      : InteractiveViewer(
                          transformationController: _transformationController,
                          minScale: 1,
                          maxScale: 4,
                          child: Center(
                            child: Image.memory(
                              frameBytes,
                              fit: BoxFit.contain,
                              gaplessPlayback: true,
                            ),
                          ),
                        ),
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        _frameStatus(),
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                    ),
                    Text(
                      _activeController.isLive ? "LIVE" : "BUFFER",
                      style: Theme.of(context).textTheme.labelLarge,
                    ),
                  ],
                ),
              ),
              if (_activeController.historyLength > 1)
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  child: Slider(
                    value: _activeController.seekValue,
                    onChanged: (value) {
                      _activeController.seekToFraction(value);
                    },
                  ),
                ),
              Padding(
                padding: const EdgeInsets.fromLTRB(12, 0, 12, 20),
                child: Wrap(
                  alignment: WrapAlignment.center,
                  spacing: 10,
                  runSpacing: 10,
                  children: [
                    FilledButton.tonalIcon(
                      onPressed: _currentIndex > 0
                          ? () => _switchCamera(_currentIndex - 1)
                          : null,
                      icon: const Icon(Icons.skip_previous),
                      label: const Text("Prev Cam"),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: _activeController.canStepBackward
                          ? _activeController.stepBackward
                          : null,
                      icon: const Icon(Icons.fast_rewind),
                      label: const Text("Previous"),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: _activeController.isLive
                          ? _activeController.pauseAtCurrentFrame
                          : _activeController.playLive,
                      icon: Icon(
                        _activeController.isLive
                            ? Icons.pause_circle
                            : Icons.play_circle,
                      ),
                      label: Text(_activeController.isLive ? "Pause" : "Play"),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: _activeController.canStepForward
                          ? _activeController.stepForward
                          : null,
                      icon: const Icon(Icons.fast_forward),
                      label: const Text("Next"),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: () => _zoomBy(1.2),
                      icon: const Icon(Icons.zoom_in),
                      label: const Text("Zoom In"),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: () => _zoomBy(0.85),
                      icon: const Icon(Icons.zoom_out),
                      label: const Text("Zoom Out"),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: _resetZoom,
                      icon: const Icon(Icons.center_focus_strong),
                      label: const Text("Reset"),
                    ),
                    FilledButton.tonalIcon(
                      onPressed: _currentIndex < widget.controllers.length - 1
                          ? () => _switchCamera(_currentIndex + 1)
                          : null,
                      icon: const Icon(Icons.skip_next),
                      label: const Text("Next Cam"),
                    ),
                  ],
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
