// lib/screens/game_screen.dart

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../models/game_state.dart';
import '../widgets/game_board.dart';

class GameScreen extends StatefulWidget {
  const GameScreen({Key? key}) : super(key: key);

  @override
  State<GameScreen> createState() => _GameScreenState();
}

class _GameScreenState extends State<GameScreen> {
  final GameState _gameState = GameState();
  final FocusNode _focusNode = FocusNode();
  Timer? _gameTimer;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _focusNode.requestFocus();
    });
  }

  void _handleKey(KeyEvent event) {
    if (event is! KeyDownEvent) {
      return;
    }

    if (event.logicalKey == LogicalKeyboardKey.arrowUp) {
      _gameState.turnUp();
    } else if (event.logicalKey == LogicalKeyboardKey.arrowDown) {
      _gameState.turnDown();
    } else if (event.logicalKey == LogicalKeyboardKey.arrowLeft) {
      _gameState.turnLeft();
    } else if (event.logicalKey == LogicalKeyboardKey.arrowRight) {
      _gameState.turnRight();
    }

    setState(() {});
  }

  void startGame() {
    if (_gameState.gameOver) {
      setState(() {
        _gameState.reset();
      });
    }

    _gameTimer = Timer.periodic(const Duration(milliseconds: 100), (timer) {
      if (!_gameState.gameOver) {
        _gameState.moveSnake();
      }
      setState(() {});
    });
  }

  void stopGame() {
    _gameTimer?.cancel();
    _gameTimer = null;
  }

  @override
  Widget build(BuildContext context) {
    return KeyboardListener(
      focusNode: _focusNode,
      autofocus: true,
      onKeyEvent: _handleKey,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Snake Game'),
          actions: [
            IconButton(
              icon: Icon(_gameState.gameOver ? Icons.play_arrow : Icons.pause),
              onPressed: () {
                if (_gameState.gameOver) {
                  startGame();
                } else {
                  stopGame();
                }
              },
            ),
          ],
        ),
        body: Center(
          child: CustomPaint(
            painter: GameBoard(snake: _gameState.snake, food: _gameState.food),
            size: const Size(300, 300),
          ),
        ),
        bottomNavigationBar: Padding(
          padding: const EdgeInsets.all(16.0),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                children: [
                  IconButton(
                    icon: const Icon(Icons.arrow_left),
                    onPressed: () {
                      _gameState.turnLeft();
                      setState(() {});
                    },
                  ),
                  Column(
                    children: [
                      IconButton(
                        icon: const Icon(Icons.arrow_drop_up),
                        onPressed: () {
                          _gameState.turnUp();
                          setState(() {});
                        },
                      ),
                      IconButton(
                        icon: const Icon(Icons.arrow_drop_down),
                        onPressed: () {
                          _gameState.turnDown();
                          setState(() {});
                        },
                      ),
                    ],
                  ),
                  IconButton(
                    icon: const Icon(Icons.arrow_right),
                    onPressed: () {
                      _gameState.turnRight();
                      setState(() {});
                    },
                  ),
                ],
              ),
              const SizedBox(height: 8.0),
              Text('Score: ${_gameState.score}'),
            ],
          ),
        ),
      ),
    );
  }

  @override
  void dispose() {
    _gameTimer?.cancel();
    super.dispose();
  }
}
