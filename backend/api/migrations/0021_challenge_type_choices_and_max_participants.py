from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0020_alter_challenge_id'),
    ]

    operations = [
        # Shrink max_length and add choices to challenge_type
        migrations.AlterField(
            model_name='challenge',
            name='challenge_type',
            field=models.CharField(
                choices=[('Pushups', 'Pushups'), ('Squats', 'Squats')],
                max_length=10,
            ),
        ),
        # Set any existing NULL max_participants to 4 before making it non-nullable
        migrations.RunSQL(
            sql="UPDATE api_challenge SET max_participants = 4 WHERE max_participants IS NULL;",
            reverse_sql=migrations.RunSQL.noop,
        ),
        # Make max_participants non-nullable with a default of 4
        migrations.AlterField(
            model_name='challenge',
            name='max_participants',
            field=models.PositiveIntegerField(default=4),
        ),
    ]
