from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("wagtail_linkaudit", "0003_emailrecipient"),
    ]

    operations = [
        migrations.AddField(
            model_name="scan",
            name="start_urls",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
