from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0027_claimed_reps'),
    ]

    operations = [
        migrations.AddField(
            model_name='challengevideo',
            name='rep_timestamps',
            field=models.JSONField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='victoryreel',
            name='rep_timestamps',
            field=models.JSONField(blank=True, null=True),
        ),
    ]
