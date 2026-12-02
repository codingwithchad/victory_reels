import 'package:flutter/material.dart';

class ChallengeDurationField extends StatelessWidget {
  final int initialValue;
  final ValueChanged<String> onChanged;

  const ChallengeDurationField({
    super.key,
    required this.initialValue,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Challenge Duration (Days)',
            style: TextStyle(fontWeight: FontWeight.bold)),
        const SizedBox(height: 5),
        TextFormField(
          initialValue: initialValue.toString(),
          keyboardType: TextInputType.number,
          decoration: InputDecoration(
            hintText: 'Choose between 3 and 365 days',
            filled: true,
            fillColor: Colors.grey[200],
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: BorderSide.none,
            ),
            contentPadding:
                const EdgeInsets.symmetric(vertical: 15, horizontal: 12),
          ),
          onChanged: onChanged,
          validator: (value) {
            int? days = int.tryParse(value ?? '');
            if (days == null || days < 3 || days > 365) {
              return 'Enter a valid duration between 3 and 365 days';
            }
            return null;
          },
        ),
      ],
    );
  }
}
