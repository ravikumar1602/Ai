import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';

class JarvisSocket {

  WebSocketChannel? channel;

  void connect(String ip) {
    channel = WebSocketChannel.connect(
      Uri.parse("ws://$ip:8765/ws"),
    );
  }

  void sendCommand(String text) {
    channel?.sink.add(jsonEncode({
      "type": "text",
      "content": text
    }));
  }

  Stream get stream => channel!.stream;

}
