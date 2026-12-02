import 'package:flutter/material.dart';
import '../../services/api_service.dart';

class AddFriendsScreen extends StatefulWidget {
  const AddFriendsScreen({super.key});

  @override
  _AddFriendsScreenState createState() => _AddFriendsScreenState();
}

class _AddFriendsScreenState extends State<AddFriendsScreen>
    with SingleTickerProviderStateMixin {
  final TextEditingController _searchController = TextEditingController();
  List<Map<String, dynamic>> _searchResults = [];
  List<Map<String, dynamic>> _connectedFriends = [];
  late TabController _tabController;

  bool _isSearching = false;
  bool _isLoadingFriends = false;
  String? _searchError;
  String? _friendsError;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
    _loadConnectedFriends();
  }

  @override
  void dispose() {
    _searchController.dispose();
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _loadConnectedFriends() async {
    setState(() {
      _isLoadingFriends = true;
      _friendsError = null;
    });

    try {
      final friendships = await ApiService.getFriendsList();
      setState(() {
        _connectedFriends = friendships.map<Map<String, dynamic>>((f) {
          // The serializer returns 'friend' as the username of the other user
          return {
            'id': f['id'],
            'friend': f['friend'] ?? 'Unknown',
          };
        }).toList();
        _isLoadingFriends = false;
      });
    } catch (e) {
      setState(() {
        _friendsError = 'Failed to load friends: $e';
        _isLoadingFriends = false;
      });
    }
  }

  Future<void> _searchFriends(String query) async {
    if (query.isEmpty) {
      setState(() {
        _searchResults = [];
      });
      return;
    }

    setState(() {
      _isSearching = true;
      _searchError = null;
    });

    try {
      final results = await ApiService.searchUsers(query);
      setState(() {
        _searchResults = results.map<Map<String, dynamic>>((user) {
          return {
            'id': user['id'],
            'username': user['username'],
            'first_name': user['first_name'] ?? '',
            'last_name': user['last_name'] ?? '',
          };
        }).toList();
        _isSearching = false;
      });
    } catch (e) {
      setState(() {
        _searchError = 'Search failed: $e';
        _isSearching = false;
      });
    }
  }

  Future<void> _sendFriendRequest(String userId, String username) async {
    try {
      await ApiService.sendFriendRequest(userId);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Friend request sent to $username')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to send request: $e')),
        );
      }
    }
  }

  void _viewProfile(String friendName) {
    // TODO: Navigate to profile screen for the selected friend
  }

  void _inviteToChallenge(String friendName) {
    // TODO: API call to invite friend to a challenge
  }

  void _sendMessage(String friendName) {
    // TODO: Implement messaging functionality
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('Add Friends'),
        bottom: TabBar(
          controller: _tabController,
          tabs: [
            Tab(text: 'New Friends'),
            Tab(text: 'Connected Friends'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabController,
        children: [
          // New Friends Tab
          Padding(
            padding: const EdgeInsets.all(16.0),
            child: Column(
              children: [
                TextField(
                  controller: _searchController,
                  decoration: InputDecoration(
                    labelText: 'Search Friends',
                    border: OutlineInputBorder(),
                    suffixIcon: IconButton(
                      icon: Icon(Icons.search),
                      onPressed: () => _searchFriends(_searchController.text),
                    ),
                  ),
                  onSubmitted: _searchFriends,
                ),
                SizedBox(height: 20),
                if (_searchError != null)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: Text(_searchError!, style: TextStyle(color: Colors.red)),
                  ),
                Expanded(
                  child: _isSearching
                      ? Center(child: CircularProgressIndicator())
                      : _searchResults.isEmpty
                          ? Center(child: Text('Search for friends by username or email.'))
                          : ListView.builder(
                              itemCount: _searchResults.length,
                              itemBuilder: (context, index) {
                                final user = _searchResults[index];
                                final displayName = user['first_name']!.isNotEmpty
                                    ? '${user['first_name']} ${user['last_name']}'
                                    : user['username'];
                                return ListTile(
                                  title: Text(displayName),
                                  subtitle: Text('@${user['username']}'),
                                  trailing: Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      IconButton(
                                        icon: Icon(Icons.person),
                                        onPressed: () => _viewProfile(user['username']),
                                      ),
                                      ElevatedButton(
                                        onPressed: () => _sendFriendRequest(
                                          user['id'],
                                          user['username'],
                                        ),
                                        child: Text('Add'),
                                      ),
                                    ],
                                  ),
                                );
                              },
                            ),
                ),
              ],
            ),
          ),
          // Connected Friends Tab
          Padding(
            padding: const EdgeInsets.all(16.0),
            child: _isLoadingFriends
                ? Center(child: CircularProgressIndicator())
                : _friendsError != null
                    ? Center(
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Text(_friendsError!, style: TextStyle(color: Colors.red)),
                            SizedBox(height: 10),
                            ElevatedButton(
                              onPressed: _loadConnectedFriends,
                              child: Text('Retry'),
                            ),
                          ],
                        ),
                      )
                    : _connectedFriends.isEmpty
                        ? Center(child: Text('No connected friends.'))
                        : RefreshIndicator(
                            onRefresh: _loadConnectedFriends,
                            child: ListView.builder(
                              itemCount: _connectedFriends.length,
                              itemBuilder: (context, index) {
                                final friendship = _connectedFriends[index];
                                final friendUsername = friendship['friend'] ?? 'Friend';
                                return ListTile(
                                  title: Text(friendUsername),
                                  trailing: Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      IconButton(
                                        icon: Icon(Icons.person),
                                        onPressed: () => _viewProfile(friendUsername),
                                      ),
                                      IconButton(
                                        icon: Icon(Icons.group_add),
                                        onPressed: () => _inviteToChallenge(friendUsername),
                                      ),
                                      IconButton(
                                        icon: Icon(Icons.message),
                                        onPressed: () => _sendMessage(friendUsername),
                                      ),
                                    ],
                                  ),
                                );
                              },
                            ),
                          ),
          ),
        ],
      ),
    );
  }
}
