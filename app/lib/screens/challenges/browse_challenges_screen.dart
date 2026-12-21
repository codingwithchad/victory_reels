// lib/screens/challenges/browse_challenges_screen.dart
import 'package:flutter/material.dart';
import 'package:victoryreelsapp/widgets/challenge/challenge_card.dart';
import 'package:victoryreelsapp/widgets/challenge/segmented_control.dart';
import 'package:victoryreelsapp/widgets/common/custom_app_bar.dart';
import 'package:victoryreelsapp/widgets/common/custom_search_bar.dart';
import 'package:victoryreelsapp/widgets/common/error_view.dart';
import 'package:victoryreelsapp/widgets/common/empty_view.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'challenge_details_screen.dart';

class BrowseChallengesScreen extends StatefulWidget {
  const BrowseChallengesScreen({super.key});

  @override
  _BrowseChallengesScreenState createState() => _BrowseChallengesScreenState();
}

class _BrowseChallengesScreenState extends State<BrowseChallengesScreen> {
  // Opens on the member's own gym: that's where their challenges are.
  String selectedCategory = 'My Gym';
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
      if (selectedCategory == 'My Gym') {
        // Gym challenges aren't paginated — one gym's list is small.
        final gyms = await ApiService.fetchMyGyms();
        final results = gyms.isEmpty
            ? <dynamic>[]
            : await ApiService.fetchGymChallenges(gyms.first['id']);
        setState(() {
          challenges = results;
          _hasMore = false;
          _page = 1;
          isLoading = false;
        });
        return;
      }

      final data = await ApiService.fetchPublicChallenges('upcoming', page: 1);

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
      final data =
          await ApiService.fetchPublicChallenges('upcoming', page: nextPage);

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
      appBar: const CustomAppBar(title: 'Browse Challenges'),
      backgroundColor: Colors.grey.shade100,
      body: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16.0),
        child: Column(
          children: [
            const SizedBox(height: 8),
            const CustomSearchBar(),
            const SizedBox(height: 16),
            SegmentedControl(
              // 'Friends' hidden — the gym is the social boundary.
              options: const ['My Gym', 'All'],
              selectedOption: selectedCategory,
              onSelectionChanged: (selected) {
                setState(() => selectedCategory = selected);
                _loadChallenges();
              },
            ),
            const SizedBox(height: 16),
            if (isLoading)
              const Expanded(child: Center(child: CircularProgressIndicator()))
            else if (errorMessage != null)
              Expanded(
                child: ErrorView(
                  message: errorMessage!,
                  onRetry: _loadChallenges,
                ),
              )
            else if (challenges.isEmpty)
              const Expanded(
                child: EmptyView(
                  message: 'No challenges yet.\nCheck back soon!',
                  icon: Icons.emoji_events_outlined,
                ),
              )
            else
              Expanded(
                child: RefreshIndicator(
                  onRefresh: _loadChallenges,
                  child: ListView.builder(
                    controller: _scrollController,
                    itemCount: challenges.length + (isLoadingMore ? 1 : 0),
                    itemBuilder: (context, index) {
                      if (index == challenges.length) {
                        return const Padding(
                          padding: EdgeInsets.symmetric(vertical: 16),
                          child: Center(child: CircularProgressIndicator()),
                        );
                      }
                      final challenge = challenges[index];
                      final imageUrl = challenge['image'] ?? defaultImage;
                      return ChallengeCard(
                        title: challenge['title'] ?? 'Unknown Title',
                        sponsor: challenge['description'] ?? '',
                        imageUrl: imageUrl,
                        startDate: challenge['start_date'] ?? 'N/A',
                        endDate: challenge['end_date'] ?? 'N/A',
                        description: challenge['description'] ?? '',
                        difficulty: challenge['difficulty'] ?? 'Unknown',
                        repsRequired: challenge['reps_required'] ?? 0,
                        onTap: () => Navigator.push(
                          context,
                          MaterialPageRoute(
                            builder: (_) => ChallengeDetailsScreen(
                              challengeId: challenge['id'].toString(),
                              challengeTitle:
                                  challenge['title'] ?? 'Challenge',
                            ),
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
