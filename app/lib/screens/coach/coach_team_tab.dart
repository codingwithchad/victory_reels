import 'package:flutter/material.dart';

import 'package:victoryreelsapp/models/coach.dart';
import 'package:victoryreelsapp/services/api_service.dart';

/// The gym's people and roles. Everyone in the coach section sees who the
/// coaches are; admins can make members coaches (or admins) and back.
class CoachTeamTab extends StatefulWidget {
  final CoachAccess access;
  const CoachTeamTab({super.key, required this.access});

  @override
  State<CoachTeamTab> createState() => _CoachTeamTabState();
}

class _CoachTeamTabState extends State<CoachTeamTab> {
  late CoachGym _gym = widget.access.staffGyms.first;
  List<StaffMember> _people = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final list = await ApiService.fetchGymStaff(_gym.id);
      if (!mounted) return;
      final people = list
          .map((m) => StaffMember.fromJson(m as Map<String, dynamic>))
          .toList()
        // Staff first, then members, each alphabetical.
        ..sort((a, b) {
          final byRole = (b.isStaff ? 1 : 0) - (a.isStaff ? 1 : 0);
          return byRole != 0 ? byRole : a.username.compareTo(b.username);
        });
      setState(() {
        _people = people;
        _loading = false;
      });
    } catch (_) {
      if (mounted) {
        setState(() {
          _error = "Couldn't load the team.";
          _loading = false;
        });
      }
    }
  }

  Future<void> _setRole(StaffMember m, String role) async {
    try {
      await ApiService.setGymMemberRole(_gym.id, m.id, role);
      await _load();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(
                '@${m.username} is now ${StaffMember.roleLabel(role).toLowerCase()}.')));
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text("Couldn't change the role.")));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final gyms = widget.access.staffGyms;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (gyms.length > 1)
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
            child: DropdownButton<String>(
              value: _gym.id,
              isExpanded: true,
              items: gyms
                  .map(
                      (g) => DropdownMenuItem(value: g.id, child: Text(g.name)))
                  .toList(),
              onChanged: (id) {
                setState(() => _gym = gyms.firstWhere((g) => g.id == id));
                _load();
              },
            ),
          ),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
          child: Text(
            _gym.isAdmin
                ? 'Coaches create challenges and review the ones they run. '
                    'Tap ⋮ to change someone\'s role.'
                : 'Coaches create challenges and review the ones they run. '
                    'Gym admins hand out coach access.',
            style: TextStyle(color: Colors.grey.shade700, fontSize: 13),
          ),
        ),
        Expanded(
          child: RefreshIndicator(
            onRefresh: _load,
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? ListView(children: [
                        Padding(
                            padding: const EdgeInsets.all(32),
                            child: Text(_error!, textAlign: TextAlign.center))
                      ])
                    : ListView(
                        children: _people
                            .map((m) => ListTile(
                                  leading: CircleAvatar(
                                    backgroundColor: m.isStaff
                                        ? Colors.teal
                                        : Colors.grey.shade400,
                                    child: Text(
                                        m.username.isEmpty
                                            ? '?'
                                            : m.username[0].toUpperCase(),
                                        style: const TextStyle(
                                            color: Colors.white)),
                                  ),
                                  title: Text('@${m.username}'),
                                  subtitle: Text(StaffMember.roleLabel(m.role) +
                                      (m.isOwner ? ' · owner' : '')),
                                  trailing: _gym.isAdmin && !m.isOwner
                                      ? PopupMenuButton<String>(
                                          onSelected: (role) =>
                                              _setRole(m, role),
                                          itemBuilder: (_) => [
                                            for (final role in [
                                              'member',
                                              'coach',
                                              'admin'
                                            ])
                                              if (role != m.role)
                                                PopupMenuItem(
                                                  value: role,
                                                  child: Text(
                                                      'Make ${StaffMember.roleLabel(role).toLowerCase()}'),
                                                ),
                                          ],
                                        )
                                      : null,
                                ))
                            .toList(),
                      ),
          ),
        ),
      ],
    );
  }
}
