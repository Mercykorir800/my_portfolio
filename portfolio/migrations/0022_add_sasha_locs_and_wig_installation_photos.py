from django.db import migrations


SERVICE_IMAGES = {
    "Sasha Locs": "/static/images/work/sasha-locs.jpeg",
    "Wig Installation": "/static/images/work/wig-installation.jpeg",
}


def add_customer_photos(apps, schema_editor):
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
        ("portfolio", "0021_order_mpesa_fields"),
    ]

    operations = [
        migrations.RunPython(
            add_customer_photos,
            migrations.RunPython.noop,
        ),
    ]
