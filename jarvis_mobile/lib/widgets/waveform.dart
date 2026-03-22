import 'package:flutter/material.dart';

class Waveform extends StatelessWidget {
  const Waveform({super.key});

  @override
  Widget build(BuildContext context) {

    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: List.generate(10, (i) {

        return Container(
          margin: EdgeInsets.symmetric(horizontal: 3),
          width: 4,
          height: 20 + (i * 3),
          color: Colors.cyan,
        );

      }),
    );
  }
}
