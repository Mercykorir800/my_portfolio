from django.db import migrations


SERVICE_IMAGES = {
    "Swedish Massage": "/static/images/work/massage.jpeg",
    "Soft Glam": "/static/images/work/soft-glam.jpeg",
}


def add_service_photos(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    for service_name, image_url in SERVICE_IMAGES.items():
        service = Service.objects.using(database).filter(name=service_name).first()
        if not service:
            continue

        image = ServiceImage.objects.using(database).filter(
            service_id=service.pk,
            sort_order=0,
        ).first()
        if image:
            image.image_url = image_url
            image.image = ""
            image.video_url = ""
            image.alt_text = service_name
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
                image_url=image_url,
                alt_text=service_name,
                is_inspiration=False,
                sort_order=0,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0023_add_lash_installation_photo"),
    ]

    operations = [
        migrations.RunPython(
            add_service_photos,
            migrations.RunPython.noop,
        ),
    ]
