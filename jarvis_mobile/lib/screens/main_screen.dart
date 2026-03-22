import 'dart:async';
import 'package:flutter/material.dart';
import 'dart:convert';
import '../widgets/arc_reactor.dart';
import '../widgets/waveform.dart';
import '../websocket_service.dart';
import 'camera_screen.dart';
import 'alerts_screen.dart';

class MainScreen extends StatefulWidget {
  final JarvisSocket socket;

  MainScreen(this.socket);

  @override
  _MainScreenState createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  String response = "Awaiting command";
  StreamSubscription<Map<String, dynamic>>? _subscription;
  bool isRecording = false;
  bool isSendingVoice = false;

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
  }

  @override
  void dispose() {
    _subscription?.cancel();
    super.dispose();
  }

  void sendCommand() {
    widget.socket.sendCommand("system status");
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
      } else {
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
        response = "Voice error: ${error.toString().replaceFirst("Exception: ", "")}";
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Column(
        children: [
          SizedBox(height: 80),
          ArcReactor(),
          SizedBox(height: 20),
          Waveform(),
          SizedBox(height: 20),
          Text(response),
          SizedBox(height: 24),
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
          Spacer(),
          GridView.count(
            shrinkWrap: true,
            crossAxisCount: 2,
            children: [
              IconButton(
                icon: Icon(Icons.camera_alt),
                onPressed: () {
                  Navigator.push(context,
                      MaterialPageRoute(builder: (_) => CameraScreen(widget.socket)));
                },
              ),
              IconButton(
                icon: Icon(Icons.warning),
                onPressed: () {
                  Navigator.push(context,
                      MaterialPageRoute(builder: (_) => AlertsScreen(widget.socket)));
                },
              ),
            ],
          )
        ],
      ),
    );
  }
}
