library widgets.game_controls;

import 'package:flutter/material.dart';

class GameControls extends StatefulWidget {
  final VoidCallback onRestart;

  const GameControls({Key? key, required this.onRestart}) : super(key: key);

  @override
  State<GameControls> createState() => _GameControlsState();
}

class _GameControlsState extends State<GameControls>
    with SingleTickerProviderStateMixin {
  late AnimationController animationController;
  bool isPaused = false;

  void startAnimation() {
    animationController.repeat(reverse: true);
  }

  void pauseAnimation() {
    animationController.stop();
    setState(() {
      isPaused = true;
    });
  }

  void restartGame() {
    widget.onRestart();
    animationController.reset();
    startAnimation();
  }

  @override
  void initState() {
    super.initState();
    animationController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 500),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        const SizedBox(height: 20),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            ElevatedButton(
              onPressed: isPaused ? startAnimation : pauseAnimation,
              child: Text(isPaused ? 'Resume' : 'Pause'),
            ),
            ElevatedButton(
              onPressed: restartGame,
              child: const Text('Restart'),
            ),
          ],
        ),
      ],
    );
  }

  @override
  void dispose() {
    animationController.dispose();
    super.dispose();
  }
}