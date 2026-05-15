// lib/models/food.dart

import 'dart:math';
import 'snake.dart';

class Food {
  int x;
  int y;

  Food(this.x, this.y);

  void generateRandomPosition(Snake snake, int width, int height) {
    final random = Random();
    do {
      x = random.nextInt(width);
      y = random.nextInt(height);
    } while (snake.body.any((point) => point[0] == x && point[1] == y));
  }
}
