from django.db import migrations


def correct_havana_plus_photo(apps, schema_editor):
    database = schema_editor.connection.alias
    Service = apps.get_model("portfolio", "Service")
    ServiceImage = apps.get_model("portfolio", "ServiceImage")

    havana_plus = Service.objects.using(database).filter(name="Havana Plus").first()
    if havana_plus:
        image = ServiceImage.objects.using(database).filter(
            service_id=havana_plus.pk,
            sort_order=0,
        ).first()
        if image:
            image.image_url = "/static/images/work/bonjour-curls.jpg"
            image.image = ""
            image.alt_text = "Havana Plus — African hair inspiration"
            image.is_inspiration = True
            image.save(
                using=database,
                update_fields=["image_url", "image", "alt_text", "is_inspiration"],
            )
        else:
            ServiceImage.objects.using(database).create(
                service_id=havana_plus.pk,
                image_url="/static/images/work/bonjour-curls.jpg",
                alt_text="Havana Plus — African hair inspiration",
                is_inspiration=True,
                sort_order=0,
            )

    for service in Service.objects.using(database).filter(name="Bonjour Curls"):
        ServiceImage.objects.using(database).filter(
            service_id=service.pk,
            sort_order=0,
        ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0014_correct_hair_service_photo_mapping"),
    ]

    operations = [
        migrations.RunPython(
            correct_havana_plus_photo,
            migrations.RunPython.noop,
        ),
    ]
