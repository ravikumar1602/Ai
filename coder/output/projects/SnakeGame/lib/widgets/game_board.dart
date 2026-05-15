import 'package:flutter/material.dart';
import '../models/snake.dart';
import '../models/food.dart';

class GameBoard extends CustomPainter {
  final Snake snake;
  final Food food;

  GameBoard({required this.snake, required this.food});

  @override
  void paint(Canvas canvas, Size size) {
    _drawBoundaries(canvas, size);
    _drawFood(canvas, size);
    _drawSnake(canvas, size);
  }

  void _drawBoundaries(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.black
      ..strokeWidth = 1.0;

    for (double x = 0; x <= size.width; x += size.width / 20) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), paint);
    }

    for (double y = 0; y <= size.height; y += size.height / 20) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), paint);
    }
  }

  void _drawFood(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.red
      ..style = PaintingStyle.fill;

    final double x = food.x * size.width / 20;
    final double y = food.y * size.height / 20;

    canvas.drawCircle(Offset(x, y), size.height / 40, paint);
  }

  void _drawSnake(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = Colors.green
      ..style = PaintingStyle.fill;

    for (final segment in snake.body) {
      final double x = segment[0] * size.width / 20;
      final double y = segment[1] * size.height / 20;
      canvas.drawCircle(Offset(x, y), size.height / 40, paint);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) {
    return true;
  }
}
