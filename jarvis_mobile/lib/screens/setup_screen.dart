import 'dart:async';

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
  static const _serverIpKey = "server_ip";
  static const _autoConnectKey = "jarvis_auto_connect";

  final TextEditingController ipController = TextEditingController();
  final TextEditingController securityCodeController = TextEditingController();
  final storage = const FlutterSecureStorage();
  final socket = JarvisSocket();

  String status = "Disconnected";
  bool isConnecting = false;

  @override
  void initState() {
    super.initState();
    unawaited(_restoreSavedConnection());
  }

  Future<void> _restoreSavedConnection() async {
    final savedIp = await storage.read(key: _serverIpKey);
    if (savedIp != null && savedIp.isNotEmpty) {
      ipController.text = savedIp;
    }

    final shouldAutoConnect = await storage.read(key: _autoConnectKey);
    if (shouldAutoConnect == "true" && savedIp != null && savedIp.isNotEmpty) {
      await connect(automatic: true);
    }
  }

  Future<void> connect({bool automatic = false}) async {
    final ip = ipController.text.trim();
    final securityCode = securityCodeController.text.trim();

    if (isConnecting) {
      return;
    }

    setState(() {
      isConnecting = true;
      status = automatic ? "Restoring your JARVIS session..." : "Connecting...";
    });

    try {
      await socket.connect(ip, pairingCode: securityCode);
      await storage.write(key: _serverIpKey, value: ip);
      await storage.write(key: _autoConnectKey, value: "true");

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
        status = automatic
            ? "Saved session restore failed: ${_friendlyError(error)}"
            : "Connection failed: ${_friendlyError(error)}";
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
    securityCodeController.dispose();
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
            SizedBox(height: 16),
            SizedBox(
              width: 300,
              child: TextField(
                controller: securityCodeController,
                decoration: InputDecoration(
                  labelText: "Pairing Security Code",
                  helperText:
                      "Server console ya server/runtime_security.env me milega. First secure connect ke liye zaroori hai.",
                ),
              ),
            ),
            SizedBox(height: 20),
            ElevatedButton(
              onPressed: isConnecting ? null : () => connect(),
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
