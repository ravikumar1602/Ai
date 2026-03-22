import 'package:flutter/material.dart';

class ArcReactor extends StatefulWidget {
  const ArcReactor({super.key});

  @override
  _ArcReactorState createState() => _ArcReactorState();

}

class _ArcReactorState extends State<ArcReactor>
    with SingleTickerProviderStateMixin {

  late AnimationController controller;

  @override
  void initState() {

    super.initState();

    controller = AnimationController(
      vsync: this,
      duration: Duration(seconds: 2),
    )..repeat(reverse: true);

  }

  @override
  Widget build(BuildContext context) {

    return AnimatedBuilder(
      animation: controller,
      builder: (_, __) {

        return Container(
          width: 160,
          height: 160,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            boxShadow: [
              BoxShadow(
                color: Colors.cyan.withOpacity(controller.value),
                blurRadius: 40,
                spreadRadius: 10,
              )
            ],
          ),
        );
      },
    );
  }
}
