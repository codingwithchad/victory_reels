import 'package:flutter/material.dart';

class DifficultyDropdown extends StatelessWidget {
  final String? value;
  final ValueChanged<String?> onChanged;

  const DifficultyDropdown({
    super.key,
    required this.value,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final List<String> difficulties = ['Easy', 'Medium', 'Hard', 'Extreme'];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'Challenge Difficulty',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 5),
        DropdownButtonFormField<String>(
          value: difficulties.contains(value) ? value : difficulties.first,
          items: difficulties.map((difficulty) {
            return DropdownMenuItem(value: difficulty, child: Text(difficulty));
          }).toList(),
          onChanged: onChanged,
          decoration: InputDecoration(
            filled: true,
            fillColor: Colors.grey[200],
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: BorderSide.none,
            ),
            contentPadding: const EdgeInsets.symmetric(
              vertical: 15,
              horizontal: 12,
            ),
          ),
        ),
      ],
    );
  }
}
