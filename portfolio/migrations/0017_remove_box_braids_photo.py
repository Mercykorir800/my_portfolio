from django.db import migrations


def remove_box_braids_photo(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    services = Service.objects.using(database).filter(name="Box Braids")
    ServiceImage.objects.using(database).filter(
        service__in=services,
        sort_order=0,
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0016_remove_unverified_hair_photos"),
    ]

    operations = [
        migrations.RunPython(
            remove_box_braids_photo,
            migrations.RunPython.noop,
        ),
    ]
