// reps_sets_input.dart
import 'package:flutter/material.dart';

class RepsSetsInput extends StatefulWidget {
  const RepsSetsInput({super.key});

  @override
  _RepsSetsInputState createState() => _RepsSetsInputState();
}

class _RepsSetsInputState extends State<RepsSetsInput> {
  final TextEditingController _repsController = TextEditingController();
  final TextEditingController _setsController = TextEditingController();

  @override
  void dispose() {
    _repsController.dispose();
    _setsController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Enter Reps and Sets:',
          style: TextStyle(fontSize: 18),
        ),
        TextField(
          controller: _repsController,
          keyboardType: TextInputType.number,
          decoration: InputDecoration(labelText: 'Reps'),
        ),
        TextField(
          controller: _setsController,
          keyboardType: TextInputType.number,
          decoration: InputDecoration(labelText: 'Sets'),
        ),
      ],
    );
  }
}
