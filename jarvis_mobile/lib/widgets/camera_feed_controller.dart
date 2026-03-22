import 'dart:typed_data';

import 'package:flutter/foundation.dart';

class CameraFrameSnapshot {
  const CameraFrameSnapshot({
    required this.bytes,
    required this.capturedAt,
  });

  final Uint8List bytes;
  final DateTime capturedAt;
}

class CameraFeedController extends ChangeNotifier {
  CameraFeedController({
    this.maxHistoryFrames = 90,
    this.historyFrameSpacing = const Duration(milliseconds: 80),
  });

  final int maxHistoryFrames;
  final Duration historyFrameSpacing;

  final List<CameraFrameSnapshot> _history = <CameraFrameSnapshot>[];
  DateTime? _lastStoredAt;
  Uint8List? _latestFrame;
  DateTime? _latestFrameAt;
  String? _errorMessage;
  int? _selectedHistoryIndex;

  Uint8List? get displayedFrame {
    if (_selectedHistoryIndex != null &&
        _selectedHistoryIndex! >= 0 &&
        _selectedHistoryIndex! < _history.length) {
      return _history[_selectedHistoryIndex!].bytes;
    }

    return _latestFrame;
  }

  DateTime? get displayedFrameAt {
    if (_selectedHistoryIndex != null &&
        _selectedHistoryIndex! >= 0 &&
        _selectedHistoryIndex! < _history.length) {
      return _history[_selectedHistoryIndex!].capturedAt;
    }

    return _latestFrameAt;
  }

  String? get errorMessage => _errorMessage;
  bool get isPaused => _selectedHistoryIndex != null;
  bool get isLive => !isPaused;
  int get historyLength => _history.length;
  bool get hasFrame => displayedFrame != null;

  bool get canStepBackward {
    if (_history.length < 2) {
      return false;
    }

    final currentIndex = _selectedHistoryIndex ?? (_history.length - 1);
    return currentIndex > 0;
  }

  bool get canStepForward {
    if (_selectedHistoryIndex == null || _history.length < 2) {
      return false;
    }

    return _selectedHistoryIndex! < _history.length - 1;
  }

  double get seekValue {
    if (_history.length < 2) {
      return 1;
    }

    final currentIndex = _selectedHistoryIndex ?? (_history.length - 1);
    return currentIndex / (_history.length - 1);
  }

  void pushFrame(Uint8List frame, {DateTime? capturedAt}) {
    final now = capturedAt ?? DateTime.now();

    _latestFrame = frame;
    _latestFrameAt = now;
    _errorMessage = null;

    if (_lastStoredAt == null ||
        now.difference(_lastStoredAt!) >= historyFrameSpacing) {
      _history.add(
        CameraFrameSnapshot(
          bytes: Uint8List.fromList(frame),
          capturedAt: now,
        ),
      );
      _lastStoredAt = now;

      final overflow = _history.length - maxHistoryFrames;
      if (overflow > 0) {
        _history.removeRange(0, overflow);
        if (_selectedHistoryIndex != null) {
          _selectedHistoryIndex = (_selectedHistoryIndex! - overflow).clamp(
            0,
            _history.isEmpty ? 0 : _history.length - 1,
          );
        }
      }
    }

    notifyListeners();
  }

  void setError(String? message) {
    _errorMessage = message;
    notifyListeners();
  }

  void pauseAtCurrentFrame() {
    if (_history.isEmpty) {
      return;
    }

    _selectedHistoryIndex ??= _history.length - 1;
    notifyListeners();
  }

  void playLive() {
    if (_selectedHistoryIndex == null) {
      return;
    }

    _selectedHistoryIndex = null;
    notifyListeners();
  }

  void stepBackward() {
    if (_history.isEmpty) {
      return;
    }

    final currentIndex = _selectedHistoryIndex ?? (_history.length - 1);
    final nextIndex = (currentIndex - 1).clamp(0, _history.length - 1);
    _selectedHistoryIndex = nextIndex;
    notifyListeners();
  }

  void stepForward() {
    if (_history.isEmpty || _selectedHistoryIndex == null) {
      return;
    }

    final nextIndex =
        (_selectedHistoryIndex! + 1).clamp(0, _history.length - 1);
    _selectedHistoryIndex = nextIndex;
    notifyListeners();
  }

  void seekToFraction(double value) {
    if (_history.isEmpty) {
      return;
    }

    final clampedValue = value.clamp(0, 1);
    final nextIndex = (clampedValue * (_history.length - 1)).round();
    _selectedHistoryIndex = nextIndex;
    notifyListeners();
  }
}
