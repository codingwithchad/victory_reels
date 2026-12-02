// lib/screens/challenges/my_challenges_screen.dart
import 'package:flutter/material.dart';
import 'package:victoryreelsapp/widgets/challenge/challenge_card.dart';
import 'package:victoryreelsapp/widgets/common/custom_app_bar.dart';
import 'package:victoryreelsapp/widgets/common/error_view.dart';
import 'package:victoryreelsapp/widgets/common/empty_view.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'challenge_details_screen.dart';

class MyChallengesScreen extends StatefulWidget {
  const MyChallengesScreen({super.key});

  @override
  _MyChallengesScreenState createState() => _MyChallengesScreenState();
}

class _MyChallengesScreenState extends State<MyChallengesScreen> {
  bool isLoading = true;
  bool isLoadingMore = false;
  String? errorMessage;
  List<dynamic> challenges = [];
  int _page = 1;
  bool _hasMore = false;
  final String defaultImage = 'assets/challenges/sample_challenge.jpg';
  final ScrollController _scrollController = ScrollController();

  @override
  void initState() {
    super.initState();
    _loadChallenges();
    _scrollController.addListener(_onScroll);
  }

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  void _onScroll() {
    if (_scrollController.position.pixels >=
            _scrollController.position.maxScrollExtent - 200 &&
        !isLoadingMore &&
        _hasMore) {
      _loadMore();
    }
  }

  Future<void> _loadChallenges() async {
    setState(() {
      isLoading = true;
      errorMessage = null;
      _page = 1;
      challenges = [];
    });

    try {
      final data = await ApiService.fetchUserChallenges(page: 1);
      setState(() {
        challenges = data['results'] as List<dynamic>;
        _hasMore = data['hasMore'] as bool;
        _page = 1;
        isLoading = false;
      });
    } catch (e) {
      setState(() {
        errorMessage = 'Failed to load challenges. Please try again.';
        isLoading = false;
      });
    }
  }

  Future<void> _loadMore() async {
    if (isLoadingMore || !_hasMore) return;
    setState(() => isLoadingMore = true);

    try {
      final nextPage = _page + 1;
      final data = await ApiService.fetchUserChallenges(page: nextPage);
      setState(() {
        challenges.addAll(data['results'] as List<dynamic>);
        _hasMore = data['hasMore'] as bool;
        _page = nextPage;
        isLoadingMore = false;
      });
    } catch (_) {
      setState(() => isLoadingMore = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: const CustomAppBar(title: 'My Challenges'),
      backgroundColor: Colors.grey.shade100,
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: isLoading
            ? const Center(child: CircularProgressIndicator())
            : errorMessage != null
                ? ErrorView(message: errorMessage!, onRetry: _loadChallenges)
                : challenges.isEmpty
                    ? const EmptyView(
                        message:
                            "You haven't joined any challenges yet.\nBrowse challenges to get started!",
                        icon: Icons.fitness_center_outlined,
                      )
                    : RefreshIndicator(
                        onRefresh: _loadChallenges,
                        child: ListView.builder(
                          controller: _scrollController,
                          itemCount:
                              challenges.length + (isLoadingMore ? 1 : 0),
                          itemBuilder: (context, index) {
                            if (index == challenges.length) {
                              return const Padding(
                                padding: EdgeInsets.symmetric(vertical: 16),
                                child:
                                    Center(child: CircularProgressIndicator()),
                              );
                            }
                            final challenge = challenges[index];
                            final imageUrl =
                                challenge['image'] ?? defaultImage;
                            return ChallengeCard(
                              title: challenge['title'],
                              sponsor: challenge['description'] ?? '',
                              imageUrl: imageUrl,
                              startDate: challenge['start_date'],
                              endDate: challenge['end_date'],
                              description: challenge['description'] ?? '',
                              difficulty: challenge['difficulty'] ?? 'Unknown',
                              repsRequired: challenge['reps_required'] ?? 0,
                              onTap: () => Navigator.push(
                                context,
                                MaterialPageRoute(
                                  builder: (_) => ChallengeDetailsScreen(
                                    challengeId:
                                        challenge['id'].toString(),
                                    challengeTitle: challenge['title'],
                                  ),
                                ),
                              ),
                            );
                          },
                        ),
                      ),
      ),
    );
  }
}
