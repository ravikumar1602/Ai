import 'package:flutter/material.dart';
import 'package:cached_network_image/cached_network_image.dart';

class CameraScreen extends StatelessWidget {

  final cameras = [
    "http://localhost:8765/camera/0",
    "http://localhost:8765/camera/1"
  ];

  @override
  Widget build(BuildContext context) {

    return Scaffold(
      appBar: AppBar(title: Text("Cameras")),
      body: ListView.builder(
        itemCount: cameras.length,
        itemBuilder: (_, i) {

          return CachedNetworkImage(
            imageUrl: cameras[i],
            height: 200,
          );

        },
      ),
    );
  }
}
