from django.db import migrations


MERCY_HAIRSTYLES = [
    "Knotless Braids",
    "Miracle Knots",
    "Goddess Braids",
    "Coco Twists",
    "Cute Curls",
    "Sasha Locs",
    "Dreadlocks Retouch",
    "Twist Retouch",
    "Natural Hair Care",
    "Hair Treatment",
    "Wig Installation",
    "Hair Styling",
]


def detach_unverified_services(apps, schema_editor):
    database = schema_editor.connection.alias
    BusinessProfile = apps.get_model("portfolio", "BusinessProfile")
    Service = apps.get_model("portfolio", "Service")
    mercy = BusinessProfile.objects.using(database).filter(slug="mercy-jelimo").first()
    if not mercy:
        return
    Service.objects.using(database).filter(business_id=mercy.pk).exclude(
        name__in=MERCY_HAIRSTYLES
    ).update(business=None)


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0007_businessprofile_whatsapp_number"),
    ]

    operations = [
        migrations.RunPython(detach_unverified_services),
    ]
