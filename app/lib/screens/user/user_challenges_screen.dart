import 'package:flutter/material.dart';
import '../../services/api_service.dart';

class UserChallengesScreen extends StatefulWidget {
  const UserChallengesScreen({super.key});

  @override
  _UserChallengesScreenState createState() => _UserChallengesScreenState();
}

class _UserChallengesScreenState extends State<UserChallengesScreen> {
  String _filter = "All Challenges";
  List<Map<String, dynamic>> _challenges = [];
  bool _isLoading = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _fetchChallenges();
  }

  Future<void> _fetchChallenges() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      List<dynamic> results;
      if (_filter == 'Gym Challenges') {
        final gyms = await ApiService.fetchMyGyms();
        results = gyms.isEmpty
            ? []
            : await ApiService.fetchGymChallenges(gyms.first['id']);
      } else {
        results = (await ApiService.fetchUserChallenges())['results'];
      }

      setState(() {
        _challenges = results.map<Map<String, dynamic>>((challenge) {
          // Map API response to UI format
          final tags = <String>[];
          if (challenge['challenge_type'] != null) {
            tags.add(challenge['challenge_type']);
          }
          if (challenge['difficulty'] != null) {
            tags.add(challenge['difficulty']);
          }

          // Format time from start_time and end_time
          final startTime = challenge['start_time'] ?? '';
          final endTime = challenge['end_time'] ?? '';
          final timeDisplay = startTime.isNotEmpty && endTime.isNotEmpty
              ? '$startTime - $endTime'
              : 'All day';

          // Determine challenge status
          final startDate = challenge['start_date'] ?? '';
          final endDate = challenge['end_date'] ?? '';
          final now = DateTime.now();
          bool isCurrent = false;
          bool isFuture = false;
          bool isPast = false;

          if (startDate.isNotEmpty && endDate.isNotEmpty) {
            final start = DateTime.tryParse(startDate);
            final end = DateTime.tryParse(endDate);
            if (start != null && end != null) {
              if (now.isBefore(start)) {
                isFuture = true;
              } else if (now.isAfter(end)) {
                isPast = true;
              } else {
                isCurrent = true;
              }
            }
          }

          // Determine CTA based on status
          String cta = 'VIEW CHALLENGE';
          if (isCurrent) {
            cta = 'RECORD YOUR ATTEMPT';
          } else if (isFuture) {
            cta = 'COMING SOON';
          } else if (isPast) {
            cta = 'VIEW RESULTS';
          }

          return {
            'id': challenge['id'],
            'title': challenge['title'] ?? 'Untitled Challenge',
            'image': challenge['image'],
            'tags': tags,
            'streak': challenge['reps_required'] != null
                ? '${challenge['reps_required']} Reps'
                : 'No target',
            'time': timeDisplay,
            'cta': cta,
            'isCurrent': isCurrent,
            'isFuture': isFuture,
            'isPast': isPast,
          };
        }).toList();
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _errorMessage = 'Failed to load challenges: $e';
        _isLoading = false;
      });
    }
  }

  void _onFilterChanged(String newFilter) {
    setState(() {
      _filter = newFilter;
    });
    _fetchChallenges();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
        appBar: AppBar(
          title: const Text('My Challenges'),
          backgroundColor: Colors.white,
          elevation: 0,
          centerTitle: true,
          titleTextStyle: const TextStyle(
            color: Colors.black,
            fontSize: 24,
            fontWeight: FontWeight.bold,
          ),
        ),
        body: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 10),
              const Text(
                'Explore your progress in challenges.',
                style: TextStyle(fontSize: 16, color: Colors.grey),
              ),
              const SizedBox(height: 20),

              // Search Bar and Filter Buttons
              TextField(
                decoration: InputDecoration(
                  hintText: 'Search',
                  filled: true,
                  fillColor: Colors.grey[200],
                  prefixIcon: const Icon(Icons.search, color: Colors.grey),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(10),
                    borderSide: BorderSide.none,
                  ),
                ),
              ),
              const SizedBox(height: 15),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  FilterButton(
                    text: 'All Challenges',
                    isSelected: _filter == 'All Challenges',
                    onTap: () => _onFilterChanged('All Challenges'),
                  ),
                  // Friends filter hidden — the gym is the social boundary.
                  FilterButton(
                    text: 'Gym Challenges',
                    isSelected: _filter == 'Gym Challenges',
                    onTap: () => _onFilterChanged('Gym Challenges'),
                  ),
                ],
              ),
              const SizedBox(height: 20),

              // List of Challenges
              Expanded(
                child: _isLoading
                    ? const Center(child: CircularProgressIndicator())
                    : _errorMessage != null
                        ? Center(
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                Text(
                                  _errorMessage!,
                                  style: const TextStyle(color: Colors.red),
                                  textAlign: TextAlign.center,
                                ),
                                const SizedBox(height: 10),
                                ElevatedButton(
                                  onPressed: _fetchChallenges,
                                  child: const Text('Retry'),
                                ),
                              ],
                            ),
                          )
                        : _challenges.isEmpty
                            ? const Center(
                                child: Text('No challenges found.'),
                              )
                            : RefreshIndicator(
                                onRefresh: _fetchChallenges,
                                child: ListView.builder(
                                  itemCount: _challenges.length,
                                  itemBuilder: (context, index) {
                                    final challenge = _challenges[index];
                                    return ChallengeCard(challenge: challenge);
                                  },
                                ),
                              ),
              ),
            ],
          ),
        ));
  }
}

class FilterButton extends StatelessWidget {
  final String text;
  final bool isSelected;
  final VoidCallback onTap;

  const FilterButton({
    super.key,
    required this.text,
    required this.isSelected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        decoration: BoxDecoration(
          color: isSelected ? Colors.blue : Colors.transparent,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: Colors.blue),
        ),
        child: Text(
          text,
          style: TextStyle(
            color: isSelected ? Colors.white : Colors.blue,
            fontSize: 16,
          ),
        ),
      ),
    );
  }
}

class ChallengeCard extends StatelessWidget {
  final Map<String, dynamic> challenge;

  const ChallengeCard({super.key, required this.challenge});

  @override
  Widget build(BuildContext context) {
    final tags = challenge['tags'] as List<dynamic>? ?? [];
    final imageUrl = challenge['image'] as String?;

    return Card(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(15)),
      margin: const EdgeInsets.symmetric(vertical: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Challenge Image
          ClipRRect(
            borderRadius: const BorderRadius.vertical(top: Radius.circular(15)),
            child: imageUrl != null && imageUrl.isNotEmpty
                ? Image.network(
                    imageUrl,
                    height: 150,
                    width: double.infinity,
                    fit: BoxFit.cover,
                    errorBuilder: (context, error, stackTrace) {
                      return Container(
                        height: 150,
                        color: Colors.grey[300],
                        child: const Icon(Icons.fitness_center, size: 50),
                      );
                    },
                  )
                : Container(
                    height: 150,
                    color: Colors.grey[300],
                    child: const Center(
                      child: Icon(Icons.fitness_center, size: 50),
                    ),
                  ),
          ),
          Padding(
            padding: const EdgeInsets.all(12.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Challenge Tags
                if (tags.isNotEmpty)
                  Wrap(
                    spacing: 5,
                    children: tags
                        .map<Widget>((tag) => Chip(
                              label: Text(tag.toString()),
                              backgroundColor: Colors.grey[200],
                            ))
                        .toList(),
                  ),
                const SizedBox(height: 8),
                // Challenge Title and Details
                Text(
                  challenge['title'] ?? 'Untitled',
                  style: const TextStyle(
                      fontSize: 20, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 4),
                Text(
                  challenge['streak'] ?? '',
                  style: const TextStyle(color: Colors.grey, fontSize: 16),
                ),
                Text(
                  challenge['time'] ?? '',
                  style: const TextStyle(color: Colors.grey, fontSize: 16),
                ),
                const SizedBox(height: 8),
                // Call to Action Button
                ElevatedButton(
                  onPressed: () {
                    // TODO: Navigate to Challenge Detail Page or Start Challenge
                  },
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.blue,
                    minimumSize: const Size(double.infinity, 40),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  child: Text(
                    challenge['cta'] ?? 'VIEW',
                    style: const TextStyle(fontSize: 16, color: Colors.white),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
