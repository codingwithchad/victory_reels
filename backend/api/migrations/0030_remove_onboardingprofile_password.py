# Security: onboarding used to persist the user's raw password on this
# temporary record. The field is no longer used; dropping the column also
# permanently erases any values already stored.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0029_gym'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='onboardingprofile',
            name='password',
        ),
    ]
