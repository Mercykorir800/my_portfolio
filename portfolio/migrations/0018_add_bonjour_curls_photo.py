from django.db import migrations


def add_bonjour_curls_photo(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    for service in Service.objects.using(database).filter(name="Bonjour Curls"):
        image = ServiceImage.objects.using(database).filter(
            service_id=service.pk,
            sort_order=0,
        ).first()
        if image:
            image.image_url = "/static/images/work/bonjour-curls-user.jpeg"
            image.image = ""
            image.alt_text = "Bonjour Curls"
            image.is_inspiration = False
            image.save(
                using=database,
                update_fields=["image_url", "image", "alt_text", "is_inspiration"],
            )
        else:
            ServiceImage.objects.using(database).create(
                service_id=service.pk,
                image_url="/static/images/work/bonjour-curls-user.jpeg",
                alt_text="Bonjour Curls",
                is_inspiration=False,
                sort_order=0,
            )


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0017_remove_box_braids_photo"),
    ]

    operations = [
        migrations.RunPython(
            add_bonjour_curls_photo,
            migrations.RunPython.noop,
        ),
    ]
