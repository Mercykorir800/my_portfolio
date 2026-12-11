from django.db import migrations


def restore_service_catalogue(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    Service.objects.using(database).filter(
        business__status="approved",
    ).update(is_available=True)


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0011_publish_portfolio_hairstyles"),
    ]

    operations = [
        migrations.RunPython(
            restore_service_catalogue,
            migrations.RunPython.noop,
        ),
    ]
