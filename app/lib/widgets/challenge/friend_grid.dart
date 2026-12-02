import 'package:flutter/material.dart';

class FriendGrid extends StatelessWidget {
  const FriendGrid({super.key});

  @override
  Widget build(BuildContext context) {
    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: 6,
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 3,
        mainAxisSpacing: 15,
        crossAxisSpacing: 15,
        childAspectRatio: 0.75,
      ),
      itemBuilder: (context, index) {
        return Column(
          children: [
            CircleAvatar(
              radius: 30,
              backgroundImage:
                  AssetImage('assets/avatars/friend${index + 1}.jpg'),
            ),
            const SizedBox(height: 5),
            Text('Friend ${index + 1}'),
            TextButton(
              onPressed: () {
                // TODO: Implement invite functionality
              },
              child: const Text('Invite'),
            ),
          ],
        );
      },
    );
  }
}
