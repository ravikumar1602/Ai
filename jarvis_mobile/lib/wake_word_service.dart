import 'dart:async';

import 'package:speech_to_text/speech_recognition_error.dart';
import 'package:speech_to_text/speech_recognition_result.dart';
import 'package:speech_to_text/speech_to_text.dart';

class JarvisWakeWordService {
  final SpeechToText _speech = SpeechToText();

  bool _initialized = false;
  bool _wakeModeEnabled = false;
  Timer? _restartTimer;
  void Function()? _onWakeWord;
  void Function(String status)? _onStatus;
  void Function(String error)? _onError;

  bool get isWakeModeEnabled => _wakeModeEnabled;

  Future<void> start({
    required void Function() onWakeWord,
    void Function(String status)? onStatus,
    void Function(String error)? onError,
  }) async {
    _onWakeWord = onWakeWord;
    _onStatus = onStatus;
    _onError = onError;

    if (!_initialized) {
      final available = await _speech.initialize(
        onStatus: _handleStatus,
        onError: _handleError,
        debugLogging: false,
      );

      if (!available) {
        throw Exception("Wake word listening is unavailable on this phone.");
      }

      _initialized = true;
    }

    _wakeModeEnabled = true;
    await _startListenCycle();
  }

  Future<void> stop({bool disableFeature = true}) async {
    _restartTimer?.cancel();
    _restartTimer = null;

    if (disableFeature) {
      _wakeModeEnabled = false;
    }

    if (_speech.isListening) {
      await _speech.stop();
    }
  }

  Future<void> dispose() async {
    await stop();
    if (_initialized) {
      await _speech.cancel();
      _initialized = false;
    }
  }

  Future<void> _startListenCycle() async {
    if (!_wakeModeEnabled) {
      return;
    }

    _restartTimer?.cancel();

    if (_speech.isListening) {
      await _speech.stop();
    }

    await _speech.listen(
      onResult: _handleResult,
      listenFor: const Duration(seconds: 4),
      pauseFor: const Duration(seconds: 2),
      partialResults: true,
      cancelOnError: false,
    );
  }

  void _handleResult(SpeechRecognitionResult result) {
    if (!_wakeModeEnabled) {
      return;
    }

    final words = result.recognizedWords.toLowerCase();
    if (!_containsWakeWord(words)) {
      return;
    }

    _wakeModeEnabled = false;
    _restartTimer?.cancel();
    unawaited(_speech.stop());
    _onWakeWord?.call();
  }

  void _handleStatus(String status) {
    _onStatus?.call(status);

    if (!_wakeModeEnabled) {
      return;
    }

    final normalized = status.toLowerCase();
    if (normalized == "done" || normalized == "notlistening") {
      _scheduleRestart();
    }
  }

  void _handleError(SpeechRecognitionError error) {
    if (!_wakeModeEnabled) {
      return;
    }

    _onError?.call(error.errorMsg);
    _scheduleRestart(const Duration(seconds: 1));
  }

  void _scheduleRestart([Duration delay = const Duration(milliseconds: 350)]) {
    _restartTimer?.cancel();
    _restartTimer = Timer(delay, () {
      if (!_wakeModeEnabled) {
        return;
      }

      unawaited(_startListenCycle());
    });
  }

  bool _containsWakeWord(String phrase) {
    const wakeWords = [
      "jarvis",
      "jervis",
      "jarvish",
      "jarvies",
    ];

    for (final wakeWord in wakeWords) {
      if (phrase.contains(wakeWord)) {
        return true;
      }
    }

    return false;
  }
}
