/// What coach access the signed-in user has (GET /api/coach/me/).
class CoachAccess {
  /// Your own user id, to pick yourself as a challenge's coach.
  final int? userId;
  final bool hasCoachAccess;
  final bool canCreateGym;
  final List<CoachGym> gyms;

  const CoachAccess({
    this.userId,
    required this.hasCoachAccess,
    required this.canCreateGym,
    required this.gyms,
  });

  factory CoachAccess.fromJson(Map<String, dynamic> json) => CoachAccess(
        userId: json['user_id'] as int?,
        hasCoachAccess: json['has_coach_access'] == true,
        canCreateGym: json['can_create_gym'] == true,
        gyms: (json['gyms'] as List? ?? [])
            .map((g) => CoachGym.fromJson(g as Map<String, dynamic>))
            .toList(),
      );

  /// Gyms where you're a coach or admin: where you can create challenges.
  List<CoachGym> get staffGyms => gyms.where((g) => g.isStaff).toList();
}

class CoachGym {
  final String id;
  final String name;

  /// member / coach / admin
  final String role;

  const CoachGym({required this.id, required this.name, required this.role});

  factory CoachGym.fromJson(Map<String, dynamic> json) => CoachGym(
        id: json['id'].toString(),
        name: json['name']?.toString() ?? '',
        role: json['role']?.toString() ?? 'member',
      );

  bool get isStaff => role == 'coach' || role == 'admin';
  bool get isAdmin => role == 'admin';
}

/// A gym member as the coach section lists them, with their role.
class StaffMember {
  final int id;
  final String username;
  final String role;
  final bool isOwner;

  const StaffMember({
    required this.id,
    required this.username,
    required this.role,
    this.isOwner = false,
  });

  factory StaffMember.fromJson(Map<String, dynamic> json) => StaffMember(
        id: json['id'] as int,
        username: json['username']?.toString() ?? '',
        role: json['role']?.toString() ?? 'member',
        isOwner: json['is_owner'] == true,
      );

  bool get isStaff => role == 'coach' || role == 'admin';

  static String roleLabel(String role) => switch (role) {
        'admin' => 'Admin',
        'coach' => 'Coach',
        _ => 'Member',
      };
}
