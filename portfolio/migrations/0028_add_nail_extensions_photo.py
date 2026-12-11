from django.db import migrations


def add_nail_extensions_photo(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    service = Service.objects.using(database).filter(name="Nail Extensions").first()
    if not service:
        return

    image = ServiceImage.objects.using(database).filter(
        service_id=service.pk,
        sort_order=0,
    ).first()
    if image:
        image.image_url = "/static/images/work/nail-extensions.jpeg"
        image.image = ""
        image.video_url = ""
        image.alt_text = "Nail Extensions"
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
            image_url="/static/images/work/nail-extensions.jpeg",
            alt_text="Nail Extensions",
            is_inspiration=False,
            sort_order=0,
        )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0027_add_goddess_braids_video"),
    ]

    operations = [
        migrations.RunPython(
            add_nail_extensions_photo,
            migrations.RunPython.noop,
        ),
    ]
