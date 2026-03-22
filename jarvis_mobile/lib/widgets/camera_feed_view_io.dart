import 'dart:async';
import 'dart:io';
import 'dart:typed_data';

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
  HttpClient? _client;
  HttpClientRequest? _request;
  HttpClientResponse? _response;
  StreamSubscription<List<int>>? _subscription;
  Timer? _reconnectTimer;
  List<int> _buffer = <int>[];
  DateTime? _lastFrameAt;

  @override
  void initState() {
    super.initState();
    unawaited(_connect());
  }

  @override
  void didUpdateWidget(covariant CameraFeedView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.streamUrl != widget.streamUrl) {
      unawaited(_restart());
    }
  }

  Future<void> _connect() async {
    await _disposeConnection();

    try {
      _client = HttpClient()..connectionTimeout = const Duration(seconds: 5);
      final uri = Uri.parse(widget.streamUrl);
      _request = await _client!.getUrl(uri);
      _request!.headers.set(HttpHeaders.cacheControlHeader, "no-cache");
      _response = await _request!.close();

      if (_response!.statusCode != HttpStatus.ok) {
        throw HttpException(
          "HTTP ${_response!.statusCode}",
          uri: uri,
        );
      }

      if (!mounted) {
        return;
      }

      widget.controller.setError(null);

      _subscription = _response!.listen(
        _handleChunk,
        onError: (_) => _scheduleReconnect("Camera stream interrupted"),
        onDone: () => _scheduleReconnect("Camera stream closed"),
        cancelOnError: true,
      );
    } catch (_) {
      _scheduleReconnect("Unable to reach live camera feed");
    }
  }

  Future<void> _restart() async {
    await _disposeConnection();
    if (mounted) {
      _connect();
    }
  }

  void _handleChunk(List<int> chunk) {
    _buffer.addAll(chunk);

    while (true) {
      final start = _indexOfMarker(_buffer, 0xFF, 0xD8);
      if (start < 0) {
        if (_buffer.length > 1024 * 1024) {
          _buffer = _buffer.sublist(_buffer.length - 2);
        }
        return;
      }

      final end = _indexOfMarker(_buffer, 0xFF, 0xD9, start + 2);
      if (end < 0) {
        if (start > 0) {
          _buffer = _buffer.sublist(start);
        }
        return;
      }

      final frame = Uint8List.fromList(_buffer.sublist(start, end + 2));
      _buffer = _buffer.sublist(end + 2);
      _publishFrame(frame);
    }
  }

  int _indexOfMarker(List<int> buffer, int first, int second, [int start = 0]) {
    for (var i = start; i < buffer.length - 1; i++) {
      if (buffer[i] == first && buffer[i + 1] == second) {
        return i;
      }
    }

    return -1;
  }

  void _publishFrame(Uint8List frame) {
    final now = DateTime.now();
    if (_lastFrameAt != null &&
        now.difference(_lastFrameAt!) < const Duration(milliseconds: 40)) {
      return;
    }

    _lastFrameAt = now;
    widget.controller.pushFrame(frame, capturedAt: now);
  }

  void _scheduleReconnect(String message) {
    widget.controller.setError(message);

    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(const Duration(seconds: 1), () {
      unawaited(_connect());
    });
  }

  Future<void> _disposeConnection() async {
    _reconnectTimer?.cancel();
    _reconnectTimer = null;
    await _subscription?.cancel();
    _subscription = null;
    _request = null;
    _response = null;
    _client?.close(force: true);
    _client = null;
    _buffer = <int>[];
  }

  @override
  void dispose() {
    unawaited(_disposeConnection());
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final frameBytes = widget.controller.displayedFrame;
        if (frameBytes != null) {
          return Image.memory(
            frameBytes,
            fit: BoxFit.cover,
            gaplessPlayback: true,
          );
        }

        return Center(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const CircularProgressIndicator(),
                const SizedBox(height: 12),
                Text(
                  widget.controller.errorMessage ??
                      "Connecting to camera stream...",
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
            ),
          ),
        );
      },
    );
  }
}
