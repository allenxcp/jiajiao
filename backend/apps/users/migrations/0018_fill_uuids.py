from django.db import migrations
import uuid


def fill_uuids(apps, schema_editor):
    User = apps.get_model('users', 'User')
    for user in User.objects.filter(uuid__isnull=True):
        user.uuid = uuid.uuid4()
        user.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [("users", "0017_uuid_fields")]
    operations = [migrations.RunPython(fill_uuids)]
