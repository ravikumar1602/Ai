import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import 'voice_bridge.dart';

class JarvisSocket {
  static const _storage = FlutterSecureStorage();
  static const _deviceIdKey = "jarvis_device_id";
  static const _accessTokenKey = "jarvis_access_token";

  WebSocketChannel? _channel;
  StreamSubscription? _subscription;
  final StreamController<Map<String, dynamic>> _controller =
      StreamController<Map<String, dynamic>>.broadcast();
  final JarvisVoiceBridge _voiceBridge = JarvisVoiceBridge();

  Uri _cameraBaseUri = Uri.parse("http://localhost:8766");
  Map<String, dynamic>? _lastMessage;
  bool _isRecording = false;
  String? _deviceId;
  String? _accessToken;

  String get serverHost =>
      _cameraBaseUri.host.isEmpty ? "localhost" : _cameraBaseUri.host;
  Map<String, dynamic>? get lastMessage => _lastMessage;
  bool get isConnected => _channel != null;
  bool get isRecording => _isRecording;

  List<String> get cameraUrls => List<String>.generate(
        2,
        (index) => _mediaUri("/camera/$index").toString(),
      );

  List<String> get cameraSnapshotUrls => List<String>.generate(
        2,
        (index) => _mediaUri("/camera/$index/snapshot").toString(),
      );

  Future<void> connect(String endpoint, {String pairingCode = ""}) async {
    final rawEndpoint = endpoint.trim();

    if (rawEndpoint.isEmpty) {
      throw Exception("Enter the JARVIS server IP or domain");
    }

    await _loadStoredCredentials();
    await disconnect();

    try {
      await _attemptConnect(rawEndpoint, pairingCode: pairingCode.trim());
    } catch (error) {
      final message = error.toString();

      final canRetryWithPairing =
          _accessToken != null && pairingCode.trim().isNotEmpty;
      final tokenFailed = message.contains("Access token") ||
          message.contains("Invalid token") ||
          message.contains("token");

      if (!canRetryWithPairing || !tokenFailed) {
        rethrow;
      }

      await _clearStoredToken();
      await disconnect();
      await _attemptConnect(
        rawEndpoint,
        pairingCode: pairingCode.trim(),
        useStoredToken: false,
      );
    }
  }

  Future<void> _attemptConnect(
    String endpoint, {
    required String pairingCode,
    bool useStoredToken = true,
  }) async {
    final target = _resolveTarget(endpoint);
    _cameraBaseUri = target.cameraBaseUri;
    _channel = WebSocketChannel.connect(
      target.websocketUri,
    );

    _subscription = _channel!.stream.listen(
      (event) {
        final message = _parseMessage(event);
        _lastMessage = message;
        _controller.add(message);
        unawaited(_handleIncomingAudio(message));
      },
      onError: (error) => _controller.addError(error),
      onDone: () {
        _channel = null;
        _subscription = null;
      },
    );

    final readyMessage = _controller.stream.first.timeout(
      const Duration(seconds: 5),
      onTimeout: () => throw TimeoutException("Server did not respond in time"),
    );

    final deviceId =
        _deviceId ?? "mobile_${DateTime.now().millisecondsSinceEpoch}";
    final token = useStoredToken ? _accessToken : null;

    _channel!.sink.add(
      jsonEncode({
        if (token != null) "token": token,
        if (token == null) "type": "hello",
        "device_id": deviceId,
        if (token == null) "pairing_code": pairingCode,
      }),
    );

    final message = await readyMessage;
    _lastMessage = message;

    if (message["type"] != "connected") {
      final error = message["error"]?.toString() ?? "Unable to connect";
      throw Exception(error);
    }

    _deviceId = deviceId;

    final serverToken = message["token"]?.toString();
    if (serverToken != null && serverToken.isNotEmpty) {
      _accessToken = serverToken;
      await _persistCredentials(deviceId, serverToken);
    } else if (_accessToken != null) {
      await _persistCredentials(deviceId, _accessToken!);
    }

    await _voiceBridge.initialize();
  }

  void sendCommand(String text) {
    _channel?.sink.add(jsonEncode({"type": "text", "content": text}));
  }

  void requestStatus() {
    _channel?.sink.add(jsonEncode({"type": "status"}));
  }

  void requestAlerts() {
    _channel?.sink.add(jsonEncode({"type": "alerts"}));
  }

  Future<void> startVoiceCommand() async {
    await _voiceBridge.startRecording();
    _isRecording = true;
  }

  Future<void> stopVoiceCommand() async {
    try {
      final audioBase64 = await _voiceBridge.stopRecordingAsBase64();
      _channel?.sink.add(
        jsonEncode({
          "type": "voice",
          "audio_base64": audioBase64,
        }),
      );
    } finally {
      _isRecording = false;
    }
  }

  Future<void> disconnect() async {
    await _subscription?.cancel();
    _subscription = null;
    await _channel?.sink.close();
    _channel = null;
    _isRecording = false;
    await _voiceBridge.dispose();
  }

  Stream<Map<String, dynamic>> get stream => _controller.stream;

  String mediaUrl(String path) {
    return _mediaUri(path).toString();
  }

  String alertImageUrl(String filename) {
    return mediaUrl("/alerts/${Uri.encodeComponent(filename)}");
  }

  Uri _mediaUri(String path) {
    final normalizedPath = path.startsWith("/") ? path : "/$path";
    final baseUri = _cameraBaseUri.resolve(normalizedPath);
    final token = _accessToken;

    if (token == null || token.isEmpty) {
      return baseUri;
    }

    final queryParameters = Map<String, String>.from(baseUri.queryParameters);
    queryParameters["token"] = token;

    return baseUri.replace(queryParameters: queryParameters);
  }

  Future<void> _loadStoredCredentials() async {
    _deviceId ??= await _storage.read(key: _deviceIdKey);
    _accessToken ??= await _storage.read(key: _accessTokenKey);
  }

  Future<void> _persistCredentials(String deviceId, String token) async {
    await _storage.write(key: _deviceIdKey, value: deviceId);
    await _storage.write(key: _accessTokenKey, value: token);
  }

  Future<void> _clearStoredToken() async {
    _accessToken = null;
    await _storage.delete(key: _accessTokenKey);
  }

  Map<String, dynamic> _parseMessage(dynamic event) {
    if (event is Map<String, dynamic>) {
      return event;
    }

    if (event is String) {
      final decoded = jsonDecode(event);
      if (decoded is Map<String, dynamic>) {
        return decoded;
      }
    }

    return {"raw": event.toString()};
  }

  Future<void> _handleIncomingAudio(Map<String, dynamic> message) async {
    final encodedAudio = message["audio_base64"];
    final audioCodec = message["audio_codec"];

    if (encodedAudio is! String || audioCodec is! String) {
      return;
    }

    final audioBytes = Uint8List.fromList(base64Decode(encodedAudio));
    await _voiceBridge.playAudio(
      audioBytes: audioBytes,
      codec: audioCodec,
    );
  }

  _ConnectionTarget _resolveTarget(String input) {
    if (input.startsWith("ws://") || input.startsWith("wss://")) {
      final websocketUri = Uri.parse(input);
      final normalizedWebsocketUri =
          websocketUri.path.isEmpty || websocketUri.path == "/"
              ? websocketUri.replace(
                  path: "/ws",
                  port: websocketUri.hasPort ? websocketUri.port : 8765,
                )
              : websocketUri;

      final httpScheme = websocketUri.scheme == "wss" ? "https" : "http";
      final cameraBaseUri = Uri(
        scheme: httpScheme,
        host: websocketUri.host,
        port: 8766,
        path: "/",
      );

      return _ConnectionTarget(
        websocketUri: normalizedWebsocketUri,
        cameraBaseUri: cameraBaseUri,
      );
    }

    if (input.startsWith("http://") || input.startsWith("https://")) {
      final httpUri = Uri.parse(input);
      final websocketScheme = httpUri.scheme == "https" ? "wss" : "ws";
      final websocketUri = Uri(
        scheme: websocketScheme,
        host: httpUri.host,
        port: httpUri.hasPort ? httpUri.port : 8765,
        path: "/ws",
      );

      final cameraBaseUri = Uri(
        scheme: httpUri.scheme,
        host: httpUri.host,
        port: 8766,
        path: "/",
      );

      return _ConnectionTarget(
        websocketUri: websocketUri,
        cameraBaseUri: cameraBaseUri,
      );
    }

    return _ConnectionTarget(
      websocketUri: Uri.parse("ws://$input:8765/ws"),
      cameraBaseUri: Uri.parse("http://$input:8766/"),
    );
  }
}

class _ConnectionTarget {
  const _ConnectionTarget({
    required this.websocketUri,
    required this.cameraBaseUri,
  });

  final Uri websocketUri;
  final Uri cameraBaseUri;
}
