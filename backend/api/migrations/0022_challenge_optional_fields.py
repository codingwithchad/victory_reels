from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0021_challenge_type_choices_and_max_participants'),
    ]

    operations = [
        migrations.AlterField(
            model_name='challenge',
            name='description',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AlterField(
            model_name='challenge',
            name='scoring_type',
            field=models.CharField(blank=True, default='Daily Reps', max_length=255),
        ),
        migrations.AlterField(
            model_name='challenge',
            name='difficulty',
            field=models.CharField(blank=True, default='Medium', max_length=255),
        ),
        migrations.AlterField(
            model_name='challenge',
            name='start_time',
            field=models.TimeField(default='00:00:00'),
        ),
        migrations.AlterField(
            model_name='challenge',
            name='end_time',
            field=models.TimeField(default='23:59:59'),
        ),
        migrations.AlterField(
            model_name='challenge',
            name='max_participants',
            field=models.PositiveIntegerField(default=1),
        ),
    ]
