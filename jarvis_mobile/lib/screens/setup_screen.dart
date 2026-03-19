import 'package:flutter/material.dart';
import '../websocket_service.dart';
import 'main_screen.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class SetupScreen extends StatefulWidget {
  @override
  _SetupScreenState createState() => _SetupScreenState();
}

class _SetupScreenState extends State<SetupScreen> {

  final TextEditingController ipController = TextEditingController();
  final storage = FlutterSecureStorage();
  final socket = JarvisSocket();

  String status = "Disconnected";

  void connect() async {

    socket.connect(ipController.text);

    await storage.write(key: "server_ip", value: ipController.text);

    setState(() {
      status = "Connected";
    });

    Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => MainScreen(socket)),
    );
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
                  labelText: "Server IP Address",
                ),
              ),
            ),

            SizedBox(height: 20),

            ElevatedButton(
              onPressed: connect,
              child: Text("Connect"),
            ),

            SizedBox(height: 20),

            Text("Status: $status")

          ],
        ),
      ),
    );
  }
}
