import 'package:flutter/material.dart';
import 'screens/setup_screen.dart';
import 'theme.dart';

void main() {
  runApp(JarvisApp());
}

class JarvisApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: "JARVIS",
      theme: jarvisTheme,
      debugShowCheckedModeBanner: false,
      home: SetupScreen(),
    );
  }
}
