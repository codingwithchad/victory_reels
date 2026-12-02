// reminder_settings_screen.dart
import 'package:flutter/material.dart';

class ReminderSettingsScreen extends StatefulWidget {
  const ReminderSettingsScreen({super.key});

  @override
  _ReminderSettingsScreenState createState() => _ReminderSettingsScreenState();
}

class _ReminderSettingsScreenState extends State<ReminderSettingsScreen> {
  bool _dailyReminder = false;
  bool _weeklyReminder = false;

  void _toggleDailyReminder(bool? value) {
    setState(() {
      _dailyReminder = value ?? false;
      // TODO: Schedule or cancel daily notifications
    });
  }

  void _toggleWeeklyReminder(bool? value) {
    setState(() {
      _weeklyReminder = value ?? false;
      // TODO: Schedule or cancel weekly notifications
    });
  }

  @override
  Widget build(BuildContext context) {
    // TODO: Integrate with notification scheduling logic
    return Scaffold(
      appBar: AppBar(
        title: Text('Reminder Settings'),
      ),
      body: Column(
        children: [
          SwitchListTile(
            title: Text('Daily Reminders'),
            value: _dailyReminder,
            onChanged: _toggleDailyReminder,
          ),
          SwitchListTile(
            title: Text('Weekly Reminders'),
            value: _weeklyReminder,
            onChanged: _toggleWeeklyReminder,
          ),
        ],
      ),
    );
  }
}
