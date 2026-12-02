from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0026_plank_and_detected_reps'),
    ]

    operations = [
        migrations.AddField(
            model_name='challengevideo',
            name='claimed_reps',
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='victoryreel',
            name='claimed_reps',
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
