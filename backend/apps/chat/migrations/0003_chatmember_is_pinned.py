from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("chat", "0002_message_client_msg_id_message_seq_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="chatmember",
            name="is_pinned",
            field=models.BooleanField(default=False, verbose_name="是否置顶"),
        ),
    ]
