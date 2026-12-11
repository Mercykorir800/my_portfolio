from django.db import migrations


def add_acrylic_nails_photo(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    service = Service.objects.using(database).filter(name="Acrylic Nails").first()
    if not service:
        return

    image = ServiceImage.objects.using(database).filter(
        service_id=service.pk,
        sort_order=0,
    ).first()
    if image:
        image.image_url = "/static/images/work/acrylic-nails.jpeg"
        image.image = ""
        image.video_url = ""
        image.alt_text = "Acrylic Nails"
        image.is_inspiration = False
        image.save(
            using=database,
            update_fields=[
                "image_url",
                "image",
                "video_url",
                "alt_text",
                "is_inspiration",
            ],
        )
    else:
        ServiceImage.objects.using(database).create(
            service_id=service.pk,
            image_url="/static/images/work/acrylic-nails.jpeg",
            alt_text="Acrylic Nails",
            is_inspiration=False,
            sort_order=0,
        )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0025_add_nail_art_photo"),
    ]

    operations = [
        migrations.RunPython(
            add_acrylic_nails_photo,
            migrations.RunPython.noop,
        ),
    ]
