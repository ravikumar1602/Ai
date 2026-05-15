library models.game_state;

import 'snake.dart';
import 'food.dart';

class GameState {
  late Snake snake;
  late Food food;
  int score = 0;
  bool gameOver = false;
  bool isPlaying = false;
  int speedLevel = 1;
  final int width = 20;
  final int height = 20;

  GameState() {
    reset();
  }

  void reset() {
    snake = Snake();
    score = 0;
    gameOver = false;
    isPlaying = true;
    speedLevel = 1;
    food = Food(5, 5);
    _placeFood();
  }

  void _placeFood() {
    food.generateRandomPosition(snake, width, height);
  }

  void moveSnake() {
    if (gameOver) return;

    snake.move();

    if (snake.isCollidingWithWall(width, height) || snake.isCollidingWithSelf()) {
      gameOver = true;
      isPlaying = false;
      return;
    }

    if (collidesWithFood()) {
      eatFood();
    }
  }

  bool collidesWithFood() {
    return snake.body.first[0] == food.x && snake.body.first[1] == food.y;
  }

  void turnLeft() {
    snake.turnLeft();
  }

  void turnRight() {
    snake.turnRight();
  }

  void turnUp() {
    snake.setDirection(3);
  }

  void turnDown() {
    snake.setDirection(1);
  }

  void eatFood() {
    score += 10;
    snake.grow();
    _placeFood();
  }

  void updateSpeed(int newLevel) {
    if (newLevel >= 1 && newLevel <= 5) {
      speedLevel = newLevel;
    }
  }
}
