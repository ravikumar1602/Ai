import 'package:flutter/material.dart';

class AlertsScreen extends StatelessWidget {

  final alerts = [
    "Motion detected - 12:04",
    "Unknown person detected - 13:22"
  ];

  @override
  Widget build(BuildContext context) {

    return Scaffold(
      appBar: AppBar(title: Text("Alerts")),
      body: ListView.builder(
        itemCount: alerts.length,
        itemBuilder: (_, i) {

          return ListTile(
            title: Text(alerts[i]),
            trailing: Icon(Icons.check),
          );

        },
      ),
    );
  }
}
