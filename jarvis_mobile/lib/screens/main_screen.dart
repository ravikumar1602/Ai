import 'package:flutter/material.dart';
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

  @override
  void initState() {

    super.initState();

    widget.socket.stream.listen((data) {

      setState(() {
        response = data.toString();
      });

    });
  }

  void sendCommand() {
    widget.socket.sendCommand("system status");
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

          Spacer(),

          GridView.count(
            shrinkWrap: true,
            crossAxisCount: 2,
            children: [

              IconButton(
                icon: Icon(Icons.camera_alt),
                onPressed: () {
                  Navigator.push(context,
                    MaterialPageRoute(builder: (_) => CameraScreen()));
                },
              ),

              IconButton(
                icon: Icon(Icons.warning),
                onPressed: () {
                  Navigator.push(context,
                    MaterialPageRoute(builder: (_) => AlertsScreen()));
                },
              ),

            ],
          )

        ],
      ),
    );
  }
}
