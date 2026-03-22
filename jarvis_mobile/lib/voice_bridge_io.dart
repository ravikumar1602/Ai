import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/services.dart';
import 'package:flutter_sound/flutter_sound.dart';
import 'package:path_provider/path_provider.dart';

class JarvisVoiceBridge {
  static const MethodChannel _permissionChannel =
      MethodChannel("jarvis_mobile/permissions");

  final FlutterSoundRecorder _recorder = FlutterSoundRecorder();
  final FlutterSoundPlayer _player = FlutterSoundPlayer();

  bool _initialized = false;
  bool _recording = false;
  String? _recordingPath;

  Future<void> initialize() async {
    if (_initialized) {
      return;
    }

    await _recorder.openRecorder();
    await _player.openPlayer();
    _initialized = true;
  }

  Future<bool> ensureMicrophonePermission() async {
    if (!Platform.isAndroid) {
      return true;
    }

    try {
      return await _permissionChannel
              .invokeMethod<bool>("requestMicrophone") ??
          false;
    } on MissingPluginException {
      return true;
    } on PlatformException {
      return false;
    }
  }

  Future<void> startRecording() async {
    await initialize();

    final hasPermission = await ensureMicrophonePermission();
    if (!hasPermission) {
      throw Exception("Microphone permission denied");
    }

    if (_player.isPlaying) {
      await _player.stopPlayer();
    }

    final directory = await getTemporaryDirectory();
    _recordingPath = "${directory.path}${Platform.pathSeparator}jarvis_command.wav";

    await _recorder.startRecorder(
      toFile: _recordingPath,
      codec: Codec.pcm16WAV,
      sampleRate: 16000,
      numChannels: 1,
    );

    _recording = true;
  }

  Future<String> stopRecordingAsBase64() async {
    if (!_recording) {
      throw Exception("Voice recording is not active");
    }

    final recordedPath = await _recorder.stopRecorder();
    _recording = false;

    final path = recordedPath ?? _recordingPath;
    if (path == null) {
      throw Exception("Unable to locate recorded audio");
    }

    final audioFile = File(path);
    final audioBytes = await audioFile.readAsBytes();
    if (await audioFile.exists()) {
      await audioFile.delete();
    }
    return base64Encode(audioBytes);
  }

  Future<void> playAudio({
    required Uint8List audioBytes,
    required String codec,
  }) async {
    await initialize();

    if (_player.isPlaying) {
      await _player.stopPlayer();
    }

    await _player.startPlayer(
      fromDataBuffer: audioBytes,
      codec: _mapCodec(codec),
    );
  }

  Codec _mapCodec(String codec) {
    switch (codec.toLowerCase()) {
      case "wav":
        return Codec.pcm16WAV;
      case "mp3":
        return Codec.mp3;
      default:
        return Codec.pcm16WAV;
    }
  }

  Future<void> dispose() async {
    if (_recording) {
      await _recorder.stopRecorder();
      _recording = false;
    }

    if (_player.isPlaying) {
      await _player.stopPlayer();
    }

    if (_initialized) {
      await _recorder.closeRecorder();
      await _player.closePlayer();
      _initialized = false;
    }
  }
}
