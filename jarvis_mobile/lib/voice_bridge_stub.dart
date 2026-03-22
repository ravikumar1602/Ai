import 'dart:typed_data';

class JarvisVoiceBridge {
  Future<void> initialize() async {}

  Future<bool> ensureMicrophonePermission() async => false;

  Future<void> startRecording() async {
    throw UnsupportedError("Voice recording is not supported on this platform.");
  }

  Future<String> stopRecordingAsBase64() async {
    throw UnsupportedError("Voice recording is not supported on this platform.");
  }

  Future<void> playAudio({
    required Uint8List audioBytes,
    required String codec,
  }) async {}

  Future<void> dispose() async {}
}
