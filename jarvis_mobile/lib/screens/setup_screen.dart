import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../websocket_service.dart';
import 'main_screen.dart';

class SetupScreen extends StatefulWidget {
  const SetupScreen({super.key});

  @override
  _SetupScreenState createState() => _SetupScreenState();
}

class _SetupScreenState extends State<SetupScreen> {
  final TextEditingController ipController = TextEditingController();
  final storage = const FlutterSecureStorage();
  final socket = JarvisSocket();

  String status = "Disconnected";
  bool isConnecting = false;

  @override
  void initState() {
    super.initState();
    _loadSavedIp();
  }

  Future<void> _loadSavedIp() async {
    final savedIp = await storage.read(key: "server_ip");
    if (savedIp != null && savedIp.isNotEmpty) {
      ipController.text = savedIp;
    }
  }

  Future<void> connect() async {
    final ip = ipController.text.trim();

    setState(() {
      isConnecting = true;
      status = "Connecting...";
    });

    try {
      await socket.connect(ip);
      await storage.write(key: "server_ip", value: ip);

      if (!mounted) {
        return;
      }

      setState(() {
        status = "Connected";
      });

      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (_) => MainScreen(socket)),
      );
    } catch (error) {
      if (!mounted) {
        return;
      }

      setState(() {
        status = "Connection failed: ${_friendlyError(error)}";
      });
    } finally {
      if (mounted) {
        setState(() {
          isConnecting = false;
        });
      }
    }
  }

  String _friendlyError(Object error) {
    final message = error.toString();
    return message.replaceFirst("Exception: ", "");
  }

  @override
  void dispose() {
    ipController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text("JARVIS", style: TextStyle(fontSize: 40)),
            SizedBox(height: 40),
            SizedBox(
              width: 300,
              child: TextField(
                controller: ipController,
                decoration: InputDecoration(
                  labelText: "Server IP / Domain / URL",
                  helperText:
                      "LAN: 192.168.x.x  |  Internet: public IP, domain, ws:// or https:// URL",
                ),
              ),
            ),
            SizedBox(height: 20),
            ElevatedButton(
              onPressed: isConnecting ? null : connect,
              child: Text(isConnecting ? "Connecting..." : "Connect"),
            ),
            SizedBox(height: 20),
            Text("Status: $status")
          ],
        ),
      ),
    );
  }
}
