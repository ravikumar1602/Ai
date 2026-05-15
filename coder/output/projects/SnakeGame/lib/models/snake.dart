// lib/models/snake.dart

class Snake {
  List<List<int>> body = [];
  int direction;

  Snake() : direction = 2 {
    body.add([0, 0]);
  }

  void move() {
    int headX = body.first[0];
    int headY = body.first[1];

    switch (direction) {
      case 0:
        headX--;
        break;
      case 1:
        headY++;
        break;
      case 2:
        headX++;
        break;
      case 3:
        headY--;
        break;
    }

    body.insert(0, [headX, headY]);
    if (body.length > 2) {
      body.removeLast();
    }
  }

  void turnLeft() {
    direction = (direction + 3) % 4;
  }

  void turnRight() {
    direction = (direction + 1) % 4;
  }

  void setDirection(int newDirection) {
    final int opposite = (direction + 2) % 4;
    if (newDirection == opposite) {
      return;
    }

    direction = newDirection;
  }

  bool isCollidingWithSelf() {
    for (int i = 1; i < body.length; i++) {
      if (body[0][0] == body[i][0] && body[0][1] == body[i][1]) {
        return true;
      }
    }
    return false;
  }

  bool isCollidingWithWall(int width, int height) {
    final int headX = body.first[0];
    final int headY = body.first[1];

    return headX < 0 || headX >= width || headY < 0 || headY >= height;
  }

  void grow() {
    body.add([body.last[0], body.last[1]]);
  }
}
