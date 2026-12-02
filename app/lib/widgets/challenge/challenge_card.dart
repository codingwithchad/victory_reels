import 'package:flutter/material.dart';

class ChallengeCard extends StatelessWidget {
  final String title;
  final String sponsor;
  final String? imageUrl;
  final String startDate;
  final String endDate;
  final String description;
  final String difficulty;
  final int repsRequired;
  final VoidCallback? onTap;

  const ChallengeCard({
    super.key,
    required this.title,
    required this.sponsor,
    required this.imageUrl,
    required this.startDate,
    required this.endDate,
    required this.description,
    required this.difficulty,
    required this.repsRequired,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.symmetric(vertical: 8),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      elevation: 4,
      child: InkWell(
        onTap: onTap,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // **Challenge Image Handling**
            ClipRRect(
              borderRadius:
                  const BorderRadius.vertical(top: Radius.circular(10)),
              child: imageUrl != null && imageUrl!.startsWith('http')
                  ? Image.network(
                      imageUrl!,
                      height: 180,
                      width: double.infinity,
                      fit: BoxFit.cover,
                      errorBuilder: (context, error, stackTrace) {
                        return Image.asset(
                          'assets/challenges/sample_challenge.jpg',
                          height: 180,
                          width: double.infinity,
                          fit: BoxFit.cover,
                        );
                      },
                    )
                  : Image.asset(
                      'assets/challenges/sample_challenge.jpg',
                      height: 180,
                      width: double.infinity,
                      fit: BoxFit.cover,
                    ),
            ),
            // **Challenge Details**
            Padding(
              padding: const EdgeInsets.all(12.0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // **Title**
                  Text(
                    title,
                    style: const TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 4),
                  // **Sponsor**
                  Text(
                    sponsor,
                    style: TextStyle(color: Colors.grey[600]),
                  ),
                  const SizedBox(height: 4),
                  // **Start & End Dates**
                  Text(
                    'Starts: $startDate - Ends: $endDate',
                    style: TextStyle(color: Colors.grey[600], fontSize: 12),
                  ),
                  const SizedBox(height: 4),
                  // **Reps & Difficulty**
                  Text(
                    'Reps: $repsRequired | Difficulty: $difficulty',
                    style: const TextStyle(color: Colors.grey, fontSize: 12),
                  ),
                  const SizedBox(height: 4),
                  // **Description**
                  Text(
                    description,
                    style: TextStyle(color: Colors.grey[800], fontSize: 12),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
