from django.db import migrations


UNVERIFIED_SERVICES = [
    "Sasha Locs",
    "Coco Twists",
    "Cute Curls",
    "Goddess Braids",
    "Miracle Knots",
    "Wash and Blow Dry",
    "Twist Retouch",
    "Wig Installation",
]


def remove_unverified_hair_photos(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    services = Service.objects.using(database).filter(
        name__in=UNVERIFIED_SERVICES,
    )
    ServiceImage.objects.using(database).filter(
        service__in=services,
        sort_order=0,
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0015_correct_havana_plus_photo"),
    ]

    operations = [
        migrations.RunPython(
            remove_unverified_hair_photos,
            migrations.RunPython.noop,
        ),
    ]
