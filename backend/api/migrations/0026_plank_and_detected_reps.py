from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0025_notification_models'),
    ]

    operations = [
        migrations.AlterField(
            model_name='challenge',
            name='challenge_type',
            field=models.CharField(
                choices=[('Pushups', 'Pushups'), ('Squats', 'Squats'), ('Plank', 'Plank')],
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name='challenge',
            name='attempt_seconds',
            field=models.PositiveIntegerField(default=20),
        ),
        migrations.AddField(
            model_name='challengevideo',
            name='detected_reps',
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='victoryreel',
            name='detected_reps',
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
