import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../wake_word_service.dart';
import '../websocket_service.dart';
import '../widgets/arc_reactor.dart';
import '../widgets/waveform.dart';
import 'alerts_screen.dart';
import 'camera_screen.dart';
import 'setup_screen.dart';

class MainScreen extends StatefulWidget {
  const MainScreen(this.socket, {super.key});

  final JarvisSocket socket;

  @override
  State<MainScreen> createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  static const _autoConnectKey = "jarvis_auto_connect";

  final JarvisWakeWordService _wakeWordService = JarvisWakeWordService();
  final FlutterSecureStorage _storage = const FlutterSecureStorage();

  String response = "Awaiting command";
  StreamSubscription<Map<String, dynamic>>? _subscription;
  bool isRecording = false;
  bool isSendingVoice = false;
  bool isWakeModeEnabled = false;

  @override
  void initState() {
    super.initState();

    final initialMessage = widget.socket.lastMessage;
    if (initialMessage != null) {
      response = initialMessage["message"]?.toString() ??
          initialMessage["response"]?.toString() ??
          jsonEncode(initialMessage);
    } else if (widget.socket.isConnected) {
      response = "JARVIS link established";
    }

    _subscription = widget.socket.stream.listen((data) {
      if (data["type"]?.toString() == "alerts") {
        return;
      }

      if (!mounted) {
        return;
      }

      setState(() {
        final heardText = data["heard_text"]?.toString();
        final serverMessage = data["message"]?.toString();
        final serverResponse = data["response"]?.toString();

        response = heardText != null && serverResponse != null
            ? "Heard: $heardText\nJARVIS: $serverResponse"
            : serverMessage ?? serverResponse ?? jsonEncode(data);
      });
    });

    widget.socket.requestStatus();
    unawaited(_startWakeMode());
  }

  @override
  void dispose() {
    _subscription?.cancel();
    unawaited(_wakeWordService.dispose());
    super.dispose();
  }

  Future<void> toggleVoiceCommand() async {
    try {
      if (isRecording) {
        setState(() {
          isRecording = false;
          isSendingVoice = true;
          response = "Sending your voice command...";
        });

        await widget.socket.stopVoiceCommand();

        if (!mounted) {
          return;
        }

        setState(() {
          isSendingVoice = false;
        });

        await _resumeWakeModeIfEnabled();
      } else {
        await _pauseWakeModeForRecording();
        await widget.socket.startVoiceCommand();

        if (!mounted) {
          return;
        }

        setState(() {
          isRecording = true;
          response = "Listening from phone...";
        });
      }
    } catch (error) {
      if (!mounted) {
        return;
      }

      setState(() {
        isRecording = false;
        isSendingVoice = false;
        response =
            "Voice error: ${error.toString().replaceFirst("Exception: ", "")}";
      });
      await _resumeWakeModeIfEnabled();
    }
  }

  Future<void> _startWakeMode() async {
    try {
      await _wakeWordService.start(
        onWakeWord: _handleWakeWordDetected,
        onError: (error) {
          if (!mounted || !isWakeModeEnabled) {
            return;
          }

          setState(() {
            response = "Wake mode error: $error";
          });
        },
      );

      if (!mounted) {
        return;
      }

      setState(() {
        isWakeModeEnabled = true;
        response = "Wake mode active. Say 'Jarvis' to start talking.";
      });
    } catch (error) {
      if (!mounted) {
        return;
      }

      setState(() {
        isWakeModeEnabled = false;
        response =
            "Wake mode unavailable: ${error.toString().replaceFirst("Exception: ", "")}";
      });
    }
  }

  Future<void> _toggleWakeMode() async {
    if (isWakeModeEnabled) {
      await _wakeWordService.stop();

      if (!mounted) {
        return;
      }

      setState(() {
        isWakeModeEnabled = false;
        response = "Wake mode turned off.";
      });
      return;
    }

    await _startWakeMode();
  }

  Future<void> _pauseWakeModeForRecording() async {
    if (!isWakeModeEnabled) {
      return;
    }

    await _wakeWordService.stop(disableFeature: false);
  }

  Future<void> _resumeWakeModeIfEnabled() async {
    if (!isWakeModeEnabled || isRecording || isSendingVoice) {
      return;
    }

    await _wakeWordService.start(
      onWakeWord: _handleWakeWordDetected,
      onError: (error) {
        if (!mounted || !isWakeModeEnabled) {
          return;
        }

        setState(() {
          response = "Wake mode error: $error";
        });
      },
    );
  }

  Future<void> _handleWakeWordDetected() async {
    if (!mounted || isRecording || isSendingVoice) {
      return;
    }

    try {
      await widget.socket.startVoiceCommand();

      if (!mounted) {
        return;
      }

      setState(() {
        isRecording = true;
        response =
            "Wake word detected. Speak your command, then tap Stop And Send.";
      });
    } catch (error) {
      if (!mounted) {
        return;
      }

      setState(() {
        response =
            "Wake word activation failed: ${error.toString().replaceFirst("Exception: ", "")}";
      });
      await _resumeWakeModeIfEnabled();
    }
  }

  Future<void> _disconnect() async {
    await _wakeWordService.stop();
    await _storage.write(key: _autoConnectKey, value: "false");
    await widget.socket.disconnect();

    if (!mounted) {
      return;
    }

    Navigator.pushAndRemoveUntil(
      context,
      MaterialPageRoute(builder: (_) => const SetupScreen()),
      (_) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("JARVIS"),
        actions: [
          IconButton(
            onPressed: isSendingVoice || isRecording ? null : _toggleWakeMode,
            icon: Icon(
              isWakeModeEnabled ? Icons.hearing : Icons.hearing_disabled,
            ),
          ),
          IconButton(
            onPressed: _disconnect,
            icon: const Icon(Icons.power_settings_new),
          ),
        ],
      ),
      body: Column(
        children: [
          const SizedBox(height: 32),
          const ArcReactor(),
          const SizedBox(height: 20),
          const Waveform(),
          const SizedBox(height: 20),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20),
            child: Text(
              response,
              textAlign: TextAlign.center,
            ),
          ),
          const SizedBox(height: 8),
          Text(isWakeModeEnabled ? "Wake Mode: ON" : "Wake Mode: OFF"),
          const SizedBox(height: 24),
          ElevatedButton.icon(
            onPressed: isSendingVoice ? null : toggleVoiceCommand,
            icon: Icon(isRecording ? Icons.stop : Icons.mic),
            label: Text(
              isRecording
                  ? "Stop And Send"
                  : isSendingVoice
                      ? "Sending..."
                      : "Talk To JARVIS",
            ),
          ),
          const Spacer(),
          GridView.count(
            shrinkWrap: true,
            crossAxisCount: 2,
            children: [
              IconButton(
                icon: const Icon(Icons.camera_alt),
                onPressed: () {
                  Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => CameraScreen(widget.socket),
                    ),
                  );
                },
              ),
              IconButton(
                icon: const Icon(Icons.warning),
                onPressed: () {
                  Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => AlertsScreen(widget.socket),
                    ),
                  );
                },
              ),
            ],
          ),
        ],
      ),
    );
  }
}
