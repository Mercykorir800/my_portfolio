from django.db import migrations


def add_goddess_braids_video(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    service = Service.objects.using(database).filter(name="Goddess Braids").first()
    if not service:
        return

    image = ServiceImage.objects.using(database).filter(
        service_id=service.pk,
        sort_order=0,
    ).first()
    if image:
        image.image_url = ""
        image.image = ""
        image.video_url = "/static/videos/goddess-braids.mp4"
        image.alt_text = "Goddess Braids"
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
            video_url="/static/videos/goddess-braids.mp4",
            alt_text="Goddess Braids",
            is_inspiration=False,
            sort_order=0,
        )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0026_add_acrylic_nails_photo"),
    ]

    operations = [
        migrations.RunPython(
            add_goddess_braids_video,
            migrations.RunPython.noop,
        ),
    ]
